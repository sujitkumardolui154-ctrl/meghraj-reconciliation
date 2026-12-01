#!/usr/bin/env bash
# SBI terminal evidence -> PRIVATE GitHub repository only.
# Allowlisted tasks; local raw logs NEVER leave the Lightsail server.
# Public repository receives code ONLY, never run artifacts or log output.
set -Eeuo pipefail
umask 077

if [ "$#" -ne 1 ]; then
  echo 'USAGE: bash scripts/sbi_private_terminal_runner.sh dashboard-remove'; exit 2
fi
STAGE="$1"
case "$STAGE" in
  dashboard-remove|dashboard-image-build|dashboard-image-activate|dashboard-inspect|main-http500-recover|login-flash-fix|login-flash-diagnose|startup-flash-fix|b125-readonly-preview|b125-subtabs|b125-subtabs|b125-bulk-export-preview|ui-copy-compact|tower-copy-inventory|reports-subtabs|awb-ui-preview|awb-live-preflight) ;;
  *) echo 'STOP_UNAPPROVED_STAGE'; echo 'USAGE: bash scripts/sbi_private_terminal_runner.sh dashboard-remove'; exit 2 ;;
esac

REPO=/home/ubuntu/sbi-bulk-report-integration/repo
BASE=/home/ubuntu/sbi-bulk-report-integration
PRIVATE_REPO=sujitkumardolui154-ctrl/sbi-qa-report-private
PRIVATE_URL=https://github.com/sujitkumardolui154-ctrl/sbi-qa-report-private.git
PRIVATE_PREFIX=terminal-evidence/sbi-workspace

cd "$REPO"

# Independently check that this repository is NOT public without sending
# credentials to GitHub's public API. A private repository returns 404 to
# unauthenticated metadata requests; clone below separately verifies access.
visibility_http="$(curl --noproxy '*' --silent --show-error \
  --connect-timeout 6 --max-time 12 -o /dev/null -w '%{http_code}' \
  https://api.github.com/repos/sujitkumardolui154-ctrl/sbi-qa-report-private || true)"
case "$visibility_http" in
  404) echo 'PRIVATE_GITHUB_PUBLIC_VISIBILITY=NOT_ACCESSIBLE_ANONYMOUSLY' ;;
  200) echo 'STOP_EVIDENCE_REPOSITORY_IS_PUBLIC'; exit 1 ;;
  *) echo "STOP_EVIDENCE_REPO_PRIVACY_UNVERIFIED_HTTP=$visibility_http"; exit 1 ;;
esac

test "$(git branch --show-current)" = ui/remove-dashboard-tab-20261201 || {
  echo 'STOP_WRONG_WORKTREE_BRANCH'; exit 1;
}
test -z "$(git status --porcelain --untracked-files=no)" || {
  echo 'STOP_DIRTY_WORKTREE'; exit 1;
}

# Confirm the PRIVATE destination can be read and written before invoking the
# task. Uses server-configured GitHub auth/credential helper; no prompt/token
# copied into shell history, stdout, or another repository.
WORK="$(mktemp -d /tmp/sbi-private-terminal.XXXXXXXX)"
trap 'rm -rf "$WORK"' EXIT
if ! GIT_TERMINAL_PROMPT=0 git clone -q --depth 1 --branch main \
  "$PRIVATE_URL" "$WORK/private" > /dev/null 2> "$WORK/private-clone.err"; then
  echo 'STOP_PRIVATE_GITHUB_ACCESS_NOT_CONFIGURED'
  echo 'TASK_NOT_RUN=YES'
  echo 'AUTH_ACTION=Authorize_this_AWS_host_for_the_PRIVATE_GitHub_repo'
  exit 3
fi
test -d "$WORK/private/.git" || {
  echo 'STOP_PRIVATE_REPO_CLONE_INVALID'; exit 1;
}
test "$(git -C "$WORK/private" remote get-url origin)" = "$PRIVATE_URL" || {
  echo 'STOP_PRIVATE_REMOTE_MISMATCH'; exit 1;
}

