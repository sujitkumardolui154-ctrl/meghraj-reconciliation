#!/usr/bin/env python3
"""R31 single-route source integrity gate, no AWS/DB/HTTP side effects."""
from __future__ import annotations
import argparse
import json
import re
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
APP=ROOT/"staging/aws_login_v150/app.py"
ROUTE=ROOT/"staging/aws_login_v150/r31_inplace_single_route_qa.py"
ADAPTER=ROOT/"staging/aws_login_v150/r31_11_4_runtime_rls_adapter.py"
DOCKER=ROOT/"staging/aws_login_v150/Dockerfile.r31_inplace_single_route_candidate"
POLICY=ROOT/"staging/existing_preview_deployment/existing_preview_target_policy.json"
LOGIN="https://sbi-preview.13-232-241-221.sslip.io/login"

class ReviewRequired(Exception): pass

def require(yes,label):
    if not yes: raise ReviewRequired(label)

def main(sha):
    print("=== R31 EXISTING-URL SINGLE-ROUTE SOURCE CANDIDATE ===",flush=True)
    require(re.fullmatch(r"[0-9a-f]{40}",sha) is not None,"SOURCE_SHA_INVALID")
    for args,expected in (
        (["git","-C",str(ROOT),"rev-parse","HEAD"],sha),
        (["git","-C",str(ROOT),"status","--porcelain"],""),
    ):
        try:
            result=subprocess.run(args,text=True,capture_output=True,check=False,timeout=12)
        except (OSError,subprocess.TimeoutExpired):
            raise ReviewRequired("GIT_CHECK_UNAVAILABLE") from None
        require(result.returncode==0 and result.stdout.strip()==expected,
                "SOURCE_UNPINNED_OR_DIRTY")
    data=json.loads(POLICY.read_text("utf-8"))
    require(data.get("user_required_url")==LOGIN and
            data.get("financial_apply")=="LOCKED" and
            data.get("production_release")=="BLOCKED" and
            data.get("actual_deployment_performed") is False,
            "EXISTING_URL_OR_FINANCIAL_LOCK_CHANGED")
    print("R31_SINGLE_ROUTE_SOURCE_TARGET=PASS_EXACT_EXISTING_URL",flush=True)

    for path in (APP,ROUTE,ADAPTER):
        src=path.read_text(encoding="utf-8")
        compile(src,str(path),"exec")  # parse only, never import/execute
    print("R31_SINGLE_ROUTE_PYTHON_SYNTAX=PASS_SOURCE_ONLY",flush=True)

    app=APP.read_text("utf-8")
    source=ROUTE.read_text("utf-8")
    adapter=ADAPTER.read_text("utf-8")
    docker=DOCKER.read_text("utf-8")
    lines=[line.strip() for line in docker.splitlines()
           if line.strip() and not line.lstrip().startswith("#")]
    require(
        'os.environ.get("SBI_R31_INPLACE_RLS_ENABLED")' in app and
        'app.register_blueprint(inplace_rls)' in app and
        "R31_INPLACE_SINGLE_ROUTE_FAIL_CLOSED" in app and
        app.index("install_sessions(app)") < app.index("app.register_blueprint(inplace_rls)"),
        "SINGLE_ROUTE_STARTUP_GUARD_CHANGED")
    require(
        'ROUTE="/api/r31-private-qa/tenant-rls-source-r3114"' in source
        and "if request.method!=\"GET\"" in source
        and "_binding_for_uid(user.uid)" in source
        and "read_tenant_source_only(user,limit=3)" in source
        and "EMPTY_CANNOT_PROVE_ISOLATION" in source
        and "QA_NON_SYNTHETIC_SOURCE_REFUSED" in source
        and "MASTER_UID" in source,
        "READONLY_SINGLE_ROUTE_CONTRACT_CHANGED")
    print("R31_SINGLE_ROUTE_NEW_FEATURE_FLAG=PASS_DEFAULT_OFF_IN_SOURCE",flush=True)
    require(
        'QA_DB = "sbi_r31_11_4_auth_qa_20261126"' in adapter
        and 'QA_HOST = "sbi-r3114-private-postgres"' in adapter
        and "SET TRANSACTION READ ONLY" in adapter
        and "default_transaction_read_only=on" in adapter,
        "QA_DB_READONLY_PIN_CHANGED")
    print("R31_SINGLE_ROUTE_RESTRICTED_PG_ADAPTER=PASS_SOURCE_PINNED",flush=True)
    require(
        not any("r31_stage_blueprint.py" in line for line in lines)
        and not any("r31_11_3_runtime_rls_" in line for line in lines)
        and any("r31_inplace_single_route_qa.py" in line for line in lines)
        and "USER 10001:10001" in docker,
        "CANDIDATE_IMAGE_BROAD_STAGE_OR_UID_CHANGED")
    print("R31_SINGLE_ROUTE_BROAD_QA_SYNC=OMITTED_FROM_CANDIDATE_IMAGE",flush=True)
    print("R31_SINGLE_ROUTE_RUNTIME_INTEGRATION=NOT_DEPLOYED",flush=True)
    print("R31_SINGLE_ROUTE_A_B_REAL_HTTPS_RLS=NOT_TESTED",flush=True)
    print("R31_SINGLE_ROUTE_QA_FIXTURE_LIFECYCLE=NOT_APPROVED",flush=True)
    return 0

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--source-sha",required=True)
    args=p.parse_args()
    try:
        status=main(args.source_sha)
    except ReviewRequired as ex:
        s=str(ex)
        print("STOP=R31_SINGLE_ROUTE_"+(
            s if re.fullmatch(r"[A-Z0-9_]{3,80}",s) else "REVIEW_REQUIRED"),flush=True)
        status=2
    except (OSError,TypeError,ValueError,KeyError,SyntaxError,UnicodeError):
        print("STOP=R31_SINGLE_ROUTE_SOURCE_REVIEW_FAILED",flush=True)
        status=2
    finally:
        print("R31_SINGLE_ROUTE_FINANCIAL_APPLY=LOCKED",flush=True)
        print("R31_SINGLE_ROUTE_PRODUCTION_RELEASE=BLOCKED",flush=True)
    raise SystemExit(status)
