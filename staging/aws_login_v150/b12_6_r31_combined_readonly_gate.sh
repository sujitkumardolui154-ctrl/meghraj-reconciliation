#!/usr/bin/env bash
# B12.6 + R31 — combined READ-ONLY gate for AWS runtime, DB discovery, schema.
# Reuses already-written and reviewed source checks from ONE pinned Git commit.
# No deployment, Docker changes, DB data access, migration, credential reads,
# QA reset, financial writes or background execution.
set -uo pipefail

SOURCE_REV="cc07c8ad78e684458133aacc0a16a07cb3fcf57b"
BASE="https://raw.githubusercontent.com/sujitkumardolui154-ctrl/meghraj-reconciliation/${SOURCE_REV}/staging/aws_login_v150"
STAGE_DIR=""
cleanup() {
  if [ -n "$STAGE_DIR" ] && [ -d "$STAGE_DIR" ]; then
    rm -rf -- "$STAGE_DIR"
  fi
}
trap cleanup EXIT

echo "=== B12.6 + R31 COMBINED READONLY PREFLIGHT ==="
echo "RUN_TYPE=READONLY_NO_RELEASE"
echo "SOURCE_REV=$SOURCE_REV"
echo "TEST_HOST=$(hostname 2>/dev/null || echo UNVERIFIED)"
echo "FINANCIAL_APPLY_ACTION=NONE"
echo "DEPLOYMENT_ACTION=NONE"

if ! command -v curl >/dev/null 2>&1 ||
   ! command -v bash >/dev/null 2>&1 ||
   ! command -v mktemp >/dev/null 2>&1; then
  echo "STOP=REQUIRED_LOCAL_COMMAND_MISSING"
  exit 2
fi
STAGE_DIR=$(mktemp -d) || { echo "STOP=TEMP_DIRECTORY_UNAVAILABLE"; exit 2; }
chmod 700 "$STAGE_DIR"

download_checked() {
  local filename="$1"
  curl -fsSL --connect-timeout 5 --max-time 30 \
    "$BASE/$filename" -o "$STAGE_DIR/$filename" || {
    echo "STOP=PINNED_SOURCE_DOWNLOAD_FAILED:$filename"
    return 2
  }
  bash -n "$STAGE_DIR/$filename" || {
    echo "STOP=PINNED_SHELL_SYNTAX_INVALID:$filename"
    return 2
  }
  return 0
}

download_checked b12_6_inplace_readonly_preflight.sh || exit 2
download_checked b12_6_identify_replacement_and_db_readonly.sh || exit 2
download_checked b12_6_r31_stage1_aws_schema_readonly.sh || exit 2
echo "PINNED_SOURCE_SYNTAX=PASS"

run_logged() {
  local title="$1" file="$2" logfile="$3"
  echo "=== $title ==="
  bash "$STAGE_DIR/$file" 2>&1 | tee "$STAGE_DIR/$logfile"
  return "${PIPESTATUS[0]}"
}

# Stage A: current Docker daemon / target / proxy / QA image discovery.
if run_logged "GATE A: AWS RUNTIME AND QA IMAGE" \
  b12_6_inplace_readonly_preflight.sh gate_a.log; then
  echo "COMBINED_A_EXIT=0"
else
  echo "COMBINED_A_EXIT=NONZERO"
  echo "COMBINED_GATE=BLOCKED_RUNTIME"
  exit 2
fi

# Require actual running services and same previously recorded QA image.
# This checks a candidate's identity, NOT certified QA reuse.
if ! grep -Fxq 'RUNTIME_INVENTORY=FOUND' "$STAGE_DIR/gate_a.log" ||
   ! grep -Eq '^REPORTS_RUNNING=true( |$)' "$STAGE_DIR/gate_a.log" ||
   ! grep -Fxq 'CADDY_RUNNING=true CADDY_IMAGE=caddy:2' "$STAGE_DIR/gate_a.log" ||
   ! grep -Fxq 'LOGIN_HTTP=200' "$STAGE_DIR/gate_a.log" ||
   ! grep -Fxq \
     'QA_BASE_IMAGE_ID=sha256:7a30a6339ca10e785bbfe60fa8e8e4e476c7cfed2644610bb9aadd9aa55710a7' \
     "$STAGE_DIR/gate_a.log"; then
  echo "COMBINED_GATE=BLOCKED_RUNTIME_CHANGED_OR_INCOMPLETE"
  exit 2