RUN_ID="$(date -u +%Y%m%dT%H%M%SZ)-$(git rev-parse --short=12 HEAD)-$$"
RAW_ROOT="$BASE/terminal-private-raw"
mkdir -p "$RAW_ROOT"
chmod 0700 "$RAW_ROOT"
RAW="$RAW_ROOT/$RUN_ID.log"
touch "$RAW"
chmod 0600 "$RAW"

echo "=== SBI PRIVATE TERMINAL RUN ==="
echo "STAGE=$STAGE"
echo 'PRIVATE_REPOSITORY=sbi-qa-report-private'
echo "RUN_ID=$RUN_ID"

# One authorized stage per turn; ChatGPT reviews its PRIVATE GitHub result
# before giving the next action. Do NOT run an arbitrary supplied shell command.
if [ "$STAGE" = dashboard-remove ]; then
  if (
    set -e
    python3 scripts/sbi_remove_dashboard_tab.py --verify dashboard_source/index.html
    bash -n scripts/sbi_remove_dashboard_live_ui.sh
    bash scripts/sbi_remove_dashboard_live_ui.sh
  ) > "$RAW" 2>&1; then
    RC=0
  else
    RC=$?
  fi
elif [ "$STAGE" = main-http500-recover ]; then
  if (
    set -e
    bash -n scripts/sbi_recover_main_http500.sh
    bash scripts/sbi_recover_main_http500.sh
  ) > "$RAW" 2>&1; then
    RC=0
  else
    RC=$?
  fi
elif [ "$STAGE" = dashboard-image-activate ]; then
  if (
    set -e
    bash -n scripts/sbi_activate_dashboardless_image.sh
    bash scripts/sbi_activate_dashboardless_image.sh
  ) > "$RAW" 2>&1; then
    RC=0
  else
    RC=$?
  fi
elif [ "$STAGE" = login-flash-diagnose ]; then
  if (
    set -e
    bash -n scripts/sbi_diagnose_login_flash_failure.sh
    bash scripts/sbi_diagnose_login_flash_failure.sh "$WORK/private/$PRIVATE_PREFIX/latest.json"
  ) > "$RAW" 2>&1; then
    RC=0
  else
    RC=$?
  fi
elif [ "$STAGE" = awb-live-preflight ]; then
  if (
    set -e
    bash -n scripts/sbi_awb_live_preflight.sh
    bash scripts/sbi_awb_live_preflight.sh
  ) > "$RAW" 2>&1; then
    RC=0
  else
    RC=$?
  fi
elif [ "$STAGE" = awb-ui-preview ]; then
  if (
    set -e
    bash -n scripts/sbi_deploy_awb_tracking_preview.sh
    bash scripts/sbi_deploy_awb_tracking_preview.sh
  ) > "$RAW" 2>&1; then
    RC=0
  else
    RC=$?
  fi
elif [ "$STAGE" = reports-subtabs ]; then
  if (
    set -e
    bash -n scripts/sbi_reports_subtabs_deploy.sh
    bash scripts/sbi_reports_subtabs_deploy.sh
  ) > "$RAW" 2>&1; then
    RC=0
  else
    RC=$?
  fi
elif [ "$STAGE" = tower-copy-inventory ]; then
  if (
    set -e
    bash -n scripts/sbi_control_tower_copy_inventory.sh
    bash scripts/sbi_control_tower_copy_inventory.sh
  ) > "$RAW" 2>&1; then
    RC=0
  else
    RC=$?
  fi
elif [ "$STAGE" = ui-copy-compact ]; then
  if (
    set -e
    bash -n scripts/sbi_condense_workspace_ui_copy.sh
    bash scripts/sbi_condense_workspace_ui_copy.sh
  ) > "$RAW" 2>&1; then
    RC=0
  else
    RC=$?
  fi
