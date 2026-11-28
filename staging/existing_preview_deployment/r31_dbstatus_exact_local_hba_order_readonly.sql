\set ON_ERROR_STOP on
-- R31: ONE narrow existing-host PG16 HBA order inspection.
-- Reads only pg_hba_file_rules metadata; no config paths/contents/passwords.
-- No HBA edit, reload, DB roles or finance data access.
BEGIN TRANSACTION READ ONLY;
SET LOCAL statement_timeout='5s';
SET LOCAL lock_timeout='1s';

DO $guard$
BEGIN
 IF current_database()<>'sbi_reconciliation_main'
 OR session_user<>'postgres'
 OR current_user<>'postgres'
 OR current_setting('transaction_read_only')<>'on'
 OR current_setting('server_version_num')::int NOT BETWEEN 160000 AND 169999
 THEN
    RAISE EXCEPTION 'STOP_R31_DBSTATUS_HBA_EXACT_ORDER_WRONG_IDENTITY';
 END IF;
END $guard$;

WITH hba AS (
 SELECT rule_number,line_number,type,auth_method,database,user_name,error
 FROM pg_catalog.pg_hba_file_rules
), local_rules AS (
 SELECT rule_number,line_number,auth_method,
   'sbi_reconciliation_main'=ANY(database) AS db_exact,
   'all'=ANY(database) AS db_all,
   'sbi_r31_dbstatus_login'=ANY(user_name) AS user_exact,
   'all'=ANY(user_name) AS user_all,
   EXISTS(SELECT 1 FROM unnest(COALESCE(database,ARRAY[]::text[])) AS v
     WHERE v IN ('sameuser','samerole')
        OR left(v,1) IN ('/','@')) AS complex_db,
   EXISTS(SELECT 1 FROM unnest(COALESCE(user_name,ARRAY[]::text[])) AS v
     WHERE left(v,1) IN ('/','@','+')) AS complex_user
 FROM hba WHERE type='local' AND error IS NULL
), simple_matches AS (
 SELECT * FROM local_rules
 WHERE (db_exact OR db_all) AND (user_exact OR user_all)
)
SELECT pg_catalog.json_build_object(
 'scope','R31_DBSTATUS_EXACT_LOCAL_HBA_ORDER_READONLY',
 'hba_parse_errors',(SELECT count(*) FROM hba WHERE error IS NOT NULL),
 'local_rule_count',(SELECT count(*) FROM local_rules),
 'first_plain_matching_rule',(SELECT min(rule_number) FROM simple_matches),
 'first_plain_matching_method',(SELECT auth_method FROM simple_matches
   ORDER BY rule_number LIMIT 1),
 'complex_local_rules_needing_private_DBA_review',(SELECT count(*)
   FROM local_rules WHERE complex_db OR complex_user),
 'ordered_local_rule_classifications',(
   SELECT COALESCE(pg_catalog.json_agg(pg_catalog.json_build_object(
      'rule_number',rule_number,'line_number',line_number,
      'auth_method',auth_method,
      'database_match',CASE
        WHEN db_exact THEN 'EXACT'
        WHEN db_all THEN 'ALL'
        WHEN complex_db THEN 'COMPLEX_REVIEW'
        ELSE 'OTHER' END,
      'role_match',CASE
        WHEN user_exact THEN 'EXACT'
        WHEN user_all THEN 'ALL'
        WHEN complex_user THEN 'COMPLEX_REVIEW'
        ELSE 'OTHER' END,
      'plain_candidate',(db_exact OR db_all) AND (user_exact OR user_all)
   ) ORDER BY rule_number),'[]'::json) FROM local_rules
 ),
 'hba_modified',false,
 'hba_reloaded',false,
 'role_created',false,
 'deployment_authorized',false,
 'financial_apply_locked',true,
 'production_release_blocked',true
)::text;
ROLLBACK;
