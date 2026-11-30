#!/usr/bin/env bash
# R31 Stage 1G: SHA-pinned SOURCE-ONLY report authorization boundary audit.
# No AWS API calls, secrets, PostgreSQL/financial data, app requests or mutations.
set -euo pipefail
umask 077
echo "=== R31 STAGE 1G SOURCE AUTHORIZATION BOUNDARY ==="
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
SOURCE_PIN="9ab7c008302acc14ed982445e6e080450d9b1e4b"
BASE="https://raw.githubusercontent.com/sujitkumardolui154-ctrl/meghraj-reconciliation/${SOURCE_PIN}/dashboard_source"
curl -fsSL --connect-timeout 5 --max-time 30 "${BASE}/sbi_report_access.py" -o "$TMP/sbi_report_access.py"
curl -fsSL --connect-timeout 5 --max-time 30 "${BASE}/production_gateway.py" -o "$TMP/production_gateway.py"
python3 - "$TMP/sbi_report_access.py" "$TMP/production_gateway.py" <<'PY'
import ast
from pathlib import Path
import sys

def parse_checked(path):
    data = Path(path).read_bytes()
    if len(data) > 120_000:
        raise SystemExit("STOP=SOURCE_TOO_LARGE")
    return ast.parse(data.decode("utf-8"))

def func(tree, name):
    found=[n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name==name]
    if len(found)!=1:
        raise SystemExit("STOP=REQUIRED_SOURCE_FUNCTION_MISSING")
    return found[0]

helper=parse_checked(sys.argv[1])
gateway=parse_checked(sys.argv[2])
access=func(helper,"can_view_report")
forward=func(gateway,"forward_database_report")
source_fn=ast.unparse(access)
forward_source=ast.unparse(forward)
helper_args={a.arg for a in access.args.args+access.args.kwonlyargs}
# This is a diagnostic source finding, not a runtime security verdict.
claim=("sbi_report_viewer" in Path(sys.argv[1]).read_text() and "dil_dashboard" in source_fn)
scope_args=bool(helper_args & {"sol_id","branch_code","owner_uid","tenant_id","allowed_sols"})
has_downstream=("requests.get(" in forward_source and "get_backend_token" in forward_source)
forward_uid=any(k in forward_source for k in ("identity['uid']", 'identity["uid"]', "g.dil_identity['uid']", 'g.dil_identity["uid"]', '"X-Employee-UID"', '"X-Owner-UID"'))
if not claim or not has_downstream:
    raise SystemExit("STOP=SOURCE_EXPECTATIONS_CHANGED")
print("R31_STAGE1G_PINNED_SOURCE_REVIEW=COLLECTED")
print("R31_STAGE1G_EXPLICIT_VIEWER_CLAIMS=" + ("YES" if claim else "NO"))
print("R31_STAGE1G_HELPER_SCOPE_ARG=" + ("YES" if scope_args else "NO"))
print("R31_STAGE1G_GATEWAY_BACKEND_FORWARD=" + ("YES" if has_downstream else "NO"))
print("R31_STAGE1G_EXPLICIT_USER_UID_FORWARD=" + ("YES" if forward_uid else "NO"))
print("R31_STAGE1G_EFFECTIVE_TENANT_ISOLATION=UNVERIFIED")
print("R31_STAGE1G_DEPLOYED_SOURCE_PARITY=NOT_TESTED")
print("R31_STAGE1G_SECURITY_CONTRACT=REVIEW_REQUIRED")
PY
echo "R31_STAGE1G_FINANCIAL_APPLY=LOCKED"
echo "R31_STAGE1G_PRODUCTION_RELEASE=BLOCKED"
