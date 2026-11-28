\set ON_ERROR_STOP on
-- DBA-APPROVED PHASE B LOGIN DEACTIVATION; DDL WRITE, not a test.
-- Does NOT change pg_hba.conf or any existing report/finance role.
BEGIN;
SET LOCAL statement_timeout='8s';
SET LOCAL lock_timeout='2s';
DO $guard$
BEGIN
 IF current_database()<>'sbi_reconciliation_main'
 OR session_user<>'postgres' OR current_user<>'postgres'
 OR current_setting('transaction_read_only')<>'off'
 OR current_setting('server_version_num')::int NOT BETWEEN 160000 AND 169999
 OR NOT EXISTS (
    SELECT 1 FROM pg_catalog.pg_roles
    WHERE rolname='sbi_r31_dbstatus_login'
 ) THEN
  RAISE EXCEPTION 'STOP_R31_PHASE_B_DEACTIVATE_WRONG_ROLE_OR_CONTEXT';
 END IF;
END $guard$;
-- Prevent future authentication and invalidate this dedicated role's secret.
-- Does not terminate existing sessions. DBA must handle live sessions,
-- secret unmounting, and HBA rollback under separate security approval.
ALTER ROLE sbi_r31_dbstatus_login NOLOGIN PASSWORD NULL;
COMMIT;
SELECT 'R31_DBSTATUS_PHASE_B_LOGIN=DISABLED_PASSWORD_NULL';
SELECT 'R31_DBSTATUS_HBA_ROLLBACK=SEPARATE_APPROVED_ACTION_REQUIRED';
SELECT 'FINANCIAL_APPLY=LOCKED';
SELECT 'PRODUCTION_RELEASE=BLOCKED';
