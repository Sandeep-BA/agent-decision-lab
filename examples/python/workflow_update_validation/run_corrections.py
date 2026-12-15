"""Send five corrections to a running case workflow and record what each sender saw. Author: Sandeep Belgavi.

Starts Temporal's local development server through the Python SDK (the first run downloads the
Temporal CLI), runs a worker in-process and prints a JSON report. No model provider is contacted.
"""
import asyncio
import json
import uuid

from temporalio.client import Client, WorkflowUpdateFailedError
from temporalio.testing import WorkflowEnvironment
from temporalio.worker import Worker

from case_workflow import CaseWorkflow, Correction


async def history_types(client: Client, wf_id: str) -> list[str]:
    names = []
    async for e in client.get_workflow_handle(wf_id).fetch_history_events():
        names.append(e.WhichOneof("attributes").replace("_event_attributes", ""))
    return names


async def scenario() -> dict:
    report = {"steps": []}

    async def update(c, update_id=None):
        try:
            rev = await h.execute_update(CaseWorkflow.correct, c, **({"id": update_id} if update_id else {}))
            return f"returned revision {rev}"
        except WorkflowUpdateFailedError as e:
            return f"rejected: {type(e.cause).__name__}: {e.cause}"

    async with await WorkflowEnvironment.start_local() as env:
        async with Worker(env.client, task_queue="cases", workflows=[CaseWorkflow]):
            wf_id = "CASE-9301-" + uuid.uuid4().hex[:6]
            h = await env.client.start_workflow(CaseWorkflow.run, id=wf_id, task_queue="cases")
            await h.signal(CaseWorkflow.correct_signal, Correction("refund_reson", "late", 0))
            report["steps"].append(["signal, field name with a typo", "returned without error"])
            report["steps"].append(["update, same typo", await update(Correction("refund_reson", "late", 0))])
            report["steps"].append(["update, valid, id corr-geetha-1", await update(Correction("refund_reason", "late", 0), "corr-geetha-1")])
            report["steps"].append(["same update id again", await update(Correction("refund_reason", "late", 0), "corr-geetha-1")])
            report["steps"].append(["update based on revision 0 after revision 1", await update(Correction("refund_reason", "other", 0), "corr-jenya-1")])
            await h.signal(CaseWorkflow.close)
            report["result"] = await h.result()
            types = await history_types(env.client, wf_id)
            report["history_update_events"] = [t for t in types if "update" in t]
            report["history_signal_events"] = sum(1 for t in types if t == "workflow_execution_signaled")
    return report


def main() -> None:
    print(json.dumps(asyncio.run(scenario()), indent=1))


if __name__ == "__main__":
    main()
