"""When does PostgreSQL check a unique constraint? Run the same reorder statements under three constraint modes.
Author: Sandeep Belgavi.

Usage: PG_DSN='host=127.0.0.1 port=5432 user=postgres dbname=scratch' python probe.py [out.json]
Use a scratch database: the script drops and recreates the tables shelf and shelf_ref.
Every scenario starts from a fresh table holding positions 1..5 of reading list 1 (synthetic titles).
"""
import json
import os
import sys

import psycopg

MODES = {
    'not_deferrable': '',
    'deferrable_initially_immediate': 'DEFERRABLE INITIALLY IMMEDIATE',
    'deferrable_initially_deferred': 'DEFERRABLE INITIALLY DEFERRED',
}
SETUP = ("DROP TABLE IF EXISTS shelf_ref; DROP TABLE IF EXISTS shelf; "
         "CREATE TABLE shelf (id int PRIMARY KEY, list_id int NOT NULL, position int NOT NULL, title text NOT NULL, "
         "CONSTRAINT shelf_list_position_key UNIQUE (list_id, position) {mode}); "
         "INSERT INTO shelf VALUES (1,1,1,'Atlas of Rivers'),(2,1,2,'Bread at Home'),(3,1,3,'Clockwork Garden'),"
         "(4,1,4,'Desert Stars'),(5,1,5,'Every Small Thing')")
SCENARIOS = {
    'shift_down_one_statement': ['UPDATE shelf SET position = position + 1 WHERE list_id = 1', 'COMMIT'],
    'swap_one_statement': ['UPDATE shelf SET position = CASE position WHEN 1 THEN 3 WHEN 3 THEN 1 END WHERE list_id = 1 AND position IN (1, 3)', 'COMMIT'],
    'swap_two_statements': ['UPDATE shelf SET position = 3 WHERE id = 1', 'UPDATE shelf SET position = 1 WHERE id = 3', 'COMMIT'],
    'swap_two_statements_set_constraints_deferred': ['SET CONSTRAINTS shelf_list_position_key DEFERRED',
                                                     'UPDATE shelf SET position = 3 WHERE id = 1', 'UPDATE shelf SET position = 1 WHERE id = 3', 'COMMIT'],
    'close_gap_after_delete': ['DELETE FROM shelf WHERE id = 1', 'UPDATE shelf SET position = position - 1 WHERE list_id = 1', 'COMMIT'],
    'close_gap_heap_order_seq_scan': ['UPDATE shelf SET title = title WHERE id IN (2, 3)', 'DELETE FROM shelf WHERE id = 1',
                                      'SET LOCAL enable_indexscan = off', 'SET LOCAL enable_bitmapscan = off',
                                     'UPDATE shelf SET position = position - 1 WHERE list_id = 1', 'COMMIT'],
    'duplicate_left_at_commit': ['UPDATE shelf SET position = 2 WHERE id = 1', 'COMMIT'],
    'negative_offset_two_steps': ['UPDATE shelf SET position = -position WHERE list_id = 1',
                                  'UPDATE shelf SET position = -position + 1 WHERE list_id = 1', 'COMMIT'],
    'insert_on_conflict_arbiter': ["INSERT INTO shelf VALUES (6,1,5,'Fable of Lamps') ON CONFLICT (list_id, position) DO NOTHING", 'COMMIT'],
    'foreign_key_to_the_constraint': ['CREATE TABLE shelf_ref (list_id int, position int, FOREIGN KEY (list_id, position) REFERENCES shelf (list_id, position))', 'COMMIT'],
}


def run(dsn):
    out = {'server_version': None, 'results': {}}
    with psycopg.connect(dsn, autocommit=True) as conn:
        out['server_version'] = conn.execute('SHOW server_version').fetchone()[0]
        conn.execute(SETUP.format(mode=''))
        plan = conn.execute('EXPLAIN UPDATE shelf SET position = position - 1 WHERE list_id = 1').fetchall()
        out['plan_close_gap_default'] = [r[0].strip() for r in plan]
    for mode, clause in MODES.items():
        for name, steps in SCENARIOS.items():
            with psycopg.connect(dsn, autocommit=True) as conn:
                conn.execute(SETUP.format(mode=clause))
            log = []
            with psycopg.connect(dsn) as conn:  # one transaction per scenario
                failed = False
                for sql in steps:
                    if failed:
                        log.append({'sql': sql, 'result': 'not run'})
                        continue
                    try:
                        if sql == 'COMMIT':
                            conn.commit()
                        else:
                            conn.execute(sql)
                        log.append({'sql': sql, 'result': 'ok'})
                    except psycopg.Error as e:
                        conn.rollback()
                        failed = True
                        log.append({'sql': sql, 'result': 'error', 'sqlstate': e.sqlstate, 'message': str(e).splitlines()[0]})
            with psycopg.connect(dsn, autocommit=True) as conn:
                rows = conn.execute('SELECT id, position FROM shelf ORDER BY position').fetchall()
            out['results'].setdefault(mode, {})[name] = {'steps': log, 'committed': not failed,
                                                          'final_order': [[i, p] for i, p in rows]}
    return out


if __name__ == '__main__':
    result = run(os.environ['PG_DSN'])
    path = sys.argv[1] if len(sys.argv) > 1 else 'probe-output.json'
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(result, f, indent=1)
        f.write('\n')
    for mode, scen in result['results'].items():
        print(mode)
        for name, r in scen.items():
            err = next((s for s in r['steps'] if s['result'] == 'error'), None)
            print(f"  {name:46} {'committed' if r['committed'] else 'ERROR ' + err['sqlstate'] + ' at ' + err['sql'][:30] + ': ' + err['message'][:70]}")
