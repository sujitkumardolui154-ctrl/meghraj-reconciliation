#!/usr/bin/env bash
# B12.6.2 - identify replacement target and DB dependencies.
# OBSERVE ONLY: no deployment, image build, DB migration, DB writes,
# backup execution, credentials, network change, or restart.
set -u

REPORTS="sbi-reports-main-6d320a1d0368"
CADDY="aws_lightsail-caddy-1"
QA_IMAGE="sbi-private-qa:u5j28c-b11-5-candidate"

echo "=== B12.6.2 TARGET AND DATABASE INVENTORY (READONLY) ==="
echo "HOST=$(hostname)"
echo "REFERENCE_TARGET=$REPORTS"
echo "REFERENCE_PROXY=$CADDY"
echo "QA_BASE=$QA_IMAGE"

DOCKER_MODE=""
if command -v docker >/dev/null 2>&1; then
  if docker info >/dev/null 2>&1; then
    DOCKER_MODE="user"
  elif command -v sudo >/dev/null 2>&1 &&
       sudo -n docker info >/dev/null 2>&1; then
    DOCKER_MODE="sudo"
  fi
fi
dock() {
  if [ "$DOCKER_MODE" = "user" ]; then docker "$@"
  else sudo -n docker "$@"; fi
}

echo "=== DOCKER APPLICATION / PROXY / DB CANDIDATES ==="
app_found=0
proxy_found=0
qa_found=0
if [ -n "$DOCKER_MODE" ]; then
  echo "DOCKER_ACCESS=$DOCKER_MODE"
  dock ps -a --format '{{.Names}} | {{.Image}} | {{.Status}}' \
    | grep -Ei 'sbi|caddy|postgres' || echo "RELEVANT_CONTAINERS=NOT_FOUND"
  if dock inspect "$REPORTS" \
     --format 'TARGET_RUNNING={{.State.Running}} TARGET_IMAGE={{.Config.Image}} TARGET_IMAGE_ID={{.Image}} TARGET_MOUNTS={{len .Mounts}} TARGET_NETWORK_MODE={{.HostConfig.NetworkMode}} TARGET_RESTART={{.HostConfig.RestartPolicy.Name}}' \
     2>/dev/null; then
    app_found=1
  else
    echo "REFERENCE_TARGET=NOT_FOUND_IN_CURRENT_DOCKER_DAEMON"
  fi
  if dock inspect "$CADDY" --format 'PROXY_RUNNING={{.State.Running}} PROXY_IMAGE={{.Config.Image}}' 2>/dev/null; then
    proxy_found=1
  else
    echo "REFERENCE_PROXY=NOT_FOUND_IN_CURRENT_DOCKER_DAEMON"
  fi
  if dock image inspect "$QA_IMAGE" --format 'QA_IMAGE_ID={{.Id}}' 2>/dev/null; then
    qa_found=1
  else
    echo "QA_BASE_IMAGE=NOT_FOUND_IN_CURRENT_DOCKER_DAEMON"
  fi

  # Print ONLY database-related environment variable names, never values.
  if [ "$app_found" -eq 1 ] && command -v python3 >/dev/null 2>&1; then
    dock inspect "$REPORTS" --format '{{json .Config.Env}}' 2>/dev/null \
      | python3 -c 'import sys,json,re
try:
    entries=json.load(sys.stdin) or []
    names=sorted(set(x.split("=",1)[0] for x in entries
                     if isinstance(x,str) and "=" in x))
    selected=[x for x in names if re.search(r"PGHOST|PGPORT|PGDATABASE|DATABASE|POSTGRES|DB_|SQLALCHEMY",x,re.I)]
    print("APP_DB_ENV_KEYS="+(",".join(selected) if selected else "NONE_FOUND"))
except Exception:
    print("APP_DB_ENV_KEYS=UNVERIFIED")' || echo "APP_DB_ENV_KEYS=UNVERIFIED"
  fi
else
  echo "DOCKER_ACCESS=NOT_AVAILABLE"
fi

echo "=== HOST POSTGRESQL DISCOVERY ==="
if command -v pg_lsclusters >/dev/null 2>&1; then
  pg_lsclusters --no-header 2>/dev/null | awk '{print "PG_CLUSTER_VERSION="$1" NAME="$2" PORT="$3" STATUS="$4}' \
    || echo "HOST_PG_CLUSTER=UNVERIFIED"
