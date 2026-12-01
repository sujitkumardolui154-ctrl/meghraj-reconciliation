\set ON_ERROR_STOP on
-- STAGE 16.28, recreated from operator-supplied source (2026-12-01).
-- DISPOSABLE DATABASE ONLY; NEVER execute against main or staging.
-- Preserved for review. Not a production-approved migration.
BEGIN;

DO $guard$
BEGIN
  IF current_database() <> 'sbi_stage16_disposable_qa'
  THEN
    RAISE EXCEPTION 'STAGE16_UNAUTHORIZED_DATABASE';
  END IF;
END
$guard$;

CREATE ROLE sbi_stage16_tenant_reader
  NOLOGIN NOSUPERUSER NOCREATEDB
  NOCREATEROLE NOBYPASSRLS;

CREATE SCHEMA sbi_auth AUTHORIZATION postgres;
REVOKE ALL ON SCHEMA sbi_auth FROM PUBLIC;

CREATE TABLE sbi_auth.role_owner_map (
  db_role name PRIMARY KEY,
  owner_uid text NOT NULL UNIQUE,
  CHECK (length(owner_uid) BETWEEN 1 AND 200)
);
REVOKE ALL ON sbi_auth.role_owner_map FROM PUBLIC;

CREATE FUNCTION sbi_auth.current_owner_uid()
RETURNS text
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = pg_catalog, sbi_auth
AS $function$
  SELECT m.owner_uid
  FROM sbi_auth.role_owner_map m
  JOIN pg_catalog.pg_roles r
    ON r.rolname = m.db_role
  WHERE m.db_role = session_user::name
    AND r.rolcanlogin
    AND NOT r.rolsuper
    AND NOT r.rolbypassrls
$function$;

REVOKE ALL ON FUNCTION sbi_auth.current_owner_uid() FROM PUBLIC;
GRANT USAGE ON SCHEMA sbi_auth TO sbi_stage16_tenant_reader;
GRANT EXECUTE ON FUNCTION sbi_auth.current_owner_uid()
  TO sbi_stage16_tenant_reader;

ALTER TABLE sbi.invoices
  ADD COLUMN owner_uid text NOT NULL;
ALTER TABLE sbi.payments
  ADD COLUMN owner_uid text NOT NULL;
ALTER TABLE sbi.reconciliation_runs
  ADD COLUMN owner_uid text NOT NULL;

ALTER TABLE sbi.invoices ENABLE ROW LEVEL SECURITY;
ALTER TABLE sbi.invoices FORCE ROW LEVEL SECURITY;

ALTER TABLE sbi.payments ENABLE ROW LEVEL SECURITY;
ALTER TABLE sbi.payments FORCE ROW LEVEL SECURITY;

ALTER TABLE sbi.reconciliation_runs ENABLE ROW LEVEL SECURITY;
ALTER TABLE sbi.reconciliation_runs FORCE ROW LEVEL SECURITY;

ALTER TABLE sbi.allocations ENABLE ROW LEVEL SECURITY;
ALTER TABLE sbi.allocations FORCE ROW LEVEL SECURITY;

CREATE POLICY invoice_owner_read
ON sbi.invoices FOR SELECT
TO sbi_stage16_tenant_reader
USING (owner_uid = sbi_auth.current_owner_uid());

CREATE POLICY payment_owner_read
ON sbi.payments FOR SELECT
TO sbi_stage16_tenant_reader
USING (owner_uid = sbi_auth.current_owner_uid());

CREATE POLICY run_owner_read
ON sbi.reconciliation_runs FOR SELECT
TO sbi_stage16_tenant_reader
USING (owner_uid = sbi_auth.current_owner_uid());

CREATE POLICY allocation_owner_read
ON sbi.allocations FOR SELECT
TO sbi_stage16_tenant_reader
USING (
  EXISTS (
    SELECT 1 FROM sbi.invoices i
    JOIN sbi.payments p
      ON p.owner_uid = i.owner_uid
    JOIN sbi.reconciliation_runs r
      ON r.owner_uid = i.owner_uid
    WHERE i.id = invoice_id
      AND p.id = payment_id
      AND r.id = run_id
      AND i.owner_uid = sbi_auth.current_owner_uid()
  )
);

ALTER VIEW sbi.invoice_financial_summary
  SET (security_invoker = true);
ALTER VIEW sbi.payment_financial_summary
  SET (security_invoker = true);

GRANT USAGE ON SCHEMA sbi TO sbi_stage16_tenant_reader;
GRANT SELECT ON
  sbi.invoices,
  sbi.payments,
  sbi.allocations,
  sbi.reconciliation_runs,
  sbi.invoice_financial_summary,
  sbi.payment_financial_summary
TO sbi_stage16_tenant_reader;

-- NO financial write policies; no existing report role grants.
COMMIT;
