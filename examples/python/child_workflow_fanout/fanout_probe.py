"""Parent history size and parent close policy for agent-planned subtasks on Temporal. Author: Sandeep Belgavi.

Runs against the Temporal dev server that the SDK starts locally (in-memory). No model provider is contacted.
Part 1: the same 40 subtasks run as activities in the parent, as one child workflow each, and as children of 10 items.
Part 2: a parent with three running children (one per parent close policy) is terminated; child statuses are read back.
"""
import asyncio, json, uuid
from collections import Counter
from datetime import timedelta
from temporalio import activity, workflow
from temporalio.client import Client
from temporalio.common import WorkflowIDReusePolicy
from temporalio.testing import WorkflowEnvironment
from temporalio.worker import Worker

with workflow.unsafe.imports_passed_through():
    from temporalio.workflow import ParentClosePolicy

N, WINDOW, BATCH = 40, 8, 10


@activity.defn
async def check_order(order_no: int) -> str:
    return f'ORD-{order_no:04d}: return accepted'


@workflow.defn
class ItemChild:
    @workflow.run
    async def run(self, items: list[int]) -> list[str]:
        out = []
        for i in items:
            out.append(await workflow.execute_activity(check_order, i, start_to_close_timeout=timedelta(seconds=10)))
        return out


@workflow.defn
class SleepyChild:
    @workflow.run
    async def run(self, label: str) -> str:
        try:
            await workflow.sleep(timedelta(hours=1))
            return label + ' finished'
        except asyncio.CancelledError:
            return label + ' saw cancellation'


@workflow.defn
class Parent:
    @workflow.run
    async def run(self, mode: str) -> int:
        sem = asyncio.Semaphore(WINDOW)
        wid = workflow.info().workflow_id

        async def one(items):
            async with sem:
                if mode == 'activities':
                    return [await workflow.execute_activity(check_order, items[0], start_to_close_timeout=timedelta(seconds=10))]
                return await workflow.execute_child_workflow(ItemChild.run, items, id=f'{wid}-items-{items[0]}')

        groups = [[i] for i in range(N)] if mode in ('activities', 'child_per_item') else [list(range(s, s + BATCH)) for s in range(0, N, BATCH)]
        results = await asyncio.gather(*(one(g) for g in groups))
        return sum(len(r) for r in results)


@workflow.defn
class ClosingParent:
    @workflow.run
    async def run(self) -> None:
        wid = workflow.info().workflow_id
        for label, policy in (('terminate', ParentClosePolicy.TERMINATE), ('request_cancel', ParentClosePolicy.REQUEST_CANCEL), ('abandon', ParentClosePolicy.ABANDON)):
            await workflow.start_child_workflow(SleepyChild.run, label, id=f'{wid}-{label}', parent_close_policy=policy)
        await workflow.sleep(timedelta(hours=2))


async def main():
    out = {'n': N, 'window': WINDOW, 'batch': BATCH}
    async with await WorkflowEnvironment.start_local() as env:
        client: Client = env.client
        async with Worker(client, task_queue='fanout', workflows=[Parent, ItemChild, SleepyChild, ClosingParent], activities=[check_order]):
            for mode in ('activities', 'child_per_item', 'children_of_10'):
                wid = f'fanout-{mode}-{uuid.uuid4().hex[:6]}'
                h = await client.start_workflow(Parent.run, mode, id=wid, task_queue='fanout')
                done = await h.result()
                kinds = Counter()
                async for e in h.fetch_history_events():
                    kinds[e.WhichOneof('attributes').removesuffix('_event_attributes')] += 1
                out[mode] = {'items_done': done, 'parent_events': sum(kinds.values()),
                             'workflow_tasks_completed': kinds['workflow_task_completed'],
                             'by_kind': dict(sorted(kinds.items()))}
            wid = f'closing-{uuid.uuid4().hex[:6]}'
            h = await client.start_workflow(ClosingParent.run, id=wid, task_queue='fanout')
            for _ in range(100):
                kinds = Counter()
                async for e in h.fetch_history_events():
                    kinds[e.WhichOneof('attributes')] += 1
                if kinds['child_workflow_execution_started_event_attributes'] >= 3:
                    break
                await asyncio.sleep(0.1)
            await h.terminate('case withdrawn by the customer')
            await asyncio.sleep(2)
            statuses = {}
            for label in ('terminate', 'request_cancel', 'abandon'):
                d = await client.get_workflow_handle(f'{wid}-{label}').describe()
                statuses[label] = d.status.name
            out['after_parent_terminated'] = statuses
            await client.get_workflow_handle(f'{wid}-abandon').terminate('probe cleanup')
    print(json.dumps(out, indent=1))

if __name__ == "__main__":
    asyncio.run(main())
