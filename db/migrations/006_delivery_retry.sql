-- Keep failed objects durable but allow later jobs to pass them.
ALTER TABLE deliveries ADD COLUMN IF NOT EXISTS eligible_at timestamptz NOT NULL DEFAULT now();
CREATE INDEX IF NOT EXISTS delivery_ready ON deliveries(node,eligible_at,batch_id);

