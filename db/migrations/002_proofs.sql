ALTER TABLE custody ADD COLUMN original_id text, ADD COLUMN object_sha text,
 ADD COLUMN leaves text[], ADD COLUMN challenge_hash text,
 ALTER COLUMN pow_nonce TYPE numeric;
CREATE INDEX payload_idx ON custody(payload_hash);
CREATE INDEX root_idx ON custody(merkle_root);
CREATE TABLE locator (
 batch_id uuid NOT NULL, pos smallint NOT NULL, log_id uuid NOT NULL,
 src text NOT NULL, dst text NOT NULL, leaf text NOT NULL,
 PRIMARY KEY(batch_id,pos));
CREATE INDEX locator_log ON locator(log_id);
CREATE INDEX locator_src ON locator(src);
CREATE INDEX locator_dst ON locator(dst);
CREATE INDEX locator_leaf ON locator(leaf);
CREATE TABLE spool(batch_id uuid PRIMARY KEY, body bytea NOT NULL, queued timestamptz DEFAULT clock_timestamp());
CREATE TABLE deliveries(node text, batch_id uuid REFERENCES spool ON DELETE CASCADE, PRIMARY KEY(node,batch_id));
CREATE INDEX delivery_batch ON deliveries(batch_id);
CREATE UNIQUE INDEX audit_linear ON audit_log(previous_hash);
CREATE UNIQUE INDEX unresolved ON integrity_incidents(batch_id) WHERE resolved_at IS NULL;
CREATE INDEX last_check ON custody(last_verified_at NULLS FIRST);

