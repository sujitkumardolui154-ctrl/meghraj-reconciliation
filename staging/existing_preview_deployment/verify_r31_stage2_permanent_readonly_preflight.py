#!/usr/bin/env python3
"""R31 Stage 2 minimal permanent read-only API readiness (NO AWS writes).

This is a source-pinned *existing* runtime metadata check only; it never
deploys an app, configures Firebase, reads bank data, opens SQLite/Postgres,
changes a network, or mounts secrets. It does not authorize deployment.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import subprocess

ROOT=Path(__file__).resolve().parents[2]
POLICY=ROOT/"staging/existing_preview_deployment/existing_preview_target_policy.json"
APP=ROOT/"staging/aws_login_v150/app.py"
DOCKERFILE=ROOT/"staging/aws_login_v150/Dockerfile.r31_permanent_owner_evidence_readonly_candidate"
ROUTE=ROOT/"staging/aws_login_v150/r31_permanent_owner_evidence_readonly.py"
EXPECTED_URL="https://sbi-preview.13-232-241-221.sslip.io/login"
ROLLBACK_IMAGE="sha256:f1b4c1376a4665de8eea49bb8c18283d743622549a3d4206ca445df32bb262f5"
LOGIN_NAME="sbi-login-workspace"
STORAGE_KEY="SBI_PAYMENT_EVIDENCE_DIR"
READ_ONLY_FLAG="SBI_R31_PAYMENT_SOURCE_READONLY_ENABLED"

class Stop(Exception):
    pass

def require(ok,code):
    if not ok:
        raise Stop(code)

def execute(args):
    try:
        result=subprocess.run(args,capture_output=True,timeout=15,check=False)
    except (OSError,subprocess.TimeoutExpired):
        raise Stop("READONLY_INSPECTION_UNAVAILABLE") from None
    # Never display command errors; Docker inspect may contain environment.
    require(result.returncode==0,"READONLY_INSPECTION_FAILED")
    return result.stdout

def git_check(sha):
    require(re.fullmatch("[0-9a-f]{40}",sha) is not None,"SHA_INVALID")
    require(
        execute(["git","-C",str(ROOT),"rev-parse","HEAD"]).decode().strip()==sha,
        "PINNED_SHA_MISMATCH",
    )
    require(not execute(["git","-C",str(ROOT),"status","--porcelain"]).strip(),
            "SOURCE_DIRTY")

def source_check(sha):
    git_check(sha)
    try:
        p=json.loads(POLICY.read_text("utf-8"))
        app=APP.read_text("utf-8")
        docker=DOCKERFILE.read_text("utf-8")
        route=ROUTE.read_text("utf-8")
    except (OSError,UnicodeError,ValueError):
        raise Stop("SOURCE_OR_POLICY_MISSING") from None
    require(
        p.get("user_required_url")==EXPECTED_URL
        and p.get("financial_apply")=="LOCKED"
        and p.get("production_release")=="BLOCKED"
        and p.get("actual_deployment_performed") is False,
        "URL_OR_RELEASE_LOCK_CHANGED",
    )
    require(
        'os.environ.get("SBI_R31_PAYMENT_SOURCE_READONLY_ENABLED")' in app
        and "app.register_blueprint(owner_evidence_readonly)" in app
        and "financial_data_connected=False" in app
        and "financial_execution_enabled=False" in app,
        "APP_ROUTE_OR_FINANCE_LOCK_CHANGED",
    )
    require(
        "COPY staging/aws_login_v150/r31_permanent_owner_evidence_readonly.py" in docker
        and "USER 10001:10001" in docker
        and "r31_stage_blueprint.py /app/" not in docker
        and "r31_11_4_runtime_rls_adapter.py /app/" not in docker
        and "psycopg[binary]" not in docker,
        "PERMANENT_IMAGE_SOURCE_SCOPE_CHANGED",
    )
    require(
        'TABLE="payment_received_evidence_v1"' in route
        and 'conn.execute("PRAGMA query_only=ON")' in route
        and "WHERE owner_uid=?" in route
        and "central_postgresql_connected=False" in route,
        "READ_ONLY_SOURCE_CONTRACT_CHANGED",
    )

def docker_json(kind,name):
    try:
        raw=execute(["sudo","-n","docker",kind,"inspect",name])
        objects=json.loads(raw)
    except (UnicodeError,ValueError):
        raise Stop("DOCKER_METADATA_INVALID") from None
    require(type(objects) is list and len(objects)==1
            and type(objects[0]) is dict,"DOCKER_METADATA_INVALID")
    return objects[0]

def running_login_name():
    names=execute(["sudo","-n","docker","ps","--format","{{.Names}}"]).decode(
        "utf-8","replace").splitlines()
    matches=[name for name in names if LOGIN_NAME in name]
    require(len(matches)==1,"LOGIN_CONTAINER_MISSING_OR_AMBIGUOUS")
    return matches[0]

def inspect_existing_runtime():
    login=docker_json("container",running_login_name())
    require(login.get("State",{}).get("Running") is True,
            "LOGIN_NOT_RUNNING")
    require(login.get("Image")==ROLLBACK_IMAGE,
            "EXISTING_LOGIN_IMAGE_CHANGED_REVIEW_ROLLBACK")
    require(login.get("HostConfig",{}).get("Privileged") is False,
            "LOGIN_PRIVILEGED")
    require(login.get("HostConfig",{}).get("ReadonlyRootfs") is True,
            "LOGIN_ROOTFS_NOT_READONLY")
    require(login.get("HostConfig",{}).get("PortBindings") in (None,{}),
            "LOGIN_HOST_PORTS_CHANGED")
    # Image inspect is read-only; presence is needed for an operator rollback.
    image=docker_json("image",ROLLBACK_IMAGE)
    require(image.get("Id")==ROLLBACK_IMAGE,"ROLLBACK_IMAGE_NOT_AVAILABLE")
    cfg=login.get("Config") or {}
    env=cfg.get("Env") or []
    require(type(env) is list,"LOGIN_ENV_METADATA_INVALID")
    # Inspect env in memory ONLY, never echo its values or its private paths.
    params={}
    for item in env:
        if type(item) is not str or "=" not in item:
            raise Stop("LOGIN_ENV_METADATA_INVALID")
        key,value=item.split("=",1)
        if key in {STORAGE_KEY,READ_ONLY_FLAG}:
            require(key not in params,"DUPLICATE_SECURITY_SETTING")
            params[key]=value
    require(params.get(READ_ONLY_FLAG) in (None,""),
            "NEW_ROUTE_ALREADY_ENABLED_OR_RUNTIME_CHANGED")
    storage=params.get(STORAGE_KEY,"")
    print("R31_STAGE2_EXISTING_IMAGE=PASS_EXACT_BASELINE_AND_ROLLBACK_IMAGE_PRESENT")
    print("R31_STAGE2_EXISTING_LOGIN=PASS_NONPRIVILEGED_READONLY_UNPUBLISHED")
    print("R31_STAGE2_NEW_PERMANENT_ROUTE=NOT_DEPLOYED")
    if not storage:
        print("R31_STAGE2_PRIVATE_LEDGER_DIRECTORY=NOT_CONFIGURED_IN_EXISTING_LOGIN")
        print("R31_STAGE2_PRIVATE_LEDGER_PERSISTENCE=NOT_VERIFIED")
        return False
    require(storage.startswith("/") and storage not in ("/","/app"),
            "PRIVATE_LEDGER_DIRECTORY_INVALID")
    mounts=login.get("Mounts") or []
    require(type(mounts) is list,"MOUNT_METADATA_INVALID")
    persistent=False
    for mount in mounts:
        require(type(mount) is dict,"MOUNT_METADATA_INVALID")
        dest=mount.get("Destination")
        kind=mount.get("Type")
        if (type(dest) is str and dest not in ("","/")
            and (storage==dest or storage.startswith(dest.rstrip("/")+"/"))
            and kind in ("bind","volume")):
            persistent=True
    print("R31_STAGE2_PRIVATE_LEDGER_DIRECTORY=CONFIGURED_VALUE_REDACTED")
    print("R31_STAGE2_PRIVATE_LEDGER_PERSISTENCE="+(
        "PRESENT_IN_DOCKER_MOUNT_METADATA" if persistent
        else "NOT_VERIFIED_REVIEW_REQUIRED"
    ))
    return persistent

def main(sha):
    print("=== R31 STAGE 2 PERMANENT READONLY SECURITY AND ROLLBACK PREFLIGHT ===")
    source_check(sha)
    print("R31_STAGE2_SOURCE_AND_FINANCE_LOCKS=PASS_PINNED")
    ready=inspect_existing_runtime()
    print("R31_STAGE2_EXISTING_CADDY_FINGERPRINT=REUSE_PRIOR_OPERATOR_PASS")
    print("R31_STAGE2_SECURITY_APPROVAL=NOT_GRANTED_BY_METADATA")
    print("R31_STAGE2_PERMANENT_DEPLOYMENT=NOT_PERFORMED")
    if not ready:
        print("R31_STAGE2_CURRENT_RUNTIME_STORAGE=NOT_READY_FOR_PERMANENT_READ_ONLY_API")
        return 2
    print("R31_STAGE2_METADATA_PREFLIGHT=PASS_EXISTING_BASELINE_ONLY")
    print("R31_STAGE2_PERMISSION_AND_DATA_ACCESS=INDEPENDENT_REVIEW_REQUIRED")
    return 0

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--source-sha",required=True)
    opts=parser.parse_args()
    try:
        code=main(opts.source_sha)
    except Stop as err:
        message=str(err)
        label=message if re.fullmatch(r"[A-Z0-9_]{3,90}",message) else "REVIEW_REQUIRED"
        print("STOP=R31_STAGE2_"+label)
        code=2
    except (OSError,ValueError,TypeError,KeyError,UnicodeError):
        print("STOP=R31_STAGE2_METADATA_REVIEW_REQUIRED")
        code=2
    finally:
        print("R31_STAGE2_FINANCIAL_APPLY=LOCKED")
        print("R31_STAGE2_PRODUCTION_RELEASE=BLOCKED")
    raise SystemExit(code)
