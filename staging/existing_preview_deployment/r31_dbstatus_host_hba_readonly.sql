\set ON_ERROR_STOP on
-- R31 G1: READ ONLY pg_hba local-socket authentication discovery.
-- No passwords, rule text, file paths, DB rows or network changes printed.
BEGIN TRANSACTION READ ONLY;
SET LOCAL statement_timeout='5s';
SET LOCAL lock_timeout='1s';
DO $gate$
BEGIN
 IF current_database()<>'sbi_reconciliation_main'
 OR session_user<>'postgres' OR current_user<>'postgres'
 OR current_setting('transaction_read_only')<>'on'
 OR current_setting('server_version_num')::int NOT BETWEEN 160000 AND 169999
 THEN
   RAISE EXCEPTION 'STOP_R31_DBSTATUS_HOST_AUTH_WRONG_DB_OR_IDENTITY';
 END IF;
END $gate$;
WITH local_rules AS (
 SELECT rule_number,auth_method,error,
   (database && ARRAY['sbi_reconciliation_main','all']) AS db_candidate,
   (user_name && ARRAY['sbi_r31_dbstatus_login','all']) AS user_candidate
 FROM pg_catalog.pg_hba_file_rules
 WHERE type='local' OR error IS NOT NULL
), candidate AS (
 SELECT * FROM local_rules WHERE db_candidate AND user_candidate AND error IS NULL
)
SELECT pg_catalog.json_build_object(
 'scope','R31_DBSTATUS_LOCAL_PG_HBA_READONLY',
 'pg16',true,
 'role_exists',EXISTS(SELECT 1 FROM pg_catalog.pg_roles
   WHERE rolname='sbi_r31_dbstatus_login'),
 'hba_parse_errors',(SELECT count(*) FROM pg_catalog.pg_hba_file_rules
   WHERE error IS NOT NULL),
 'local_rules',(SELECT count(*) FROM local_rules WHERE rule_number IS NOT NULL),
 'candidate_first_rule_number',(SELECT min(rule_number) FROM candidate),
 'candidate_first_method',(SELECT auth_method FROM candidate
   ORDER BY rule_number LIMIT 1),
 'candidate_scram_rule_count',(SELECT count(*) FROM candidate
   WHERE auth_method='scram-sha-256'),
 'candidate_peer_rule_count',(SELECT count(*) FROM candidate
   WHERE auth_method='peer'),
 'candidate_trust_rule_count',(SELECT count(*) FROM candidate
   WHERE auth_method='trust'),
 'candidate_reject_rule_count',(SELECT count(*) FROM candidate
   WHERE auth_method='reject'),
 'review_order_and_role_group_rules',true,
 'hba_modified',false,
 'credentials_created',false,
 'financial_apply_locked',true,
 'production_release_blocked',true
)::text;
ROLLBACK;
