#!/usr/bin/env bash
# B12.7 / R31 Stage 1D — Read-only tenant-security dependency catalog.
# No financial rows, credentials, view SQL, policy expressions, DDL or DML.
# All outputs use a fixed limited schema/field vocabulary for private QA bridge.
set -euo pipefail
echo "=== R31 STAGE 1D SECURITY CATALOG READONLY ==="

if ! command -v psql >/dev/null 2>&1 ||
   ! command -v sudo >/dev/null 2>&1 ||
   ! sudo -n -u postgres true >/dev/null 2>&1; then
  echo "STOP=POSTGRES_PEER_ACCESS_UNAVAILABLE"
  exit 2
fi

sudo -n -u postgres psql -X -w -qAt -v ON_ERROR_STOP=1 \
  -d sbi_reconciliation_main <<'SQL'
BEGIN TRANSACTION READ ONLY;
SELECT 'CURRENT_DATABASE=' || current_database();
SELECT 'PG_MAJOR=' || (current_setting('server_version_num')::int / 10000);

SELECT 'RELATION_GRANTS=' || c.relname ||
       ':SELECT=' || pg_catalog.has_table_privilege('sbi_pr129_report_login',c.oid,'SELECT')::text ||
       ':INSERT=' || pg_catalog.has_table_privilege('sbi_pr129_report_login',c.oid,'INSERT')::text ||
       ':UPDATE=' || pg_catalog.has_table_privilege('sbi_pr129_report_login',c.oid,'UPDATE')::text ||
       ':DELETE=' || pg_catalog.has_table_privilege('sbi_pr129_report_login',c.oid,'DELETE')::text
FROM pg_catalog.pg_class c
JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
WHERE n.nspname='sbi'
  AND c.relname IN (
    'import_batches','payment_source_rows','payments',
    'invoice_financial_summary','payment_financial_summary'
  )
  AND EXISTS (
    SELECT 1 FROM pg_catalog.pg_roles
    WHERE rolname='sbi_pr129_report_login'
  )
ORDER BY c.relname;

SELECT 'VIEW_OPTIONS=' || c.relname ||
  ':INVOKER=' || COALESCE(('security_invoker=true' = ANY(c.reloptions))::text,'false') ||
  ':BARRIER=' || COALESCE(('security_barrier=true' = ANY(c.reloptions))::text,'false')
FROM pg_catalog.pg_class c
JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
WHERE n.nspname='sbi'
AND c.relkind='v'
AND c.relname IN ('invoice_financial_summary','payment_financial_summary')
ORDER BY c.relname;

SELECT 'POLICY_COUNT=' || c.relname || ':' || COUNT(p.oid)::text
FROM pg_catalog.pg_class c
JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
LEFT JOIN pg_catalog.pg_policy p ON p.polrelid=c.oid
WHERE n.nspname='sbi'
AND c.relkind IN ('r','p')
AND c.relname IN ('import_batches','payment_source_rows','payments')
GROUP BY c.relname
ORDER BY c.relname;

SELECT 'SOURCE_FK_COUNT=' || COUNT(*)::text
FROM pg_catalog.pg_constraint co
JOIN pg_catalog.pg_class t ON t.oid=co.conrelid
JOIN pg_catalog.pg_namespace n ON n.oid=t.relnamespace
WHERE co.contype='f'
AND n.nspname='sbi'
AND t.relname IN ('import_batches','payment_source_rows','payments');

SELECT 'TARGET_FK_COUNT=' || COUNT(*)::text
FROM pg_catalog.pg_constraint co
JOIN pg_catalog.pg_class t ON t.oid=co.confrelid
JOIN pg_catalog.pg_namespace n ON n.oid=t.relnamespace
WHERE co.contype='f'
AND n.nspname='sbi'
AND t.relname IN ('import_batches','payment_source_rows','payments');

-- Names are NOT emitted. This count is only a search heuristic, not proof
-- of authorized tenant membership or effective owner-scoped enforcement.
SELECT 'OWNER_MAPPING_NAME_CANDIDATES_COUNT=' || COUNT(*)::text
FROM pg_catalog.pg_class c
JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
WHERE n.nspname='sbi'
AND c.relkind IN ('r','p','v')
AND c.relname ~* '(owner|tenant|member|firebase|employee|user_branch)';
COMMIT;
SQL

echo "R31_STAGE1D_DEPENDENCY_METADATA=COLLECTED"
echo "R31_STAGE1D_SCHEMA_CONTRACT=REVIEW_REQUIRED"
echo "R31_STAGE1D_AUTHENTICATED_READER_LOGIN=NOT_TESTED"
echo "R31_STAGE1D_OWNER_ISOLATION=NOT_CERTIFIED"
echo "R31_STAGE1D_FINANCIAL_APPLY=LOCKED"
echo "R31_STAGE1D_PRODUCTION_RELEASE=BLOCKED"
