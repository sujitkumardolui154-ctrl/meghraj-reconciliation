#!/usr/bin/env bash
# B12.6 R31 Stage 1B — AWS schema contract evidence and app DB binding metadata.
# Strictly read-only. No financial rows, passwords, private environment values,
# authorization changes, schema migrations, exports, or Docker modifications.
set -euo pipefail
TARGET="sbi-reports-main-6d320a1d0368"
PROXY="aws_lightsail-caddy-1"
DB="sbi_reconciliation_main"

echo "=== B12.6 R31 STAGE 1B SCHEMA + DB BINDING ==="
if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
  DOCKER_MODE=user
elif command -v sudo >/dev/null 2>&1 && sudo -n docker info >/dev/null 2>&1; then
  DOCKER_MODE=sudo
else
  echo "STOP=DOCKER_ACCESS_UNAVAILABLE"; exit 2
fi
dock() {
  if [ "$DOCKER_MODE" = user ]; then docker "$@"; else sudo -n docker "$@"; fi
}

echo "=== SOURCE / IMAGE IDENTITY ==="
echo "HOST=$(hostname)"
if [ -d "$HOME/sbi-aws-app/.git" ]; then
  git -C "$HOME/sbi-aws-app" rev-parse HEAD | sed 's/^/SOURCE_HEAD=/'
  git -C "$HOME/sbi-aws-app" status --porcelain |
    awk 'END {print "SOURCE_CHANGED_PATHS=" NR}'
else
  echo "SOURCE_WORKTREE=NOT_FOUND"
fi

dock inspect "$TARGET" --format \
  'TARGET_RUNNING={{.State.Running}} TARGET_IMAGE_ID={{.Image}} TARGET_MOUNTS={{len .Mounts}} TARGET_NETWORK_MODE={{.HostConfig.NetworkMode}}' ||
  { echo "STOP=TARGET_NOT_FOUND"; exit 2; }
dock inspect "$PROXY" --format \
  'CADDY_RUNNING={{.State.Running}} CADDY_IMAGE={{.Config.Image}}' ||
  { echo "STOP=CADDY_NOT_FOUND"; exit 2; }

# Never print environment values or raw Docker inspect JSON.
dock inspect "$TARGET" --format '{{json .Config.Env}}' |
  python3 -c 'import json,sys,re
try:
  env=json.load(sys.stdin) or []
  keys=sorted(set(i.split("=",1)[0] for i in env if isinstance(i,str) and "=" in i))
  keys=[k for k in keys if re.search(r"(^PG|DATABASE|POSTGRES|SQLALCHEMY|^DB_)",k,re.I)]
  print("APP_DB_ENV_KEY_NAMES="+(",".join(keys) if keys else "NONE"))
except Exception:
  print("APP_DB_ENV_KEY_NAMES=UNVERIFIED")
  sys.exit(2)'
echo "APP_DB_HOST_VALUE=NOT_READ"
echo "APP_PG_AUTHENTICATED_AS_READER=NOT_TESTED"

if ! command -v psql >/dev/null 2>&1 ||
   ! sudo -n -u postgres true >/dev/null 2>&1; then
  echo "STOP=AUTHORIZED_POSTGRES_PEER_ACCESS_UNAVAILABLE"
  exit 2
fi
echo "=== CENTRAL PG CATALOG STRUCTURE (NO FINANCIAL ROWS) ==="
sudo -n -u postgres psql -X -w -qAt -v ON_ERROR_STOP=1 -d "$DB" <<'SQL'
BEGIN TRANSACTION READ ONLY;
SELECT 'CURRENT_DATABASE=' || current_database();
SELECT 'PG_VERSION_MAJOR=' || (current_setting('server_version_num')::int / 10000);
SELECT 'CATALOG_RELATION=' || n.nspname || '.' || c.relname || ':' || c.relkind::text
FROM pg_catalog.pg_class c
JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
WHERE c.relname IN (
  'invoice_financial_summary','payment_financial_summary','import_batches',
  'payment_source_rows','payments'
)
AND c.relkind IN ('r','p','v','m')
AND n.nspname NOT IN ('pg_catalog','information_schema')
ORDER BY n.nspname,c.relname;
SELECT 'CATALOG_COLUMN=' || n.nspname || '.' || c.relname ||
  '.' || a.attname || ':' || pg_catalog.format_type(a.atttypid,a.atttypmod)
FROM pg_catalog.pg_attribute a
JOIN pg_catalog.pg_class c ON c.oid=a.attrelid
JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
WHERE c.relname IN ('import_batches','payment_source_rows','payments')
AND a.attname IN ('owner_uid','tenant_id','owner_id',
 'sha256','file_sha256','source_hash','invoice_id','payment_id','sol_id')
AND a.attnum > 0 AND NOT a.attisdropped
AND n.nspname NOT IN ('pg_catalog','information_schema')
ORDER BY n.nspname,c.relname,a.attname;
SELECT 'INDEX_METADATA=' || n.nspname || '.' || t.relname ||
  ':INDEX=' || x.relname || ':UNIQUE=' || i.indisunique::text
FROM pg_catalog.pg_index i
JOIN pg_catalog.pg_class t ON t.oid=i.indrelid
JOIN pg_catalog.pg_class x ON x.oid=i.indexrelid
JOIN pg_catalog.pg_namespace n ON n.oid=t.relnamespace
WHERE t.relname IN ('import_batches','payment_source_rows','payments')
AND n.nspname NOT IN ('pg_catalog','information_schema')
AND (x.relname ~* '(sha|hash|owner|tenant)' OR i.indisprimary)
ORDER BY n.nspname,t.relname,x.relname;
SELECT 'READER_ROLE_EXISTS=' || EXISTS (
 SELECT 1 FROM pg_catalog.pg_roles WHERE rolname='sbi_pr129_report_login');
SELECT 'READER_ROLE_CAN_LOGIN=' || COALESCE((
 SELECT rolcanlogin::text FROM pg_catalog.pg_roles WHERE rolname='sbi_pr129_report_login'
),'UNKNOWN');
SELECT 'READER_ROLE_BYPASSRLS=' || COALESCE((
 SELECT rolbypassrls::text FROM pg_catalog.pg_roles WHERE rolname='sbi_pr129_report_login'
),'UNKNOWN');
SELECT 'READER_ROLE_CREATEDB=' || COALESCE((
 SELECT rolcreatedb::text FROM pg_catalog.pg_roles WHERE rolname='sbi_pr129_report_login'
),'UNKNOWN');
COMMIT;
SQL
echo "R31_STAGE1B_CATALOG_STRUCTURE=COLLECTED"
echo "APP_DB_BINDING=UNVERIFIED_UNTIL_APPROVED_ADAPTER_TEST"
echo "R31_STAGE1B_SCHEMA_CERTIFICATION=REQUIRES_APPROVED_CONTRACT_REVIEW"
echo "R31_STAGE1B_AUTHENTICATED_READER_TEST=NOT_EXECUTED"
echo "HISTORICAL_QA_REUSED=0"
echo "DATABASE_WRITES_BY_SCRIPT=NONE"
echo "FINANCIAL_APPLY_ACTION=NONE"
echo "DEPLOYMENT_ACTION=NONE"
echo "NEXT=REVIEW_SCHEMA_DIFF_AND_READONLY_ADAPTER_DESIGN"
