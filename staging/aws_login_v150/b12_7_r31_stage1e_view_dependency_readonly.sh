#!/usr/bin/env bash
# R31 Stage 1E — financial summary view dependency metadata, read-only only.
# No financial rows, view source SQL, owner names, function names, secrets,
# DDL, DML, IAM, Caddy, Docker or application runtime changes.
set -euo pipefail
echo "=== R31 STAGE 1E FINANCIAL VIEW DEPENDENCY METADATA ==="

if ! command -v psql >/dev/null 2>&1 ||
   ! command -v sudo >/dev/null 2>&1 ||
   ! sudo -n -u postgres true >/dev/null 2>&1; then
  echo "STOP=AUTHORIZED_POSTGRES_PEER_ACCESS_UNAVAILABLE"
  exit 2
fi
sudo -n -u postgres psql -X -w -qAt -v ON_ERROR_STOP=1 \
    -d sbi_reconciliation_main <<'SQL'
BEGIN TRANSACTION READ ONLY;
SELECT 'CURRENT_DATABASE=' || current_database();
SELECT 'PG_MAJOR=' || (current_setting('server_version_num')::int / 10000);

-- View owners are NOT printed. An owner with bypassrls or superuser rights
-- requires independent review of the view security and effective privileges.
SELECT 'VIEW_OWNER_FLAGS=' || v.relname ||
       ':SUPERUSER=' || COALESCE(r.rolsuper::text,'UNKNOWN') ||
       ':BYPASSRLS=' || COALESCE(r.rolbypassrls::text,'UNKNOWN') ||
       ':READER_IS_OWNER=' ||
       (v.relowner = (SELECT oid FROM pg_catalog.pg_roles
                       WHERE rolname='sbi_pr129_report_login'))::text
FROM pg_catalog.pg_class v
JOIN pg_catalog.pg_namespace ns ON ns.oid=v.relnamespace
LEFT JOIN pg_catalog.pg_roles r ON r.oid=v.relowner
WHERE ns.nspname='sbi' AND v.relkind='v'
  AND v.relname IN ('invoice_financial_summary','payment_financial_summary')
ORDER BY v.relname;

-- The dependency graph is not the view SQL or proof of tenant filtering.
-- Only counts of known 3 source tables versus other source relations.
WITH views AS (
 SELECT v.oid, v.relname
 FROM pg_catalog.pg_class v
 JOIN pg_catalog.pg_namespace ns ON ns.oid=v.relnamespace
 WHERE ns.nspname='sbi' AND v.relkind='v'
  AND v.relname IN ('invoice_financial_summary','payment_financial_summary')
), relation_deps AS (
 SELECT DISTINCT v.relname AS view_name, target.oid,
        target_ns.nspname AS target_schema, target.relname AS target_name
 FROM views v
 JOIN pg_catalog.pg_rewrite rw ON rw.ev_class=v.oid
 JOIN pg_catalog.pg_depend dep ON dep.classid='pg_catalog.pg_rewrite'::regclass
                           AND dep.objid=rw.oid
                           AND dep.refclassid='pg_catalog.pg_class'::regclass
                           AND dep.deptype='n'
 JOIN pg_catalog.pg_class target ON target.oid=dep.refobjid AND target.oid<>v.oid
 JOIN pg_catalog.pg_namespace target_ns ON target_ns.oid=target.relnamespace
)
SELECT 'VIEW_RELATION_COUNTS=' || v.relname ||
  ':KNOWN=' || (COUNT(d.oid) FILTER (
      WHERE d.target_schema='sbi'
        AND d.target_name IN ('import_batches','payment_source_rows','payments')
  ))::text ||
  ':OTHER=' || (COUNT(d.oid) FILTER (
      WHERE d.target_schema<>'sbi'
         OR d.target_name NOT IN ('import_batches','payment_source_rows','payments')
  ))::text
FROM views v LEFT JOIN relation_deps d ON d.view_name=v.relname
GROUP BY v.relname ORDER BY v.relname;

-- Count view-level dependencies on functions without exposing function names.
WITH views AS (
 SELECT v.oid, v.relname
 FROM pg_catalog.pg_class v
 JOIN pg_catalog.pg_namespace ns ON ns.oid=v.relnamespace
 WHERE ns.nspname='sbi' AND v.relkind='v'
  AND v.relname IN ('invoice_financial_summary','payment_financial_summary')
), function_deps AS (
 SELECT DISTINCT v.relname AS view_name, dep.refobjid
 FROM views v
 JOIN pg_catalog.pg_rewrite rw ON rw.ev_class=v.oid
 JOIN pg_catalog.pg_depend dep ON dep.classid='pg_catalog.pg_rewrite'::regclass
                           AND dep.objid=rw.oid
                           AND dep.refclassid='pg_catalog.pg_proc'::regclass
                           AND dep.deptype='n'
)
SELECT 'VIEW_FUNCTION_DEP_COUNT=' || v.relname || ':' || COUNT(d.refobjid)::text
FROM views v LEFT JOIN function_deps d ON d.view_name=v.relname
GROUP BY v.relname ORDER BY v.relname;

SELECT 'READER_SCHEMA_USAGE=' ||
  pg_catalog.has_schema_privilege('sbi_pr129_report_login', 'sbi', 'USAGE')::text;
COMMIT;
SQL
echo "R31_STAGE1E_DEPENDENCY_METADATA=COLLECTED"
echo "R31_STAGE1E_SECURITY_CONTRACT=REVIEW_REQUIRED"
echo "R31_STAGE1E_AUTHENTICATED_READER_LOGIN=NOT_TESTED"
echo "R31_STAGE1E_FINANCIAL_APPLY=LOCKED"
echo "R31_STAGE1E_PRODUCTION_RELEASE=BLOCKED"
