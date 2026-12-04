-- Author: Sandeep Belgavi. Use a disposable database.
CREATE TABLE artifact_probe (
  artifact_id bigint PRIMARY KEY,
  created_at timestamptz NOT NULL,
  state text NOT NULL
);
INSERT INTO artifact_probe
SELECT g, timestamptz '2026-01-01' + g * interval '1 second',
  CASE WHEN g <= 10000 AND g % 10 = 0 THEN 'legacy_pending'
       WHEN g % 100 = 7 THEN 'periodic_pending'
       ELSE 'complete' END
FROM generate_series(1, 100000) AS g;
CREATE INDEX artifact_probe_created ON artifact_probe(created_at);
CREATE INDEX artifact_probe_state ON artifact_probe(state);
ANALYZE artifact_probe;
