#!/usr/bin/env bash
# B12.6 / R31 Combined Stage 1 — central AWS PostgreSQL schema metadata only.
# Does not query invoice/payment values, read DB passwords, migrate schemas,
# modify roles/policies, change AWS/Docker configuration or authorize release.
set -u

echo "=== B12.6 R31 STAGE1 AWS SCHEMA VERIFICATION (READONLY) ==="
echo "EXPECTED_DATABASE=sbi_reconciliation_main"

if ! command -v psql >/dev/null 2>&1; then
  echo "R31_STAGE1=BLOCKED_PSQL_NOT_AVAILABLE"
  exit 2
fi
if ! command -v sudo >/dev/null 2>&1 ||
   ! sudo -n -u postgres true >/dev/null 2>&1; then
  echo "R31_STAGE1=BLOCKED_APPROVED_PEER_ACCESS_UNAVAILABLE"
  exit 2
fi

# No environment credential fallback, and no user-supplied DB URL. Connects
# via local peer-auth under the host postgres account. Verify host identity
# separately using B12.6.1A/2 before treating this as relevant evidence.
result=$(sudo -n -u postgres psql -X -w -A -t -q -v ON_ERROR_STOP=1 \
  -d sbi_reconciliation_main 2>/dev/null <<'SQL'
BEGIN TRANSACTION READ ONLY;
SELECT 'DB_CURRENT=' || current_database();
SELECT 'PG_VERSION_MAJOR=' || current_setting('server_version_num')::int / 10000;
SELECT 'REPORT_ROLE_PRESENT=' || CASE WHEN EXISTS (
  SELECT 1 FROM pg_catalog.pg_roles WHERE rolname='sbi_pr129_report_login'
) THEN 'YES' ELSE 'NO' END;
SELECT 'REPORT_ROLE_LOGIN=' || COALESCE((
  SELECT rolcanlogin::text FROM pg_catalog.pg_roles
  WHERE rolname='sbi_pr129_report_login'
),'UNKNOWN');
SELECT 'REPORT_ROLE_SUPERUSER=' || COALESCE((
  SELECT CASE WHEN rolsuper THEN 'YES' ELSE 'NO' END FROM pg_catalog.pg_roles
  WHERE rolname='sbi_pr129_report_login'
),'UNKNOWN');
SELECT 'REPORT_ROLE_BYPASSRLS=' || COALESCE((
  SELECT CASE WHEN rolbypassrls THEN 'YES' ELSE 'NO' END FROM pg_catalog.pg_roles
  WHERE rolname='sbi_pr129_report_login'
),'UNKNOWN');
SELECT 'INVOICE_SUMMARY_PRESENT=' || EXISTS (
  SELECT 1 FROM pg_catalog.pg_class
  WHERE relname='invoice_financial_summary' AND relkind IN ('r','p','v','m')
);
SELECT 'PAYMENT_SUMMARY_PRESENT=' || EXISTS (
  SELECT 1 FROM pg_catalog.pg_class
  WHERE relname='payment_financial_summary' AND relkind IN ('r','p','v','m')
);
SELECT 'IMPORT_BATCHES_PRESENT=' || EXISTS (
  SELECT 1 FROM pg_catalog.pg_class
  WHERE relname='import_batches' AND relkind IN ('r','p')
);
SELECT 'PAYMENT_SOURCE_ROWS_PRESENT=' || EXISTS (
  SELECT 1 FROM pg_catalog.pg_class
  WHERE relname='payment_source_rows' AND relkind IN ('r','p')
);
SELECT 'PAYMENTS_TABLE_PRESENT=' || EXISTS (
  SELECT 1 FROM pg_catalog.pg_class
  WHERE relname='payments' AND relkind IN ('r','p')
);
SELECT 'OWNER_SCOPE_COLUMN_MATCHES=' || count(*)
FROM pg_catalog.pg_attribute a
JOIN pg_catalog.pg_class c ON c.oid=a.attrelid
JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
WHERE c.relname IN ('import_batches','payment_source_rows','payments')
  AND a.attname IN ('owner_uid','tenant_id','owner_id')
  AND a.attnum > 0 AND NOT a.attisdropped
  AND n.nspname NOT IN ('pg_catalog','information_schema');
SELECT 'SOURCE_HASH_UNIQUE_INDEX_CANDIDATES=' || count(*)
FROM pg_catalog.pg_index i
JOIN pg_catalog.pg_class t ON t.oid=i.indrelid
JOIN pg_catalog.pg_class x ON x.oid=i.indexrelid
JOIN pg_catalog.pg_namespace n ON n.oid=t.relnamespace
WHERE i.indisunique
  AND t.relname IN ('import_batches','payment_source_rows','payments')
  AND n.nspname NOT IN ('pg_catalog','information_schema')
  AND x.relname ~* '(sha|checksum|hash)';
COMMIT;
SQL
)
rc=$?
if [ "$rc" -ne 0 ]; then
  echo "R31_STAGE1=BLOCKED_READONLY_SCHEMA_QUERY_FAILED"
  exit 2
fi
# Only fixed metadata labels are emitted, not any invoices, payments or secrets.
printf '%s\n' "$result" |
  grep -E '^(DB_CURRENT|PG_VERSION_MAJOR|REPORT_ROLE_PRESENT|REPORT_ROLE_LOGIN|REPORT_ROLE_SUPERUSER|REPORT_ROLE_BYPASSRLS|INVOICE_SUMMARY_PRESENT|PAYMENT_SUMMARY_PRESENT|IMPORT_BATCHES_PRESENT|PAYMENT_SOURCE_ROWS_PRESENT|PAYMENTS_TABLE_PRESENT|OWNER_SCOPE_COLUMN_MATCHES|SOURCE_HASH_UNIQUE_INDEX_CANDIDATES)=' || true

db=$(printf '%s\n' "$result" | grep '^DB_CURRENT=' | head -1 | cut -d= -f2-)
major=$(printf '%s\n' "$result" | grep '^PG_VERSION_MAJOR=' | head -1 | cut -d= -f2-)
role=$(printf '%s\n' "$result" | grep '^REPORT_ROLE_PRESENT=' | head -1 | cut -d= -f2-)
super=$(printf '%s\n' "$result" | grep '^REPORT_ROLE_SUPERUSER=' | head -1 | cut -d= -f2-)
bypass=$(printf '%s\n' "$result" | grep '^REPORT_ROLE_BYPASSRLS=' | head -1 | cut -d= -f2-)

if [ "$db" != "sbi_reconciliation_main" ] ||
   [ "$major" != "16" ] ||
   [ "$role" != "YES" ] ||
   [ "$super" != "NO" ] ||
   [ "$bypass" != "NO" ]; then
  echo "R31_STAGE1=BLOCKED_DATABASE_OR_ROLE_IDENTITY_MISMATCH"
  exit 2
fi

echo "R31_STAGE1_CATALOG_METADATA=COLLECTED"
echo "R31_STAGE1_SCHEMA_CONTRACT=REVIEW_REQUIRED"
echo "R31_STAGE1_READER_AUTHENTICATION=NOT_TESTED"
echo "R31_STAGE2_SOURCE_EMPLOYEE_APPROVAL=BLOCKED"
echo "R31_STAGE3_PERMANENT_ADAPTER=NOT_IMPLEMENTED"
echo "R31_STAGE4_SECURITY_ROLLBACK=NOT_APPROVED"
echo "DATABASE_WRITES_BY_SCRIPT=NONE"
echo "FINANCIAL_APPLY_ACTION=NONE"
echo "PRODUCTION_RELEASE_ACTION=NONE"
