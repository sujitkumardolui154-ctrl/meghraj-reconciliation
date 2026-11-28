\set ON_ERROR_STOP on
-- R31.2: Inspect ONLY structural metadata of two already-verified
-- central finance summary objects. No SELECT from user/finance tables,
-- no credentials, no role changes, no migrations and no deployment.
BEGIN TRANSACTION READ ONLY;
SET LOCAL statement_timeout = '10s';
SET LOCAL lock_timeout = '2s';
SET LOCAL idle_in_transaction_session_timeout = '25s';

DO $guard$
BEGIN
  IF current_database()<>'sbi_reconciliation_main'
     OR session_user<>'postgres'
     OR current_user<>'postgres'
     OR current_setting('transaction_read_only')<>'on'
     OR current_setting('server_version_num')::integer NOT BETWEEN 160000 AND 169999
  THEN
    RAISE EXCEPTION 'STOP_R31_CENTRAL_SUMMARY_SCHEMA_IDENTITY_OR_READ_ONLY_INVALID';
  END IF;
  IF (
    SELECT COUNT(*)
    FROM pg_catalog.pg_class c
    JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
    WHERE c.relname IN ('invoice_financial_summary','payment_financial_summary')
      AND c.relkind IN ('r','p','v','m')
      AND n.nspname NOT IN ('pg_catalog','information_schema')
      AND n.nspname NOT LIKE 'pg_temp_%'
      AND n.nspname NOT LIKE 'pg_toast%'
  )<>2 THEN
    RAISE EXCEPTION 'STOP_R31_CENTRAL_SUMMARY_SCHEMA_EXPECTED_TWO_OBJECTS';
  END IF;
END $guard$;

SELECT 'R31_CENTRAL_SUMMARY_SCHEMA_IDENTITY=PASS_READONLY_POSTGRES16';
WITH targets AS (
 SELECT c.oid,c.relname,c.relkind,c.relrowsecurity,c.relforcerowsecurity,
        c.reloptions,n.nspname,
        pg_catalog.has_table_privilege('sbi_pr129_report_login',c.oid,'SELECT') AS can_select
 FROM pg_catalog.pg_class c
 JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
 WHERE c.relname IN ('invoice_financial_summary','payment_financial_summary')
   AND c.relkind IN ('r','p','v','m')
   AND n.nspname NOT IN ('pg_catalog','information_schema')
   AND n.nspname NOT LIKE 'pg_temp_%'
   AND n.nspname NOT LIKE 'pg_toast%'
)
SELECT pg_catalog.json_build_object(
    'schema_only', true,
    'financial_rows_accessed', false,
    'app_deployed', false,
    'central_employee_rls_verified', false,
    'objects', (
      SELECT pg_catalog.json_agg(
        pg_catalog.json_build_object(
          'schema_name',t.nspname,
          'object_name',t.relname,
          'relation_type',CASE t.relkind
            WHEN 'r' THEN 'table'
            WHEN 'p' THEN 'partitioned_table'
            WHEN 'v' THEN 'view'
            WHEN 'm' THEN 'materialized_view'
            ELSE 'unexpected' END,
          'rls_enabled',t.relrowsecurity,
          'rls_forced',t.relforcerowsecurity,
          'view_security_invoker',
             ('security_invoker=true'=ANY(COALESCE(t.reloptions,ARRAY[]::text[]))),
          'report_reader_select',t.can_select,
          'column_count',(
            SELECT count(*) FROM pg_catalog.pg_attribute a
            WHERE a.attrelid=t.oid AND a.attnum>0 AND NOT a.attisdropped
          ),
          'columns',(
            SELECT COALESCE(pg_catalog.json_agg(
              pg_catalog.json_build_object(
                'name',a.attname,
                'type',pg_catalog.format_type(a.atttypid,a.atttypmod)
              ) ORDER BY a.attnum
            ),'[]'::json)
            FROM pg_catalog.pg_attribute a
            WHERE a.attrelid=t.oid AND a.attnum>0 AND NOT a.attisdropped
          )
        ) ORDER BY t.nspname,t.relname
      ) FROM targets t
    )
)::text;
SELECT 'R31_CENTRAL_SUMMARY_EMPLOYEE_ISOLATION=NOT_ESTABLISHED';
SELECT 'R31_CENTRAL_SUMMARY_APP_CONNECTION=NOT_CONFIGURED';
SELECT 'R31_CENTRAL_SUMMARY_FINANCIAL_APPLY=LOCKED';
SELECT 'R31_CENTRAL_SUMMARY_PRODUCTION_RELEASE=BLOCKED';
ROLLBACK;
