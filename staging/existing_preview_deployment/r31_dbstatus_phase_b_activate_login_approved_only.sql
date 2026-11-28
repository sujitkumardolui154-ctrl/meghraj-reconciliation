\set ON_ERROR_STOP on
-- PHASE B: DBA APPROVED LOGIN ACTIVATION ONLY.
-- WARNING: THIS SQL MODIFIES THE EXISTING PG ROLE, not for exploration.
-- Precondition: dedicated HBA SCRAM rule has been independently approved,
-- backed up, installed, parsed, and reloaded; dedicated role has a SCRAM
-- password set privately via psql \password while it remained NOLOGIN.
-- No password, HBA content, customer row or secret printed by this script.
BEGIN;
SET LOCAL statement_timeout = '8s';
SET LOCAL lock_timeout = '2s';
DO $activate$
DECLARE
  rid oid;
  first_method text;
BEGIN
  IF current_database()<>'sbi_reconciliation_main'
    OR session_user<>'postgres'
    OR current_user<>'postgres'
    OR current_setting('transaction_read_only')<>'off'
    OR current_setting('server_version_num')::int NOT BETWEEN 160000 AND 169999
  THEN
    RAISE EXCEPTION 'STOP_R31_PHASE_B_WRONG_HOST_IDENTITY_OR_DB';
  END IF;
  SELECT oid INTO rid FROM pg_catalog.pg_roles
    WHERE rolname='sbi_r31_dbstatus_login';
  IF rid IS NULL
    OR NOT EXISTS (
      SELECT 1 FROM pg_catalog.pg_roles WHERE oid=rid
      AND NOT rolcanlogin AND NOT rolsuper AND NOT rolcreatedb
      AND NOT rolcreaterole AND NOT rolreplication
      AND NOT rolbypassrls AND NOT rolinherit
    )
  THEN
    RAISE EXCEPTION 'STOP_R31_PHASE_B_DISABLED_RESTRICTED_ROLE_REQUIRED';
  END IF;
  IF NOT EXISTS (
    SELECT 1 FROM pg_catalog.pg_authid WHERE oid=rid
      AND rolpassword LIKE 'SCRAM-SHA-256$%'
  ) THEN
    RAISE EXCEPTION 'STOP_R31_PHASE_B_PRIVATELY_SET_SCRAM_PASSWORD_REQUIRED';
  END IF;
  IF EXISTS(SELECT 1 FROM pg_catalog.pg_hba_file_rules WHERE error IS NOT NULL)
    OR EXISTS (
      SELECT 1 FROM pg_catalog.pg_hba_file_rules h
      WHERE h.type='local' AND h.error IS NULL
      AND (EXISTS(SELECT 1 FROM unnest(h.database) v
          WHERE v IN ('sameuser','samerole') OR left(v,1) IN ('@','/'))
        OR EXISTS(SELECT 1 FROM unnest(h.user_name) v
          WHERE left(v,1) IN ('+','@','/')))
    ) THEN
    RAISE EXCEPTION 'STOP_R31_PHASE_B_HBA_COMPLEX_OR_PARSE_ERROR';
  END IF;
  SELECT h.auth_method INTO first_method
    FROM pg_catalog.pg_hba_file_rules h
    WHERE h.type='local' AND h.error IS NULL
      AND (h.database && ARRAY['sbi_reconciliation_main','all'])
      AND (h.user_name && ARRAY['sbi_r31_dbstatus_login','all'])
    ORDER BY h.rule_number LIMIT 1;
  IF first_method IS DISTINCT FROM 'scram-sha-256' THEN
    RAISE EXCEPTION 'STOP_R31_PHASE_B_EXACT_LOCAL_SCRAM_FIRST_MATCH_REQUIRED';
  END IF;
  IF EXISTS (SELECT 1 FROM pg_catalog.pg_auth_members
       WHERE member=rid OR roleid=rid)
    OR pg_catalog.has_database_privilege(rid,current_database(),'CREATE')
    OR EXISTS (
      SELECT 1 FROM pg_catalog.pg_namespace n
      WHERE n.nspname NOT IN ('pg_catalog','information_schema')
        AND n.nspname NOT LIKE 'pg_temp_%'
        AND n.nspname NOT LIKE 'pg_toast%'
        AND pg_catalog.has_schema_privilege(rid,n.oid,'CREATE')
    )
    OR EXISTS (
      SELECT 1 FROM pg_catalog.pg_class c
      JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
      WHERE c.relkind IN ('r','p','v','m','f')
        AND n.nspname NOT IN ('pg_catalog','information_schema')
        AND n.nspname NOT LIKE 'pg_temp_%'
        AND n.nspname NOT LIKE 'pg_toast%'
        AND (pg_catalog.has_any_column_privilege(rid,c.oid,'SELECT')
          OR pg_catalog.has_table_privilege(rid,c.oid,'INSERT')
          OR pg_catalog.has_any_column_privilege(rid,c.oid,'UPDATE')
          OR pg_catalog.has_table_privilege(rid,c.oid,'DELETE')
          OR pg_catalog.has_table_privilege(rid,c.oid,'TRUNCATE'))
    )
    OR EXISTS (
      SELECT 1 FROM pg_catalog.pg_class c
      JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
      WHERE c.relkind='S'
        AND n.nspname NOT IN ('pg_catalog','information_schema')
        AND n.nspname NOT LIKE 'pg_temp_%'
        AND n.nspname NOT LIKE 'pg_toast%'
        AND (pg_catalog.has_sequence_privilege(rid,c.oid,'USAGE')
          OR pg_catalog.has_sequence_privilege(rid,c.oid,'SELECT'))
    )
    OR EXISTS (
      SELECT 1 FROM pg_catalog.pg_proc p
      JOIN pg_catalog.pg_namespace n ON n.oid=p.pronamespace
      WHERE p.prosecdef
        AND n.nspname NOT IN ('pg_catalog','information_schema')
        AND n.nspname NOT LIKE 'pg_temp_%'
        AND n.nspname NOT LIKE 'pg_toast%'
        AND pg_catalog.has_schema_privilege(rid,n.oid,'USAGE')
        AND pg_catalog.has_function_privilege(rid,p.oid,'EXECUTE')
    ) THEN
    RAISE EXCEPTION 'STOP_R31_PHASE_B_UNAPPROVED_BUSINESS_PRIVILEGE';
  END IF;
END $activate$;

-- Activate ONLY this dedicated status metadata role.
ALTER ROLE sbi_r31_dbstatus_login LOGIN;
COMMIT;
SELECT 'R31_DBSTATUS_PHASE_B_LOGIN=ACTIVATED_AFTER_APPROVED_SCRAM_PREREQUISITES';
SELECT 'R31_DBSTATUS_APP_SOCKET_SECRET=NOT_CONFIGURED_BY_THIS_SQL';
SELECT 'R31_DBSTATUS_FINANCIAL_APPLY=LOCKED';
SELECT 'R31_DBSTATUS_PRODUCTION_RELEASE=BLOCKED';