elif [ "$STAGE" = b125-bulk-export-preview ]; then
  if (
    set -e
    bash -n scripts/sbi_activate_b125_bulk_export_preview.sh
    bash scripts/sbi_activate_b125_bulk_export_preview.sh
  ) > "$RAW" 2>&1; then
    RC=0
  else
    RC=$?
  fi
elif [ "$STAGE" = b125-subtabs ]; then
  if (
    set -e
    bash -n scripts/sbi_b125_subtabs_live.sh
    bash scripts/sbi_b125_subtabs_live.sh
  ) > "$RAW" 2>&1; then
    RC=0
  else
    RC=$?
  fi
elif [ "$STAGE" = b125-subtabs ]; then
  if (
    set -e
    bash -n scripts/sbi_apply_b125_preview_subtabs.sh
    bash scripts/sbi_apply_b125_preview_subtabs.sh
  ) > "$RAW" 2>&1; then
    RC=0
  else
    RC=$?
  fi
elif [ "$STAGE" = b125-readonly-preview ]; then
  if (
    set -e
    bash -n scripts/sbi_enable_b125_readonly_module_preview.sh
    bash scripts/sbi_enable_b125_readonly_module_preview.sh
  ) > "$RAW" 2>&1; then
    RC=0
  else
    RC=$?
  fi
elif [ "$STAGE" = startup-flash-fix ]; then
  if (
    set -e
    bash -n scripts/sbi_fix_startup_flash.sh
    bash scripts/sbi_fix_startup_flash.sh
  ) > "$RAW" 2>&1; then
    RC=0
  else
    RC=$?
  fi
elif [ "$STAGE" = login-flash-fix ]; then
  if (
    set -e
    bash -n scripts/sbi_fix_login_dashboard_flash.sh
    bash scripts/sbi_fix_login_dashboard_flash.sh
  ) > "$RAW" 2>&1; then
    RC=0
  else
    RC=$?
  fi
elif [ "$STAGE" = dashboard-inspect ]; then
  if (
    set -e
    bash -n scripts/sbi_inspect_dashboard_live_state.sh
    bash scripts/sbi_inspect_dashboard_live_state.sh
  ) > "$RAW" 2>&1; then
    RC=0
  else
    RC=$?
  fi
else
  if (
    set -e
    python3 scripts/sbi_remove_dashboard_tab.py --verify dashboard_source/index.html
    bash -n scripts/sbi_package_dashboardless_live_image.sh
    bash scripts/sbi_package_dashboardless_live_image.sh
  ) > "$RAW" 2>&1; then
    RC=0
  else
    RC=$?
  fi
fi

# Upload ONLY a strict allowlist of status lines and exception classes.
# Never commit raw stdout/stderr: it may contain secrets or financial records.
OUT="$WORK/private/$PRIVATE_PREFIX"
mkdir -p "$OUT/runs"
python3 - "$RAW" "$OUT" "$RUN_ID" "$STAGE" "$RC" \
  "$(git rev-parse HEAD)" <<'PY'
import datetime
import json
import re
import sys
from pathlib import Path

raw, folder, run_id, stage, rc, revision = sys.argv[1:]
folder=Path(folder)
text=Path(raw).read_bytes().decode("utf-8", errors="replace")
lines=text.splitlines()

# General status syntax is restricted to uppercase keys and non-sensitive
# single-token values. Keys related to secrets or identity are never accepted.
status_re=re.compile(r"^([A-Z][A-Z0-9_]{3,79})=([A-Za-z0-9_.:-]{1,100})$")
safe_heading=re.compile(r"^=== [A-Z0-9 ._/-]{4,96} ===$")
forbid=re.compile(
  r"SECRET|TOKEN|PASSWORD|PASSWD|PRIVATE_KEY|API_KEY|EMAIL|COOKIE|"
  r"AUTHORIZATION|CREDENTIAL|SESSION|FIREBASE_ID|ADDRESS|PHONE|"
  r"PAYMENT|INVOICE_NO|CUSTOMER|CLIENT_NAME|BANK_ACCOUNT", re.I
)
allowed_prefixes=(
  "STOP_","SBI_","DASHBOARD_","CONTROL_","REPORTS_","DATABASE_UPDATE_",
  "FINANCIAL_APPLY","DATABASE_WRITES","FINANCIAL_DATABASE_WRITES",
  "PUBLIC_CADDY","LIVE_MAIN_","LIVE_REPORT_","OTHER_LIVE_",
  "IMAGE_","IMMUTABLE_","CURRENT_LIVE_","CONTAINER_",
  "MAIN_","BACKUP_","RUNNING_MAIN_","TASK_",
)
safe=[]
for row in lines:
  t=row.strip()
  if safe_heading.fullmatch(t):
    safe.append(t)
    continue
  m=status_re.fullmatch(t)
  if m and m.group(1).startswith(allowed_prefixes) and not forbid.search(m.group(1)):
    safe.append(t)
    continue
