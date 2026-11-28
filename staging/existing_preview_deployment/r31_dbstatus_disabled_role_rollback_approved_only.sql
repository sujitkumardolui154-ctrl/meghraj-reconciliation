\set ON_ERROR_STOP on
-- OPTIONAL DBA-APPROVED ROLLBACK ONLY for the disabled role reservation.
-- Never run against an activated/used credential or any other finance role.
BEGIN;
SET LOCAL statement_timeout='8s';
SET LOCAL lock_timeout='2s';
DO $guard$
DECLARE rid oid;
BEGIN
 IF current_database()<>'sbi_reconciliation_main'
 OR current_user<>'postgres' OR session_user<>'postgres'
 OR current_setting('transaction_read_only')<>'off'
 OR current_setting('server_version_num')::int NOT BETWEEN 160000 AND 169999
 THEN
  RAISE EXCEPTION 'STOP_R31_ROLLBACK_WRONG_DB_USER_OR_READ_ONLY';
 END IF;
 SELECT oid INTO rid FROM pg_catalog.pg_roles
 WHERE rolname='sbi_r31_dbstatus_login';
 IF rid IS NULL THEN
  RAISE EXCEPTION 'STOP_R31_ROLLBACK_ROLE_NOT_PRESENT';
 END IF;
 IF EXISTS(SELECT 1 FROM pg_catalog.pg_authid a WHERE oid=rid
    AND (rolcanlogin OR rolpassword IS NOT NULL))
 OR EXISTS(SELECT 1 FROM pg_catalog.pg_auth_members m
    WHERE m.member=rid OR m.roleid=rid)
 OR EXISTS(SELECT 1 FROM pg_catalog.pg_stat_activity
    WHERE usesysid=rid)
 THEN
  RAISE EXCEPTION 'STOP_R31_ROLLBACK_ROLE_IS_ACTIVE_OR_LINKED';
 END IF;
END $guard$;
-- No CASCADE, no REASSIGN OWNED, no deletion of finance data.
DROP ROLE sbi_r31_dbstatus_login;
COMMIT;
SELECT 'R31_DBSTATUS_DISABLED_ROLE_ROLLBACK=COMPLETE_ONLY_IF_EXPLICITLY_APPROVED';
SELECT 'FINANCIAL_APPLY=LOCKED';
SELECT 'PRODUCTION_RELEASE=BLOCKED';
