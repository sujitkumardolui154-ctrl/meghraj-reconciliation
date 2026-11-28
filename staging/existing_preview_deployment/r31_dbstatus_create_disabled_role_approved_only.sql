\set ON_ERROR_STOP on
-- R31 G1. Role RESERVATION only: this script WRITES PostgreSQL ROLE CATALOG.
-- Run ONLY after explicit DBA/owner approval. Starts NOLOGIN, PASSWORD NULL.
-- Does not create any DB/table, alter existing finance roles, add HBA, or deploy.
BEGIN;
SET LOCAL statement_timeout='10s';
SET LOCAL lock_timeout='2s';

DO $guard$
BEGIN
 IF current_database()<>'sbi_reconciliation_main'
 OR session_user<>'postgres' OR current_user<>'postgres'
 OR current_setting('transaction_read_only')<>'off'
 OR current_setting('server_version_num')::int NOT BETWEEN 160000 AND 169999
 THEN
  RAISE EXCEPTION 'STOP_R31_ROLE_PROVISION_WRONG_DB_IDENTITY_OR_READONLY';
 END IF;
 IF EXISTS (SELECT 1 FROM pg_catalog.pg_roles
            WHERE rolname='sbi_r31_dbstatus_login') THEN
  RAISE EXCEPTION 'STOP_R31_DBSTATUS_ROLE_ALREADY_EXISTS_NO_OVERWRITE';
 END IF;
 IF (SELECT count(*) FROM pg_catalog.pg_class c
     JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
     WHERE n.nspname='sbi'
       AND c.relname IN ('invoice_financial_summary','payment_financial_summary')
       AND c.relkind IN ('v','r','p','m'))<>2 THEN
  RAISE EXCEPTION 'STOP_R31_DBSTATUS_MAIN_SCHEMA_CHANGED';
 END IF;
END $guard$;

-- Explicitly unusable for authentication until a SEPARATE approved
-- SCRAM/password/HBA activation. No secret is required at this phase.
CREATE ROLE sbi_r31_dbstatus_login
  NOLOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE
  NOREPLICATION NOBYPASSRLS CONNECTION LIMIT 2 PASSWORD NULL;

-- Conservative defaults if and only if later enabled with DBA approval.
ALTER ROLE sbi_r31_dbstatus_login SET default_transaction_read_only TO on;
ALTER ROLE sbi_r31_dbstatus_login SET statement_timeout TO '3000ms';
ALTER ROLE sbi_r31_dbstatus_login SET search_path TO pg_catalog;

-- Fail the entire transaction if existing PUBLIC grants accidentally
-- confer any business data access on this otherwise empty role.
DO $verify$
DECLARE rid oid;
BEGIN
 SELECT oid INTO rid FROM pg_catalog.pg_roles
 WHERE rolname='sbi_r31_dbstatus_login';
 IF rid IS NULL
 OR EXISTS (SELECT 1 FROM pg_catalog.pg_roles
            WHERE oid=rid
              AND (rolcanlogin OR rolsuper OR rolcreatedb OR rolcreaterole
                OR rolreplication OR rolbypassrls OR rolinherit))
 OR EXISTS (SELECT 1 FROM pg_catalog.pg_authid
            WHERE oid=rid AND rolpassword IS NOT NULL)
 OR EXISTS (SELECT 1 FROM pg_catalog.pg_auth_members WHERE member=rid)
 OR EXISTS (SELECT 1 FROM pg_catalog.pg_class c
   JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
   WHERE c.relkind IN ('r','p','v','m','f')
     AND n.nspname NOT IN ('pg_catalog','information_schema')
     AND n.nspname NOT LIKE 'pg_temp_%'
     AND n.nspname NOT LIKE 'pg_toast%'
     AND (pg_catalog.has_any_column_privilege(rid,c.oid,'SELECT')
      OR pg_catalog.has_table_privilege(rid,c.oid,'INSERT')
      OR pg_catalog.has_any_column_privilege(rid,c.oid,'UPDATE')
      OR pg_catalog.has_table_privilege(rid,c.oid,'DELETE')
      OR pg_catalog.has_table_privilege(rid,c.oid,'TRUNCATE')))
 OR EXISTS (SELECT 1 FROM pg_catalog.pg_namespace n
   WHERE n.nspname NOT IN ('pg_catalog','information_schema')
     AND n.nspname NOT LIKE 'pg_temp_%'
     AND n.nspname NOT LIKE 'pg_toast%'
     AND pg_catalog.has_schema_privilege(rid,n.oid,'CREATE'))
 OR pg_catalog.has_database_privilege(rid,current_database(),'CREATE')
 OR EXISTS (SELECT 1 FROM pg_catalog.pg_class c
   JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
   WHERE c.relkind='S'
     AND n.nspname NOT IN ('pg_catalog','information_schema')
     AND n.nspname NOT LIKE 'pg_temp_%'
     AND n.nspname NOT LIKE 'pg_toast%'
     AND (pg_catalog.has_sequence_privilege(rid,c.oid,'USAGE')
      OR pg_catalog.has_sequence_privilege(rid,c.oid,'SELECT')))
 OR EXISTS (SELECT 1 FROM pg_catalog.pg_proc p
   JOIN pg_catalog.pg_namespace n ON n.oid=p.pronamespace
   WHERE p.prosecdef
     AND n.nspname NOT IN ('pg_catalog','information_schema')
     AND n.nspname NOT LIKE 'pg_temp_%'
     AND n.nspname NOT LIKE 'pg_toast%'
     AND pg_catalog.has_function_privilege(rid,p.oid,'EXECUTE')
     AND pg_catalog.has_schema_privilege(rid,n.oid,'USAGE'))
 THEN
   RAISE EXCEPTION 'STOP_R31_ROLE_HAS_UNAPPROVED_EFFECTIVE_PRIVILEGES_ROLLBACK';
 END IF;
END $verify$;

COMMIT;
SELECT 'R31_DBSTATUS_ROLE_RESERVED=NOLOGIN_PASSWORD_NULL_METADATA_ONLY';
SELECT 'R31_DBSTATUS_ROLE_ACTIVATION=NOT_PERFORMED';
SELECT 'R31_DBSTATUS_FINANCIAL_APPLY=LOCKED';
SELECT 'R31_DBSTATUS_PRODUCTION_RELEASE=BLOCKED';
