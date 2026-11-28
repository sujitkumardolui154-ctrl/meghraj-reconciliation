\set ON_ERROR_STOP on
-- R31 PHASE B: ONE actual login acceptance on the local PostgreSQL socket.
-- Run ONLY AS sbi_r31_dbstatus_login, not as postgres or finance report role.
-- NO bank rows, role changes, HBA edits, or application deployment.
BEGIN TRANSACTION READ ONLY;
SET LOCAL statement_timeout = '5s';
SET LOCAL lock_timeout = '1s';
WITH identity AS (
 SELECT
  current_database()='sbi_reconciliation_main'
    AND session_user='sbi_r31_dbstatus_login'
    AND current_user='sbi_r31_dbstatus_login'
    AND current_setting('server_version_num')::integer BETWEEN 160000 AND 169999
    AND current_setting('transaction_read_only')='on'
    AND current_setting('default_transaction_read_only')='on'
    AS identity_and_read_only
), restricted_role AS (
 SELECT count(*)=1 AS restricted
 FROM pg_catalog.pg_roles
 WHERE rolname='sbi_r31_dbstatus_login'
  AND rolcanlogin AND NOT rolsuper AND NOT rolbypassrls
  AND NOT rolcreatedb AND NOT rolcreaterole AND NOT rolreplication
  AND NOT rolinherit
), finance_objects AS (
 SELECT c.oid FROM pg_catalog.pg_class c
 JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
 WHERE n.nspname='sbi'
  AND c.relname IN ('invoice_financial_summary','payment_financial_summary')
  AND c.relkind IN ('r','p','v','m')
), non_system_relations AS (
 SELECT c.oid FROM pg_catalog.pg_class c
 JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
 WHERE c.relkind IN ('r','p','v','m','f')
  AND n.nspname NOT IN ('pg_catalog','information_schema')
  AND n.nspname NOT LIKE 'pg_temp_%'
  AND n.nspname NOT LIKE 'pg_toast%'
), unauthorized_access AS (
 SELECT
  (SELECT count(*) FROM non_system_relations r
   WHERE pg_catalog.has_any_column_privilege(current_user,r.oid,'SELECT')
      OR pg_catalog.has_table_privilege(current_user,r.oid,'INSERT')
      OR pg_catalog.has_any_column_privilege(current_user,r.oid,'UPDATE')
      OR pg_catalog.has_table_privilege(current_user,r.oid,'DELETE')
      OR pg_catalog.has_table_privilege(current_user,r.oid,'TRUNCATE')) AS business_relation_access,
  (SELECT count(*) FROM pg_catalog.pg_auth_members m
    JOIN pg_catalog.pg_roles p ON p.oid=m.member
    WHERE p.rolname=current_user) AS memberships,
  (SELECT count(*) FROM pg_catalog.pg_namespace n
    WHERE n.nspname NOT IN ('pg_catalog','information_schema')
      AND n.nspname NOT LIKE 'pg_temp_%'
      AND n.nspname NOT LIKE 'pg_toast%'
      AND pg_catalog.has_schema_privilege(current_user,n.oid,'CREATE')) AS schema_create,
  pg_catalog.has_database_privilege(
    current_user,current_database(),'CREATE') AS database_create,
  (SELECT count(*) FROM pg_catalog.pg_class c
    JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
    WHERE c.relkind='S'
      AND n.nspname NOT IN ('pg_catalog','information_schema')
      AND n.nspname NOT LIKE 'pg_temp_%'
      AND n.nspname NOT LIKE 'pg_toast%'
      AND (pg_catalog.has_sequence_privilege(current_user,c.oid,'USAGE')
       OR pg_catalog.has_sequence_privilege(current_user,c.oid,'SELECT'))) AS sequence_access,
  (SELECT count(*) FROM pg_catalog.pg_proc p
    JOIN pg_catalog.pg_namespace n ON n.oid=p.pronamespace
    WHERE p.prosecdef
      AND n.nspname NOT IN ('pg_catalog','information_schema')
      AND n.nspname NOT LIKE 'pg_temp_%'
      AND n.nspname NOT LIKE 'pg_toast%'
      AND pg_catalog.has_schema_privilege(current_user,n.oid,'USAGE')
      AND pg_catalog.has_function_privilege(current_user,p.oid,'EXECUTE')
  ) AS definer_access
)
SELECT CASE WHEN
  (SELECT identity_and_read_only FROM identity)
  AND (SELECT restricted FROM restricted_role)
  AND (SELECT count(*) FROM finance_objects)=2
  AND (SELECT business_relation_access=0 AND memberships=0
      AND schema_create=0 AND NOT database_create
      AND sequence_access=0 AND definer_access=0
      FROM unauthorized_access)
 THEN 'R31_DBSTATUS_REAL_RESTRICTED_LOGIN=PASS_METADATA_ONLY'
 ELSE 'STOP_R31_DBSTATUS_REAL_RESTRICTED_LOGIN_OR_PRIVILEGES'
 END;
ROLLBACK;
