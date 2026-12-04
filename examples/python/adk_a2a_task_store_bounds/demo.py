"""ADK Python 2.16 Bounds A2A Task Retention and Caller Access. Author: Sandeep Belgavi. Synthetic inputs only."""
import asyncio,json,importlib.metadata as metadata
from a2a.auth.user import User
from a2a.server.context import ServerCallContext
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import Task,TaskStatus,TaskState
from google.adk.a2a.utils._bounded_task_store import _BoundedTaskStore
class Caller(User):
    def __init__(self,name):self.name=name
    @property
    def is_authenticated(self):return True
    @property
    def user_name(self):return self.name
def task(identifier,state=TaskState.TASK_STATE_COMPLETED):return Task(id=identifier,context_id='synthetic-context',status=TaskStatus(state=state))
async def probe():
    now=[0.0];a=ServerCallContext(user=Caller('synthetic-A'));b=ServerCallContext(user=Caller('synthetic-B'))
    store=_BoundedTaskStore(InMemoryTaskStore(),max_tasks=2,clock=lambda:now[0])
    await store.save(task('A'),a);assert await store.get('A',b) is None
    await store.delete('A',b);assert await store.get('A',a) is not None
    await store.save(task('B'),a);await store.get('A',a);await store.save(task('C'),a)
    assert await store.get('A',a) is None,'read must not refresh save order'
    assert await store.get('B',a) is not None
    now[0]=3599;assert await store.get('C',a) is not None
    now[0]=3600;assert await store.get('C',a) is None
    await store.save(task('active',TaskState.TASK_STATE_WORKING),a);now[0]+=3601
    assert await store.get('active',a) is not None
    return {'tested':True,'google-adk':metadata.version('google-adk'),'a2a-sdk':metadata.version('a2a-sdk'),'owner_isolation':True,'capacity_eviction':True,'terminal_expiry':True,'active_retained_below_capacity':True,'private_api_probe':True}
def run():return asyncio.run(probe())

if __name__=='__main__':print(json.dumps(run(),indent=2))
