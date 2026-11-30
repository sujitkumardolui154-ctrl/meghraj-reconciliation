\set ON_ERROR_STOP on
-- Stage 16.53 — independent read-only acceptance script, archived as a
-- repeatable check of the disposable database only. Real signed Firebase
-- HTTPS sessions are NOT tested by SET SESSION AUTHORIZATION.
-- Require DBA-controlled, disposable PostgreSQL test context.
BEGIN READ ONLY;
DO $guard$
BEGIN
  IF current_database() <> 'sbi_stage16_disposable_qa'
  OR current_user <> 'postgres'
  OR (SELECT COUNT(*) FROM sbi_auth.role_owner_map) <> 2
  OR (SELECT COUNT(DISTINCT owner_uid) FROM sbi_auth.role_owner_map) <> 2
  OR EXISTS(
    SELECT 1 FROM sbi_auth.role_owner_map
    WHERE owner_uid LIKE 'synthetic-%'
  )
  THEN
    RAISE EXCEPTION 'REAL_OWNER_MAPPING_INVALID';
  END IF;
END
$guard$;
COMMIT;
SELECT 'TWO_REAL_OWNER_MAPPINGS=PASS';

SET SESSION AUTHORIZATION stage16_login_a;
BEGIN READ ONLY;
DO $qa$
BEGIN
 IF sbi_auth.current_owner_uid() IS NULL
 OR NOT row_security_active('sbi.invoices')
 OR (SELECT COUNT(*) FROM sbi.invoices) <> 1
 OR (SELECT COUNT(*) FROM sbi.payments) <> 1
 OR (SELECT COUNT(*) FROM sbi.allocations) <> 1
 OR (SELECT COUNT(*) FROM sbi.invoices
     WHERE owner_uid <> sbi_auth.current_owner_uid()) <> 0
 THEN RAISE EXCEPTION 'OWNER_A_RLS_FAILED'; END IF;
END
$qa$;
COMMIT;
SELECT 'REAL_OWNER_A_RLS=PASS';
RESET SESSION AUTHORIZATION;

SET SESSION AUTHORIZATION stage16_login_b;
BEGIN READ ONLY;
DO $qa$
BEGIN
 IF sbi_auth.current_owner_uid() IS NULL
 OR NOT row_security_active('sbi.invoices')
 OR (SELECT COUNT(*) FROM sbi.invoices) <> 1
 OR (SELECT COUNT(*) FROM sbi.payments) <> 1
 OR (SELECT COUNT(*) FROM sbi.allocations) <> 1
 OR (SELECT COUNT(*) FROM sbi.invoices
     WHERE owner_uid <> sbi_auth.current_owner_uid()) <> 0
 THEN RAISE EXCEPTION 'OWNER_B_RLS_FAILED'; END IF;
END
$qa$;
COMMIT;
SELECT 'REAL_OWNER_B_RLS=PASS';
RESET SESSION AUTHORIZATION;