# Also record the failure class when Python emits an exception traceback,
# but NEVER record traceback lines, paths, credentials or raw error messages.
exception_classes=sorted(set(re.findall(
    r"(?m)^(?:AssertionError|RuntimeError|ValueError|KeyError|ImportError|"
    r"SyntaxError|PermissionError|FileNotFoundError|TypeError):", text
)))
exit_code=int(rc)
record={
  "schema":"sbi-private-terminal-evidence-v1",
  "stage":stage,
  "run_id":run_id,
  "recorded_at_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
  "source_git_commit":revision,
  "exit_code":exit_code,
  "task_result":"PASS" if exit_code==0 else "FAILED",
  "safe_terminal_output":safe,
  "exception_classes":exception_classes,
  "raw_terminal_output_uploaded":False,
  "local_raw_log_retained":True,
  "financial_writes_requested":False,
  "note":"Allowlisted status-only terminal evidence; no raw logs or secrets",
}
payload=json.dumps(record, indent=2, sort_keys=True)+"\n"
(folder/"latest.json").write_text(payload)
(folder/"runs"/(run_id+".json")).write_text(payload)
log="\n".join(safe+[f"TASK_EXIT_CODE={exit_code}"]+
              ([f"EXCEPTION_CLASS={x}" for x in exception_classes]))+"\n"
(folder/"latest.log").write_text(log)
(folder/"runs"/(run_id+".log")).write_text(log)
print("SAFE_STATUS_LINES="+str(len(safe)))
print("RAW_TERMINAL_LOG_UPLOADED=NO")
PY

# Explicit paths; cannot inadvertently add other files or environment data.
git -C "$WORK/private" add -- \
  "$PRIVATE_PREFIX/latest.json" "$PRIVATE_PREFIX/latest.log" \
  "$PRIVATE_PREFIX/runs/$RUN_ID.json" "$PRIVATE_PREFIX/runs/$RUN_ID.log"
git -C "$WORK/private" \
  -c user.name="SBI Private QA Evidence" \
  -c user.email="sbi-qa-evidence@localhost.invalid" \
  -c core.hooksPath=/dev/null \
  commit -qm "qa: private sanitized terminal $STAGE $RUN_ID" || {
    echo 'STOP_PRIVATE_EVIDENCE_COMMIT_FAILED'
    exit 4
  }
if ! GIT_TERMINAL_PROMPT=0 git -C "$WORK/private" push -q origin HEAD:main \
  2>"$WORK/private-push.err"; then
  echo 'STOP_PRIVATE_EVIDENCE_PUSH_FAILED'
  echo 'RAW_LOG_REMAINS_LOCAL=YES'
  exit 5
fi
echo 'PRIVATE_GITHUB_EVIDENCE_UPLOAD=PASS'
echo "LATEST_EVIDENCE=$PRIVATE_PREFIX/latest.json"
echo "STAGE_RESULT=$([ "$RC" -eq 0 ] && echo PASS || echo FAILED)"
echo 'NEXT_ACTION=ASK_CHATGPT_TO_CHECK_PRIVATE_GITHUB_TERMINAL_OUTPUT'
exit "$RC"
