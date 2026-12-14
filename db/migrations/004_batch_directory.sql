-- Existing locator rows stay readable. New batches use a compact directory.
CREATE TABLE IF NOT EXISTS batch_directory (
    batch_id uuid PRIMARY KEY,
    hints bytea NOT NULL CHECK(octet_length(hints)=2048),
    ids text[] NOT NULL,
    src text[] NOT NULL,
    dst text[] NOT NULL
);
ALTER TABLE batch_directory ALTER COLUMN hints SET STORAGE PLAIN;
CREATE INDEX IF NOT EXISTS custody_object_sha ON custody(object_sha);

