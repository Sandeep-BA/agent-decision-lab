"""Concurrent user:/app: state writes through ADK DatabaseSessionService on SQLite. Author: Sandeep Belgavi.
Usage: <venv python> live_probe.py <db-file or :memory:> <label> [read-delay-seconds]. Prints JSON with how many keys survived."""
import asyncio, json, os, sys, time
from google.adk.events import Event, EventActions
from google.adk.sessions import DatabaseSessionService

DB, LABEL = sys.argv[1], sys.argv[2]
DELAY = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0
if DELAY:
    # Widen the window between reading a shared state row and writing it back,
    # so concurrent writers interleave deterministically. Only app/user state rows.
    from google.adk.sessions import database_session_service as dss
    _sel = dss._select_required_state
    async def slow_select(**kw):
        row = await _sel(**kw)
        await asyncio.sleep(DELAY)
        return row
    dss._select_required_state = slow_select
APP, USER = 'bookstore_helpdesk', 'geetha'


async def trial(svc, n, trial_no):
    # n sessions of one user, each saving its own user: key and app: key at once
    sessions = [await svc.create_session(app_name=APP, user_id=USER, session_id=f't{trial_no}-s{i}') for i in range(n)]

    async def write(i, s):
        ev = Event(author='user', invocation_id=f'inv-{trial_no}-{i}',
                   actions=EventActions(state_delta={f'user:pref_{trial_no}_{i}': f'value {i}', f'app:note_{trial_no}_{i}': f'note {i}'}))
        await svc.append_event(s, ev)

    await asyncio.gather(*(write(i, s) for i, s in enumerate(sessions)))
    fresh = await svc.create_session(app_name=APP, user_id=USER, session_id=f't{trial_no}-check')
    user_keys = [k for k in fresh.state if k.startswith(f'user:pref_{trial_no}_')]
    app_keys = [k for k in fresh.state if k.startswith(f'app:note_{trial_no}_')]
    return len(user_keys), len(app_keys)


async def main():
    if DB != ":memory:" and os.path.exists(DB):
        os.remove(DB)
    svc = DatabaseSessionService(db_url=f'sqlite+aiosqlite:///{DB}')
    results = []
    for t in range(20):
        u, a = await trial(svc, 4, t)
        results.append([u, a])
    from importlib.metadata import version
    print(json.dumps({'label': LABEL, 'google_adk': version('google-adk'), 'sqlalchemy': version('sqlalchemy'), 'aiosqlite': version('aiosqlite'),
                      'sessions_per_trial': 4, 'injected_read_delay_s': DELAY, 'trials': len(results),
                      'trials_all_user_keys_kept': sum(1 for u, _ in results if u == 4),
                      'trials_all_app_keys_kept': sum(1 for _, a in results if a == 4),
                      'user_keys_kept_total': sum(u for u, _ in results), 'app_keys_kept_total': sum(a for _, a in results),
                      'per_trial_user_app': results}))

asyncio.run(main())
