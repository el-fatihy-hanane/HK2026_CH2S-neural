-- The anonymous dashboard can only read the fields referenced by its panels.
\getenv reader_password HK_DASHBOARD_PASSWORD
BEGIN;
CREATE ROLE hk_dashboard LOGIN PASSWORD :'reader_password' CONNECTION LIMIT 8;
ALTER ROLE hk_dashboard SET statement_timeout='4s';
ALTER ROLE hk_dashboard SET default_transaction_read_only=on;
GRANT USAGE ON SCHEMA public TO hk_dashboard;
GRANT SELECT (id,at,batch_id,sender_pseudo,cause,http_code) ON rejections TO hk_dashboard;
GRANT SELECT (seq,batch_id,source_module,received_at,event_count,merkle_root,
  previous_hash,current_hash,key_fingerprint,integrity_status) ON custody TO hk_dashboard;
GRANT SELECT (id,detected_at,node,object_key,status,resolved_at,expected_sha256,found_sha256) ON integrity_incidents TO hk_dashboard;
GRANT SELECT (seq,at,action,role,case_id,reason,result,current_hash,previous_hash) ON audit_log TO hk_dashboard;
COMMIT;

