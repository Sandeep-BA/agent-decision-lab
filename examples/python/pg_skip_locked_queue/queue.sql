-- Author: Sandeep Belgavi. The jobs table and statements used in the guide (PostgreSQL 18).
CREATE TABLE jobs (
  id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  payload     text NOT NULL,
  status      text NOT NULL DEFAULT 'queued',   -- queued, running, done, dead
  attempts    int  NOT NULL DEFAULT 0,
  lease_until timestamptz,
  worker      text
);
CREATE INDEX jobs_claimable ON jobs (id) WHERE status IN ('queued', 'running');

-- Transaction-held claim (run inside BEGIN ... COMMIT around the work)
SELECT id, payload FROM jobs WHERE status = 'queued' ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED;

-- Lease claim, committed at once ($1 lease seconds, $2 worker name)
UPDATE jobs
   SET status = 'running', attempts = attempts + 1,
       lease_until = clock_timestamp() + make_interval(secs => $1), worker = $2
 WHERE id = (SELECT id FROM jobs
              WHERE status = 'queued'
                 OR (status = 'running' AND lease_until < clock_timestamp())
              ORDER BY id LIMIT 1
              FOR UPDATE SKIP LOCKED)
RETURNING id, attempts, worker;

-- Guarded finish: 0 rows means the lease was lost
UPDATE jobs SET status = 'done', lease_until = NULL
 WHERE id = $1 AND worker = $2 AND attempts = $3;

-- Dead-letter exhausted jobs before claiming
UPDATE jobs SET status = 'dead'
 WHERE status = 'running' AND lease_until < clock_timestamp() AND attempts >= 5;
