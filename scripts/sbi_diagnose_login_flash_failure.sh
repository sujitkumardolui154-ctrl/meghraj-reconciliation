#!/usr/bin/env bash
# Analyze LAST private terminal failure locally, upload only diagnosis tags.
set -Eeuo pipefail
umask 077
test "$#" -eq 1 || { echo 'STOP_DIAGNOSIS_INPUT_MISSING'; exit 1; }
python3 - "$1" <<'PY'
import json,sys,re
from pathlib import Path
metadata=json.loads(Path(sys.argv[1]).read_text())
if metadata.get("stage")!="login-flash-fix" or metadata.get("task_result")!="FAILED":
    print("SBI_LOGIN_LAST_FAILURE=NOT_FOUND")
    raise SystemExit(1)
run_id=metadata.get("run_id","")
if not re.fullmatch(r"\d{8}T\d{6}Z-[a-f0-9]{12}-\d{1,12}",run_id):
    print("STOP_UNSAFE_RUN_ID"); raise SystemExit(1)
raw=Path("/home/ubuntu/sbi-bulk-report-integration/terminal-private-raw")/(run_id+".log")
if not raw.is_file():
    print("SBI_LOGIN_RAW_EVIDENCE=NOT_FOUND"); raise SystemExit(1)
s=raw.read_text(errors="replace")
# Never emit any raw lines; code classes only. Results readable in private GitHub.
classes=(
 ("CONTAINER_FILE_MISSING",r"Could not find the file|No such file or directory"),
 ("RUNTIME_FILE_PERMISSION",r"PermissionError|permission denied|Permission denied"),
 ("READONLY_FILESYSTEM",r"Read-only file system"),
 ("COPY_ARCHIVE_ERROR",r"Error response from daemon|invalid tar|Error processing tar file"),
 ("EXPECTED_LOGIN_SOURCE_MISMATCH",r"STOP_LOGIN_SOURCE_DIFFERENT_FROM_APPROVED_BASELINE"),
 ("OLD_DASHBOARD_PRESENT",r"STOP_OLD_DASHBOARD_STILL_ON_MAIN"),
 ("REPORT_FORM_MISSING",r"STOP_REPORT_FORM_MISSING"),
 ("FINANCIAL_LOCK_MISSING",r"STOP_FINANCIAL_LOCK_MISSING"),
 ("FILE_HASH_MISMATCH",r"STOP_DEPLOYED_LOGIN_SOURCE_HASH_MISMATCH"),
 ("RUNTIME_READ_FAILURE",r"STOP_LOGIN_RUNTIME_FILE_READ_FAILED"),
 ("PUBLIC_LOGIN_FAILURE",r"STOP_PUBLIC_LOGIN_ASSET_HTTP"),
 ("AUTH_GUARD_FAILURE",r"STOP_REPORT_ACCESS_GUARD_CHANGED"),
 ("GATEWAY_UPSTREAM_MISMATCH",r"STOP_MAIN_GATEWAY_UPSTREAM_CHANGED"),
 ("NONZERO_SHELL_COMMAND",r"command not found|not permitted|Operation not permitted"),
)
matched=[name for name,needle in classes if re.search(needle,s,re.I)]
if matched:
    for name in matched:
        print("SBI_LOGIN_FAILURE_CLASS="+name)
else:
    print("SBI_LOGIN_FAILURE_CLASS=UNCLASSIFIED")
# Existing STOP labels are already allowlisted in the private runner.
for val in sorted(set(re.findall(r"(?m)^STOP_[A-Z0-9_]{4,80}",s))):
    print("SBI_LOGIN_STOP_CODE="+val)
print("SBI_LOGIN_RAW_LOG_ANALYZED=PASS")
print("SBI_LOGIN_RAW_LOG_UPLOADED=NO")
PY