else
  echo "HOST_PG_CLUSTER_TOOL=NOT_FOUND"
fi

echo "=== CENTRAL DATABASE / REPORT READER IDENTITY ==="
db_status="NOT_VERIFIED"
if command -v sudo >/dev/null 2>&1 &&
   command -v psql >/dev/null 2>&1 &&
   sudo -n -u postgres true >/dev/null 2>&1; then
  # No passwords or row data. Both queries are inside explicit read-only TX.
  db_out=$(sudo -n -u postgres psql -X -w -Atq \
    -v ON_ERROR_STOP=1 -d postgres -c \
    "BEGIN TRANSACTION READ ONLY;
SELECT 'MAIN_DB_PRESENT=' || EXISTS (SELECT 1 FROM pg_database WHERE datname='sbi_reconciliation_main');
SELECT 'STAGING_DB_PRESENT=' || EXISTS (SELECT 1 FROM pg_database WHERE datname='sbi_reconciliation_staging');
SELECT 'REPORT_ROLE_PRESENT=' || EXISTS (SELECT 1 FROM pg_roles WHERE rolname='sbi_pr129_report_login');
SELECT 'REPORT_ROLE_LOGIN=' || COALESCE((SELECT rolcanlogin::text FROM pg_roles WHERE rolname='sbi_pr129_report_login'),'unknown');
SELECT 'REPORT_ROLE_SUPERUSER=' || COALESCE((SELECT rolsuper::text FROM pg_roles WHERE rolname='sbi_pr129_report_login'),'unknown');
COMMIT;" 2>/dev/null)
  if [ "$?" -eq 0 ]; then
    db_status="READONLY_METADATA_SUCCESS"
    printf '%s\n' "$db_out" | grep -E '^(MAIN_DB_PRESENT|STAGING_DB_PRESENT|REPORT_ROLE_PRESENT|REPORT_ROLE_LOGIN|REPORT_ROLE_SUPERUSER)=' || true
  else
    db_status="SQL_ACCESS_NOT_AVAILABLE"
  fi
else
  db_status="POSTGRES_PEER_ACCESS_UNAVAILABLE"
fi
echo "DB_METADATA_CHECK=$db_status"

echo "=== BACKUP SCHEDULER DISCOVERY (NO BACKUPS EXECUTED) ==="
if command -v systemctl >/dev/null 2>&1; then
  backups=$(systemctl list-timers --all --no-pager --no-legend 2>/dev/null \
      | grep -Ei '(sbi|postgres|pg_backup|pg-backup|backup)' \
      | awk '{print $(NF-1)}' | sort -u)
  if [ -n "$backups" ]; then
    printf '%s\n' "$backups" | sed 's/^/BACKUP_TIMER_CANDIDATE=/'
  else
    echo "BACKUP_TIMER_PROOF=NOT_AVAILABLE_FROM_THIS_CHECK"
  fi
else
  echo "BACKUP_TIMER_PROOF=NOT_AVAILABLE_FROM_THIS_CHECK"
fi

echo "=== RELEASE DECISION ==="
if [ "$app_found" -ne 1 ] || [ "$proxy_found" -ne 1 ]; then
  echo "REPLACEMENT_TARGET=UNCONFIRMED"
  echo "STOP=RECOVER_OR_IDENTIFY_CORRECT_DOCKER_RUNTIME"
elif [ "$qa_found" -ne 1 ]; then
  echo "REPLACEMENT_TARGET=INVENTORIED_ONLY"
  echo "STOP=VERIFY_HISTORICAL_QA_IMAGE_PROVENANCE"
else
  echo "REPLACEMENT_TARGET=IDENTIFIED_FOR_FURTHER_REVIEW"
  echo "NEXT=RECONCILE_DB_MAPPING_RBAC_BACKUP_AND_ROLLBACK_EVIDENCE"
fi
echo "DATABASE_MIGRATION_PERFORMED=NO"
echo "DATABASE_WRITE_ACTION=NONE"
echo "CONTAINER_REPLACEMENT_PERFORMED=NO"
echo "FINANCIAL_APPLY_ACTION=NONE"
echo "PRODUCTION_RELEASE_ACTION=NONE"
# Inventory success is not a production release approval.