fi
echo "COMBINED_A_RUNTIME_DISCOVERY=PASS"
echo "COMBINED_A_QA_SOURCE_PROVENANCE=NOT_VERIFIED"

# Stage B: identify current app image, basic DB metadata and backup timer names.
if run_logged "GATE B: REPLACEMENT TARGET AND CENTRAL DB" \
  b12_6_identify_replacement_and_db_readonly.sh gate_b.log; then
  echo "COMBINED_B_EXIT=0"
else
  echo "COMBINED_B_EXIT=NONZERO"
  echo "COMBINED_GATE=BLOCKED_DB_DISCOVERY"
  exit 2
fi
if ! grep -Fxq 'REPLACEMENT_TARGET=IDENTIFIED_FOR_FURTHER_REVIEW' \
      "$STAGE_DIR/gate_b.log" ||
   ! grep -Fxq 'DB_METADATA_CHECK=READONLY_METADATA_SUCCESS' \
      "$STAGE_DIR/gate_b.log" ||
   ! grep -Fxq 'MAIN_DB_PRESENT=true' "$STAGE_DIR/gate_b.log" ||
   ! grep -Fxq 'STAGING_DB_PRESENT=true' "$STAGE_DIR/gate_b.log" ||
   ! grep -Fxq 'REPORT_ROLE_PRESENT=true' "$STAGE_DIR/gate_b.log" ||
   ! grep -Fxq 'REPORT_ROLE_SUPERUSER=false' "$STAGE_DIR/gate_b.log"; then
  echo "COMBINED_GATE=BLOCKED_DB_DISCOVERY_INCOMPLETE"
  exit 2
fi
echo "COMBINED_B_DB_DISCOVERY=PASS"
echo "COMBINED_B_READER_LOGIN=NOT_TESTED"
echo "COMBINED_B_BACKUP_RESTORE=NOT_VERIFIED"

# Stage C: fixed PostgreSQL catalog queries within BEGIN READ ONLY.
if run_logged "GATE C: R31 STAGE 1 AWS SCHEMA METADATA" \
  b12_6_r31_stage1_aws_schema_readonly.sh gate_c.log; then
  echo "COMBINED_C_EXIT=0"
else
  echo "COMBINED_C_EXIT=NONZERO"
  echo "COMBINED_GATE=BLOCKED_SCHEMA_METADATA"
  exit 2
fi
if ! grep -Fxq 'R31_STAGE1_CATALOG_METADATA=COLLECTED' \
  "$STAGE_DIR/gate_c.log" ||
   ! grep -Fxq 'R31_STAGE1_SCHEMA_CONTRACT=REVIEW_REQUIRED' \
  "$STAGE_DIR/gate_c.log"; then
  echo "COMBINED_GATE=BLOCKED_SCHEMA_METADATA_INCOMPLETE"
  exit 2
fi

echo "=== COMBINED DECISION ==="
echo "COMBINED_READONLY_DISCOVERY=PASS"
echo "R31_STAGE1_FULL_SCHEMA_CERTIFICATION=REVIEW_REQUIRED"
echo "HISTORICAL_QA_REUSED_IN_THIS_RUN=0"
echo "QA_REUSE_PROVENANCE=NOT_VERIFIED"
echo "R31_STAGE2_SOURCE_EMPLOYEE_APPROVAL=BLOCKED"
echo "R31_STAGE3_PERMANENT_ADAPTER=NOT_IMPLEMENTED"
echo "R31_STAGE4_SECURITY_ROLLBACK=NOT_APPROVED"
echo "NEXT=COMPARE_SCHEMA_WITH_APPROVED_CONTRACT_AND_PIN_APP_DB_BINDING"
echo "FINANCIAL_APPLY_ACTION=NONE"
echo "DATABASE_MUTATIONS_BY_THIS_SCRIPT=NONE"
echo "PRODUCTION_RELEASE_ACTION=NONE"
echo "COMBINED_SCRIPT_EXIT=0"
