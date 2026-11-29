#!/usr/bin/env bash
# U5J.28B — operator-invoked QA DB initialization; default read-only check.
set -Eeuo pipefail
MODE="--check"
if [[ $# -gt 1 ]]; then echo "USAGE: $0 [--check|--create]" >&2; exit 2; fi
if [[ $# -eq 1 ]]; then MODE="$1"; fi
if [[ "$MODE" != "--check" && "$MODE" != "--create" ]]; then
  echo "STOP=INVALID_MODE"; exit 2
fi
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
BASE="$ROOT/staging/invoice-gst"
echo "=== U5J.28B ISOLATED INVOICE DATABASE SETUP ==="
echo "MODE=$MODE"
command -v git >/dev/null
command -v sudo >/dev/null
command -v psql >/dev/null

while read -r file expected; do
  test -f "$BASE/$file" || { echo "STOP=MIGRATION_MISSING"; exit 1; }
  actual="$(git -C "$ROOT" hash-object "$BASE/$file")"
  if [[ "$actual" != "$expected" ]]; then
    echo "STOP=MIGRATION_FINGERPRINT_MISMATCH:$file"; exit 1
  fi
done <<'PINS'
001_isolated_invoice_schema.sql e01d6e19f493df567a18572c12d2f49fa6b4988e
002_vendor_header_fields.sql f7de781418f8574c7abad843e4cc5be7f8e846b4
003_verified_sol_uniqueness.sql 099fc4c321b5e18cef19481cc898ae92ccdb8eb6
004_invoice_cancellation_ledger.sql 87abf0a8b1ad8727d059e482a17900aad37748a9
005_credit_note_registry.sql 1f3ece8d07a7477383667994edf2de8252c2d282
PINS
echo "PINNED_MIGRATIONS=5_OF_5_VERIFIED"
unset PGHOST PGPORT PGDATABASE PGUSER PGPASSWORD PGOPTIONS PGSERVICE PGSERVICEFILE
pg() { sudo -n -u postgres psql -X -w -v ON_ERROR_STOP=1 "$@"; }
db_exists() {
  pg -qAt -d postgres -c "SELECT CASE WHEN EXISTS(SELECT 1 FROM pg_database WHERE datname='$1') THEN 'YES' ELSE 'NO' END"
}
main="$(db_exists sbi_reconciliation_main)"
staging="$(db_exists sbi_reconciliation_staging)"
qa="$(db_exists invoice_qa)"
echo "CENTRAL_MAIN_PRESENT=$main"
echo "CENTRAL_STAGING_PRESENT=$staging"
echo "INVOICE_QA_PRESENT=$qa"
if [[ "$main" != "YES" || "$staging" != "YES" ]]; then
  echo "STOP=UNEXPECTED_POSTGRES_CLUSTER"; exit 1
fi
version="$(pg -qAt -d postgres -c 'SHOW server_version_num')"
if [[ "$version" != 16* ]]; then
  echo "STOP=UNAPPROVED_POSTGRES_VERSION"; exit 1
fi
if [[ "$MODE" == "--check" ]]; then
  echo "DATABASE_WRITES=NONE_BY_CHECK"
  echo "NEXT=$([[ "$qa" == "YES" ]] && echo REVIEW_EXISTING_QA_DB || echo READY_FOR_EXPLICIT_QA_CREATE)"
  echo "FINANCIAL_APPLY=LOCKED"
  echo "PRODUCTION_RELEASE=BLOCKED"
  exit 0
fi
if [[ "$qa" != "NO" ]]; then
  echo "STOP=QA_DATABASE_ALREADY_EXISTS_NO_CHANGES"; exit 1
fi

# A fresh DB starts with connections OFF; revoke PUBLIC before enabling.
pg -q -d postgres -c \
  "CREATE DATABASE invoice_qa WITH OWNER=postgres TEMPLATE=template0 ALLOW_CONNECTIONS=false"
echo "QA_DATABASE_CREATED_CONNECTIONS_DISABLED=PASS"
pg -q -d postgres -c \
  "REVOKE CONNECT, TEMPORARY ON DATABASE invoice_qa FROM PUBLIC"
pg -q -d postgres -c \
  "ALTER DATABASE invoice_qa ALLOW_CONNECTIONS=true"
pg -q -d invoice_qa -c "REVOKE ALL ON SCHEMA public FROM PUBLIC"
exposed="$(pg -qAt -d postgres -c "SELECT CASE WHEN EXISTS(
  SELECT 1 FROM pg_database d,
  LATERAL aclexplode(COALESCE(d.datacl,acldefault('d',d.datdba))) acl
  WHERE d.datname='invoice_qa' AND acl.grantee=0
  AND acl.privilege_type IN ('CONNECT','TEMPORARY')
) THEN 'YES' ELSE 'NO' END")"
if [[ "$exposed" != "NO" ]]; then
  echo "STOP=QA_PUBLIC_PRIVILEGES_NOT_REMOVED"; exit 1
fi
echo "QA_DATABASE_PUBLIC_ACCESS_REVOKED=PASS"

# Atomic schema changes to the exact new database, with no financial rows.
pg -q -d invoice_qa --single-transaction \
  -f "$BASE/001_isolated_invoice_schema.sql" \
  -f "$BASE/002_vendor_header_fields.sql" \
  -f "$BASE/003_verified_sol_uniqueness.sql" \
  -f "$BASE/004_invoice_cancellation_ledger.sql" \
  -f "$BASE/005_credit_note_registry.sql"
pg -qAt -d invoice_qa -c "
SELECT 'SCHEMA_PRESENT', (to_regnamespace('sbi_invoice_gst') IS NOT NULL)::text;
SELECT 'VERIFIED_BRANCH_ROWS',count(*) FROM sbi_invoice_gst.verified_branches;
SELECT 'VENDOR_PROFILE_ROWS',count(*) FROM sbi_invoice_gst.vendor_profiles;
SELECT 'INVOICE_ROWS',count(*) FROM sbi_invoice_gst.invoices;
SELECT 'CREDIT_NOTE_ROWS',count(*) FROM sbi_invoice_gst.credit_notes;
SELECT 'CANCELLATION_ROWS',count(*) FROM sbi_invoice_gst.invoice_number_cancellations;
SELECT 'VERIFIED_SOL_UNIQUE_INDEX',
  (to_regclass('sbi_invoice_gst.ux_sbi_invoice_verified_unique_sol') IS NOT NULL)::text;"
echo "=== U5J.28B RESULT ==="
echo "ISOLATED_INVOICE_QA_DATABASE=CREATED"
echo "SCHEMA_MIGRATIONS=5_OF_5_APPLIED"
echo "APPLICATION_CONNECTION=NOT_CONFIGURED"
echo "SBI_MASTER_AND_VENDOR=NOT_IMPORTED"
echo "FINANCIAL_RECORD_WRITES=NONE"
echo "CENTRAL_RECONCILIATION_DB=UNMODIFIED_BY_SCRIPT"
echo "FINANCIAL_APPLY=LOCKED"
echo "PRODUCTION_RELEASE=BLOCKED"
