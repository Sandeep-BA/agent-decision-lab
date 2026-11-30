"""Lost updates on a shared JSON state row, and three fixes. Author: Sandeep Belgavi.

Offline and deterministic, using the standard library's sqlite3 and asyncio. Four writers each add
their own user: key to one shared document, the way ADK's DatabaseSessionService merged scoped state.
Run: python example.py
"""
import asyncio
import json
import sqlite3


def store():
    db = sqlite3.connect(':memory:', isolation_level=None)
    db.execute("CREATE TABLE user_states (app_name TEXT, user_id TEXT, state TEXT, PRIMARY KEY (app_name, user_id))")
    db.execute("INSERT INTO user_states VALUES ('bookstore_helpdesk', 'jenya', '{}')")
    return db


def read(db):
    return json.loads(db.execute("SELECT state FROM user_states WHERE user_id = 'jenya'").fetchone()[0])


async def read_merge_write(db, key, value, lock=None):
    async def body():
        doc = read(db)                    # read the whole document
        await asyncio.sleep(0)            # any await here lets another writer run: the ADK code awaited the database
        doc[key] = value                  # merge in application code
        db.execute("UPDATE user_states SET state = ? WHERE user_id = 'jenya'", (json.dumps(doc),))
    if lock is None:
        await body()
    else:
        async with lock:
            await body()


async def single_statement(db, key, value):
    await asyncio.sleep(0)
    db.execute("UPDATE user_states SET state = json_patch(state, ?) WHERE user_id = 'jenya'", (json.dumps({key: value}),))


async def trial(kind, writers=4):
    db, lock = store(), asyncio.Lock()
    keys = [f'user:pref_{i}' for i in range(writers)]
    if kind == 'read_merge_write':
        await asyncio.gather(*(read_merge_write(db, k, 'on') for k in keys))
    elif kind == 'with_lock':
        await asyncio.gather(*(read_merge_write(db, k, 'on', lock) for k in keys))
    else:
        await asyncio.gather(*(single_statement(db, k, 'on') for k in keys))
    return sorted(read(db))


def merge_patch_null_deletes():
    db = store()
    db.execute("UPDATE user_states SET state = json_patch(state, ?) WHERE user_id = 'jenya'", (json.dumps({'user:lang': 'kn', 'user:alerts': 'on'}),))
    db.execute("UPDATE user_states SET state = json_patch(state, ?) WHERE user_id = 'jenya'", (json.dumps({'user:alerts': None}),))
    return read(db)


def summary():
    return {kind: asyncio.run(trial(kind)) for kind in ('read_merge_write', 'with_lock', 'single_statement')} | {
        'json_patch_null_deletes_key': merge_patch_null_deletes(), 'sqlite_version': sqlite3.sqlite_version}


if __name__ == '__main__':
    print(json.dumps(summary(), indent=1))
