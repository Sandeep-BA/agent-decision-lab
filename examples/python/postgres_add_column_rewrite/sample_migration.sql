-- Synthetic migration for a fictional book store orders table. Author: Sandeep Belgavi.
ALTER TABLE orders ADD COLUMN checked_at timestamptz;
ALTER TABLE orders ADD COLUMN status text DEFAULT 'pending';
ALTER TABLE orders ADD COLUMN ref uuid DEFAULT gen_random_uuid();
ALTER TABLE orders ALTER COLUMN qty TYPE bigint; -- rewrite-ok: scheduled in the maintenance window
