#!/usr/bin/env bash
# B12.6 R31 Stage 1C: inspect owner-scope columns, RLS flags and SHA key.
# Catalog metadata only. No financial row values, schema changes, grants,
# database connection credentials, container changes or financial Apply.
set -euo pipefail

echo "=== R31 STAGE 1C — OWNER SCOPE / UNIQUE KEY / RLS METADATA ==="
echo "HOST=$(hostname)"
echo "EXPECTED_DB=sbi_reconciliation_main"

if ! command -v psql >/dev/null 2>&1 ||
   ! command -v sudo >/dev/null 2>&1 ||
   ! sudo -n -u postgres true >/dev/null 2>&1; then
  echo "STOP=AUTHORIZED_POSTGRES_CATALOG_ACCESS_UNAVAILABLE"
  exit 2
fi

sudo -n -u postgres psql -X -w -qAt -v ON_ERROR_STOP=1 \
  -d sbi_reconciliation_main <<'SQL'
BEGIN TRANSACTION READ ONLY;
SELECT 'CURRENT_DATABASE=' || current_database();
SELECT 'PG_MAJOR=' || current_setting('server_version_num')::int / 10000;

-- Explicit YES/NO for all three candidate owner-scoping columns,
-- even when a table/column is missing.
WITH wanted(relname, colname) AS (
  VALUES
    ('import_batches','owner_uid'),('import_batches','owner_id'),
    ('import_batches','tenant_id'),
    ('payment_source_rows','owner_uid'),('payment_source_rows','owner_id'),
    ('payment_source_rows','tenant_id'),
    ('payments','owner_uid'),('payments','owner_id'),('payments','tenant_id')
)
SELECT 'OWNER_SCOPE_COLUMN=' || w.relname || '.' || w.colname || '=' ||
  CASE WHEN EXISTS (
    SELECT 1
    FROM pg_catalog.pg_class c
    JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
    JOIN pg_catalog.pg_attribute a ON a.attrelid=c.oid
    WHERE n.nspname='sbi' AND c.relname=w.relname
      AND c.relkind IN ('r','p')
      AND a.attname=w.colname AND a.attnum>0 AND NOT a.attisdropped
  ) THEN 'YES' ELSE 'NO' END
FROM wanted w ORDER BY w.relname,w.colname;

SELECT 'RLS_METADATA=' || c.relname ||
  ':ENABLED=' || c.relrowsecurity::text ||
  ':FORCED=' || c.relforcerowsecurity::text
FROM pg_catalog.pg_class c
JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
WHERE n.nspname='sbi'
  AND c.relname IN ('import_batches','payment_source_rows','payments')
  AND c.relkind IN ('r','p')
ORDER BY c.relname;

-- Index metadata only. The name alone is not evidence of the exact index
-- key, predicate, or whether the unique rule is scoped per owner.
SELECT 'SOURCE_SHA_INDEX=' || x.relname ||
  ':UNIQUE=' || i.indisunique::text ||
  ':PREDICATE_PRESENT=' || (i.indpred IS NOT NULL)::text
FROM pg_catalog.pg_index i
JOIN pg_catalog.pg_class t ON t.oid=i.indrelid
JOIN pg_catalog.pg_class x ON x.oid=i.indexrelid
JOIN pg_catalog.pg_namespace n ON n.oid=t.relnamespace
WHERE n.nspname='sbi' AND t.relname='import_batches'
  AND x.relname='import_batches_source_system_source_kind_source_sha256_key';

SELECT 'SOURCE_SHA_INDEX_KEY=' || k.pos::text || ':' ||
  pg_catalog.pg_get_indexdef(i.indexrelid,k.pos,true)
FROM pg_catalog.pg_index i
JOIN pg_catalog.pg_class t ON t.oid=i.indrelid
JOIN pg_catalog.pg_class x ON x.oid=i.indexrelid
JOIN pg_catalog.pg_namespace n ON n.oid=t.relnamespace
CROSS JOIN LATERAL generate_series(1,i.indnkeyatts::int) AS k(pos)
WHERE n.nspname='sbi' AND t.relname='import_batches'
  AND x.relname='import_batches_source_system_source_kind_source_sha256_key'
ORDER BY k.pos;

COMMIT;
SQL

echo "R31_STAGE1C_CATALOG_CHECK=COLLECTED"
echo "R31_STAGE1C_SCHEMA_CONTRACT=REVIEW_REQUIRED"
echo "R31_STAGE1C_ADAPTER_BINDING=NOT_TESTED"
echo "R31_STAGE1C_FINANCIAL_WRITES=NONE_BY_SCRIPT"
echo "R31_STAGE1C_PRODUCTION_RELEASE=BLOCKED"
echo "NEXT=DBA_REVIEW_OWNER_ISOLATION_AND_SOURCE_HASH_CONTRACT"
