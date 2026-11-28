\set ON_ERROR_STOP on
-- R31 Stage 2: discover ONLY existing CENTRAL PostgreSQL metadata.
-- No finance rows, owner identifiers, passwords, role changes or writes.
-- Execute manually in an EXISTING, authorized sbi_pr129_report_login session.
-- This is NOT a deployment, migration, tenant RLS test, or financial release.
BEGIN TRANSACTION READ ONLY;
SET LOCAL statement_timeout = '10s';
SET LOCAL lock_timeout = '2s';
SET LOCAL idle_in_transaction_session_timeout = '30s';

DO $guard$
BEGIN
  IF current_database() <> 'sbi_reconciliation_main'
     OR session_user <> 'sbi_pr129_report_login'
     OR current_user <> 'sbi_pr129_report_login'
     OR current_setting('transaction_read_only') <> 'on'
     OR current_setting('server_version_num')::int NOT BETWEEN 160000 AND 169999
  THEN
    RAISE EXCEPTION 'STOP_R31_CENTRAL_PG_EXACT_DATABASE_ROLE_OR_READONLY_SESSION_REQUIRED';
  END IF;
  IF NOT EXISTS (
    SELECT 1 FROM pg_catalog.pg_roles
    WHERE rolname=session_user AND rolcanlogin AND NOT rolsuper
      AND NOT rolbypassrls AND NOT rolcreatedb AND NOT rolcreaterole
  ) THEN
    RAISE EXCEPTION 'STOP_R31_CENTRAL_PG_RESTRICTED_REPORT_LOGIN_REQUIRED';
  END IF;
END $guard$;

SELECT 'R31_CENTRAL_PG_EXACT_MAIN_READONLY_SESSION=PASS';
SELECT 'R31_CENTRAL_PG_TARGET_PRODUCTION_FINANCIAL_WRITES=NONE';
SELECT 'R31_CENTRAL_PG_SCHEMA_CATALOG_ONLY=TRUE';

-- Report only aggregate structural metadata. No SELECT from customer tables.
WITH target AS (
 SELECT c.oid,n.nspname,c.relname,c.relkind,c.relrowsecurity,c.relforcerowsecurity,
        has_table_privilege(session_user,c.oid,'SELECT') AS can_select,
        (
          has_table_privilege(session_user,c.oid,'INSERT')
          OR has_table_privilege(session_user,c.oid,'UPDATE')
          OR has_table_privilege(session_user,c.oid,'DELETE')
          OR has_table_privilege(session_user,c.oid,'TRUNCATE')
        ) AS can_write
 FROM pg_catalog.pg_class c
 JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
 WHERE c.relname IN ('invoice_financial_summary','payment_financial_summary')
   AND n.nspname NOT IN ('pg_catalog','information_schema')
   AND n.nspname NOT LIKE 'pg_temp_%'
   AND n.nspname NOT LIKE 'pg_toast%'
   AND c.relkind IN ('r','p','v','m')
),
keys AS (
 SELECT t.oid, count(*) FILTER (
  WHERE a.attname IN ('owner_uid','tenant_id','organization_id','organisation_id')
   AND a.attnum>0 AND NOT a.attisdropped
 ) AS owner_key_count
 FROM target t
 LEFT JOIN pg_catalog.pg_attribute a ON a.attrelid=t.oid
 GROUP BY t.oid
)
SELECT 'R31_CENTRAL_PG_SUMMARY_RELATIONS_FOUND='||count(*)::text
FROM target;
WITH target AS (
 SELECT c.oid, c.relname,
        has_table_privilege(session_user,c.oid,'SELECT') AS readable,
        has_table_privilege(session_user,c.oid,'INSERT')
          OR has_table_privilege(session_user,c.oid,'UPDATE')
          OR has_table_privilege(session_user,c.oid,'DELETE')
          OR has_table_privilege(session_user,c.oid,'TRUNCATE') AS writable
 FROM pg_catalog.pg_class c
 JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
 WHERE c.relname IN ('invoice_financial_summary','payment_financial_summary')
   AND n.nspname NOT IN ('pg_catalog','information_schema')
   AND n.nspname NOT LIKE 'pg_temp_%'
   AND n.nspname NOT LIKE 'pg_toast%'
   AND c.relkind IN ('r','p','v','m')
)
SELECT 'R31_CENTRAL_PG_SUMMARY_RELATIONS_SELECTABLE='||
       count(*) FILTER (WHERE readable)::text
FROM target;
WITH target AS (
 SELECT c.oid,
        has_table_privilege(session_user,c.oid,'INSERT')
          OR has_table_privilege(session_user,c.oid,'UPDATE')
          OR has_table_privilege(session_user,c.oid,'DELETE')
          OR has_table_privilege(session_user,c.oid,'TRUNCATE') AS writable
 FROM pg_catalog.pg_class c
 JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
 WHERE c.relname IN ('invoice_financial_summary','payment_financial_summary')
   AND n.nspname NOT IN ('pg_catalog','information_schema')
   AND n.nspname NOT LIKE 'pg_temp_%'
   AND n.nspname NOT LIKE 'pg_toast%'
   AND c.relkind IN ('r','p','v','m')
)
SELECT 'R31_CENTRAL_PG_SUMMARY_RELATIONS_WITH_WRITE_GRANTS='||
       count(*) FILTER (WHERE writable)::text
FROM target;
SELECT 'R31_CENTRAL_PG_READER_ROLE_MEMBERSHIP='||
  CASE WHEN EXISTS (
    SELECT 1 FROM pg_catalog.pg_roles
    WHERE rolname='sbi_report_reader'
  ) AND pg_catalog.pg_has_role(
   (SELECT oid FROM pg_catalog.pg_roles WHERE rolname=session_user),
   (SELECT oid FROM pg_catalog.pg_roles WHERE rolname='sbi_report_reader'),
   'member')
  THEN 'PRESENT' ELSE 'NOT_CONFIRMED' END;
-- A matching column/name is *not* tenant isolation proof. No RLS acceptance
-- inferred from catalog metadata. Do not include owner UID values in outputs.
SELECT 'R31_CENTRAL_PG_EMPLOYEE_OWNER_RLS=NOT_VERIFIED';
SELECT 'R31_CENTRAL_PG_SOURCE_MAPPING_FOR_PERMANENT_APP=NOT_APPROVED';
SELECT 'R31_CENTRAL_PG_RUNTIME_DATABASE_CONNECTION_FROM_LOGIN=NOT_TESTED';
SELECT 'R31_CENTRAL_PG_REAL_HTTPS_TENANT_ACCESS=NOT_TESTED';
SELECT 'R31_CENTRAL_PG_FINANCIAL_APPLY=LOCKED';
SELECT 'R31_CENTRAL_PG_PRODUCTION_RELEASE=BLOCKED';
ROLLBACK;
