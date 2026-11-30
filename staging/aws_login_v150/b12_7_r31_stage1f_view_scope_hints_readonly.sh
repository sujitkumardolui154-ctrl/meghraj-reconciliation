#!/usr/bin/env bash
# R31 Stage 1F — lexical-only view scope preflight, read-only.
# Examines pg_get_viewdef() internally inside PostgreSQL but NEVER prints,
# uploads, archives or locally writes view SQL / financial records.
# Boolean keyword presence is NOT evidence of effective security.
set -euo pipefail
echo "=== R31 STAGE 1F VIEW SCOPE LEXICAL PREFLIGHT ==="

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
SELECT 'PG_MAJOR=' || (current_setting('server_version_num')::integer / 10000);

-- pg_get_viewdef() is evaluated within PostgreSQL only.
-- Text below is reduced to static booleans BEFORE leaving the DB.
-- Keyword detection may match aliases/strings and miss indirect controls.
WITH scoped AS (
  SELECT c.relname AS view_name,
         lower(pg_catalog.pg_get_viewdef(c.oid,true)) AS source_sql
  FROM pg_catalog.pg_class c
  JOIN pg_catalog.pg_namespace ns ON ns.oid=c.relnamespace
  WHERE ns.nspname='sbi' AND c.relkind='v'
    AND c.relname IN ('invoice_financial_summary','payment_financial_summary')
)
SELECT 'VIEW_SCOPE_HINTS=' || view_name ||
       ':WHERE=' || (position('where' in source_sql) > 0)::text ||
       ':OWNER=' || (position('owner_uid' in source_sql) > 0 OR
                     position('owner_id' in source_sql) > 0)::text ||
       ':TENANT=' || (position('tenant_id' in source_sql) > 0 OR
                      position('tenant_uid' in source_sql) > 0)::text ||
       ':SOL_BRANCH=' || (position('sol_id' in source_sql) > 0 OR
                          position('branch_code' in source_sql) > 0)::text ||
       ':FIREBASE=' || (position('firebase' in source_sql) > 0)::text ||
       ':SESSION=' || (position('current_setting' in source_sql) > 0)::text
FROM scoped
ORDER BY view_name;
COMMIT;
SQL

echo "R31_STAGE1F_LEXICAL_HINTS=COLLECTED"
echo "R31_STAGE1F_SECURITY_CONTRACT=MANUAL_REVIEW_REQUIRED"
echo "R31_STAGE1F_TENANT_ISOLATION=NOT_CERTIFIED"
echo "R31_STAGE1F_AUTHENTICATED_READER_LOGIN=NOT_TESTED"
echo "R31_STAGE1F_VIEW_DEFINITIONS_DISCLOSED=NO"
echo "R31_STAGE1F_FINANCIAL_APPLY=LOCKED"
echo "R31_STAGE1F_PRODUCTION_RELEASE=BLOCKED"
