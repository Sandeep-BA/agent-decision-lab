-- Actor attribution in audit rows. Author: Sandeep Belgavi. Synthetic Belgavi's Book Store data.
-- Run with run_probe.py against a scratch database; it drops and recreates two tables.
\set ON_ERROR_STOP 0
SELECT version();
DROP TABLE IF EXISTS refund_audit, refunds;
CREATE TABLE refunds (
  id          bigint PRIMARY KEY,
  case_id     text NOT NULL,
  amount      numeric(10,2) NOT NULL,
  status      text NOT NULL,
  updated_by  text NOT NULL DEFAULT current_user
);
CREATE TABLE refund_audit (
  audit_id      bigserial PRIMARY KEY,
  refund_id     bigint NOT NULL,
  old_status    text,
  new_status    text,
  db_role       text NOT NULL,
  actor_type    text NOT NULL CHECK (actor_type IN ('person','agent','job')),
  actor_id      text NOT NULL,
  on_behalf_of  text,
  run_id        text,
  model_version text,
  at            timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE OR REPLACE FUNCTION audit_refund() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
  a_type text := nullif(current_setting('app.actor_type', true), '');
  a_id   text := nullif(current_setting('app.actor_id', true), '');
BEGIN
  IF a_type IS NULL OR a_id IS NULL THEN
    RAISE EXCEPTION 'refund % changed without an actor (set app.actor_type and app.actor_id in this transaction)', NEW.id;
  END IF;
  IF a_type = 'agent' AND (nullif(current_setting('app.on_behalf_of', true), '') IS NULL OR nullif(current_setting('app.run_id', true), '') IS NULL) THEN
    RAISE EXCEPTION 'agent change to refund % needs on_behalf_of and run_id', NEW.id;
  END IF;
  INSERT INTO refund_audit(refund_id, old_status, new_status, db_role, actor_type, actor_id, on_behalf_of, run_id, model_version)
  VALUES (NEW.id, OLD.status, NEW.status, current_user, a_type, a_id,
          nullif(current_setting('app.on_behalf_of', true), ''), nullif(current_setting('app.run_id', true), ''),
          nullif(current_setting('app.model_version', true), ''));
  RETURN NEW;
END $$;
CREATE TRIGGER refunds_audit BEFORE UPDATE ON refunds FOR EACH ROW EXECUTE FUNCTION audit_refund();
INSERT INTO refunds(id, case_id, amount, status) VALUES (1, 'CASE-2101', 640.00, 'proposed'), (2, 'CASE-2102', 1250.00, 'proposed'), (3, 'CASE-2103', 300.00, 'proposed');

\echo '--- request 1: agent run, transaction-local settings'
BEGIN;
SELECT set_config('app.actor_type', 'agent', true), set_config('app.actor_id', 'refund-agent', true),
       set_config('app.on_behalf_of', 'geetha', true), set_config('app.run_id', 'run-7f3a', true),
       set_config('app.model_version', 'model-2026-11-01', true);
UPDATE refunds SET status = 'approved' WHERE id = 1;
COMMIT;
\echo '--- request 2 on the same pooled session, nothing set: must fail'
UPDATE refunds SET status = 'approved' WHERE id = 2;
\echo '--- request 3: session-level SET by a careless handler'
SET app.actor_type = 'agent'; SET app.actor_id = 'refund-agent'; SET app.on_behalf_of = 'geetha'; SET app.run_id = 'run-7f3a';
UPDATE refunds SET status = 'approved' WHERE id = 2;
\echo '--- request 4: a different person (Jenya) reuses the session and sets nothing: inherits the agent identity'
UPDATE refunds SET status = 'rejected' WHERE id = 3;
RESET ALL;
\echo '--- request 5: after RESET ALL nothing leaks'
UPDATE refunds SET status = 'approved' WHERE id = 3;
\echo '--- request 6: agent without on_behalf_of: must fail'
BEGIN;
SELECT set_config('app.actor_type', 'agent', true), set_config('app.actor_id', 'refund-agent', true);
UPDATE refunds SET status = 'approved' WHERE id = 3;
ROLLBACK;
SELECT refund_id, old_status, new_status, db_role, actor_type, actor_id, on_behalf_of, run_id, model_version FROM refund_audit ORDER BY audit_id;
SELECT id, status, updated_by FROM refunds ORDER BY id;
