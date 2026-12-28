"""What a write reports and what it did, on tables with triggers. Author: Sandeep Belgavi.

Needs a disposable PostgreSQL database: PG_DSN="host=127.0.0.1 port=5432 user=demo dbname=postgres" python probe.py
Everything happens in the schema trigger_demo, which is dropped and created again.
"""
import json
import os

import psycopg

SCHEMA = """
DROP SCHEMA IF EXISTS trigger_demo CASCADE;
CREATE SCHEMA trigger_demo;
SET search_path = trigger_demo;
CREATE TABLE orders (id text PRIMARY KEY, state text NOT NULL);
CREATE TABLE cases (id text PRIMARY KEY, order_id text REFERENCES orders, status text NOT NULL, refund int NOT NULL DEFAULT 0, on_hold boolean NOT NULL DEFAULT false);
CREATE TABLE notes (id bigint GENERATED ALWAYS AS IDENTITY, case_id text NOT NULL REFERENCES cases ON DELETE CASCADE, body text);
CREATE TABLE mail_queue (id bigint GENERATED ALWAYS AS IDENTITY, case_id text, template text);

CREATE FUNCTION skip_held() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN IF OLD.on_hold THEN RETURN NULL; END IF; RETURN NEW; END $$;
CREATE TRIGGER a_skip_held BEFORE UPDATE ON cases FOR EACH ROW EXECUTE FUNCTION skip_held();

CREATE FUNCTION cap_refund() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN NEW.refund := least(NEW.refund, 500); RETURN NEW; END $$;
CREATE TRIGGER b_cap_refund BEFORE UPDATE OF refund ON cases FOR EACH ROW EXECUTE FUNCTION cap_refund();

CREATE FUNCTION on_closed() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  INSERT INTO mail_queue (case_id, template) VALUES (NEW.id, 'case_closed');
  UPDATE orders SET state = 'settled' WHERE id = NEW.order_id;
  RETURN NULL;
END $$;
CREATE TRIGGER c_on_closed AFTER UPDATE OF status ON cases FOR EACH ROW WHEN (NEW.status = 'closed') EXECUTE FUNCTION on_closed();

CREATE FUNCTION need_note() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM notes WHERE case_id = NEW.id) THEN RAISE EXCEPTION 'a rejected case needs a note'; END IF;
  RETURN NULL;
END $$;
CREATE CONSTRAINT TRIGGER d_need_note AFTER UPDATE ON cases DEFERRABLE INITIALLY DEFERRED
  FOR EACH ROW WHEN (NEW.status = 'rejected') EXECUTE FUNCTION need_note();

INSERT INTO orders VALUES ('ORD-1','open'), ('ORD-2','open'), ('ORD-3','open'), ('ORD-4','open');
INSERT INTO cases VALUES ('CASE-1','ORD-1','open',0,false), ('CASE-2','ORD-2','open',0,true), ('CASE-3','ORD-3','open',0,false), ('CASE-4','ORD-4','open',0,false);
INSERT INTO notes (case_id, body) VALUES ('CASE-3','a'), ('CASE-3','b'), ('CASE-3','c');
"""

# Row counters per table, including trigger and cascade work. The view also contains counts of earlier transactions
# of this session that have not been flushed yet, so a receipt is the difference of two readings in one transaction.
RECEIPT = """
SELECT relname, n_tup_ins, n_tup_upd, n_tup_del FROM pg_stat_xact_user_tables
WHERE schemaname = 'trigger_demo' AND n_tup_ins + n_tup_upd + n_tup_del > 0 ORDER BY relname
"""

INVENTORY = """
SELECT tgname, CASE WHEN tgtype & 2 = 2 THEN 'before' ELSE 'after' END, tgdeferrable, tgfoid::regproc::text
FROM pg_trigger WHERE tgrelid = 'trigger_demo.cases'::regclass AND NOT tgisinternal ORDER BY tgname
"""


def counters(conn):
    return {r[0]: r[1:] for r in conn.execute(RECEIPT)}


def attempt(conn, sql, commit=True):
    out = {"sql": sql}
    try:
        before = counters(conn)
        cur = conn.execute(sql)
        out["reported"] = cur.statusmessage
        out["returned"] = [list(r) for r in cur.fetchall()] if cur.description else None
        after = counters(conn)
        delta = {t: [a - b for a, b in zip(v, before.get(t, (0, 0, 0)))] for t, v in after.items()}
        out["receipt"] = {t: dict(zip(("ins", "upd", "del"), d)) for t, d in delta.items() if any(d)}
        out["unflushed counts at the start"] = sum(sum(v) for v in before.values())
        if commit:
            conn.commit()
            out["commit"] = "ok"
        else:
            conn.rollback()
            out["commit"] = "rolled back"
    except psycopg.Error as e:
        out["commit"] = f"{e.sqlstate} {str(e).splitlines()[0]}"
        conn.rollback()
    return out


def main(dsn):
    with psycopg.connect(dsn) as conn:
        out = {"server": conn.execute("SHOW server_version").fetchone()[0]}
        conn.execute(SCHEMA)
        conn.commit()
        conn.execute("SET search_path = trigger_demo")
        conn.commit()
        out["inventory"] = [list(r) for r in conn.execute(INVENTORY)]
        conn.commit()
        out["held"] = attempt(conn, "UPDATE cases SET status = 'closed' WHERE id = 'CASE-2'")
        out["missing"] = attempt(conn, "UPDATE cases SET status = 'closed' WHERE id = 'CASE-9'")
        out["capped"] = attempt(conn, "UPDATE cases SET refund = 900 WHERE id = 'CASE-1' RETURNING id, refund")
        out["preview"] = attempt(conn, "UPDATE cases SET status = 'closed' WHERE id = 'CASE-1' RETURNING id, status", commit=False)
        out["closed"] = attempt(conn, "UPDATE cases SET status = 'closed' WHERE id = 'CASE-1' RETURNING id, status")
        out["closed again"] = attempt(conn, "UPDATE cases SET status = 'closed' WHERE id = 'CASE-1' RETURNING id, status")
        out["rejected"] = attempt(conn, "UPDATE cases SET status = 'rejected' WHERE id = 'CASE-4' RETURNING id, status")
        out["deleted"] = attempt(conn, "DELETE FROM cases WHERE id = 'CASE-3'")
        out["mail rows"] = [list(r) for r in conn.execute("SELECT id, case_id, template FROM mail_queue ORDER BY id")]
        out["case 4 afterwards"] = conn.execute("SELECT status FROM cases WHERE id = 'CASE-4'").fetchone()[0]
        conn.execute("DROP SCHEMA trigger_demo CASCADE")
    return out


if __name__ == "__main__":
    print(json.dumps(main(os.environ["PG_DSN"]), indent=1))
