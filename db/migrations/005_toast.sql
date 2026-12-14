-- PG16 in the official image supports LZ4. Applies only to new writes.
ALTER TABLE spool ALTER COLUMN body SET COMPRESSION lz4;
ALTER TABLE custody ALTER COLUMN leaves SET COMPRESSION lz4;
ALTER TABLE batch_directory ALTER COLUMN ids SET COMPRESSION lz4;
ALTER TABLE batch_directory ALTER COLUMN src SET COMPRESSION lz4;
ALTER TABLE batch_directory ALTER COLUMN dst SET COMPRESSION lz4;

