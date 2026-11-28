#!/usr/bin/env python3
"""R31 Stage 3: one mandatory host socket→container-boundary readiness check.

READS ONLY existing socket filesystem and existing login Docker metadata.
No DB login, secret read/creation, Docker launch, Caddy edit, PostgreSQL
config change or financial data access. Never print environment values.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import stat
import subprocess

BASE=Path(__file__).resolve().parents[2]
SOCKET=Path("/var/run/postgresql/.s.PGSQL.5432")
LOGIN_FRAGMENT="sbi-login-workspace"
OLD_IMAGE="sha256:f1b4c1376a4665de8eea49bb8c18283d743622549a3d4206ca445df32bb262f5"
ALLOWED_FLAGS={"SBI_R31_DB_STATUS_ENABLED", "SBI_R31_DB_STATUS_DSN_FILE"}
class Stop(Exception): pass

def insist(cond, code):
    if not cond: raise Stop(code)

def run(*args):
    try:
        result=subprocess.run(args,capture_output=True,check=False,timeout=12)
    except (OSError,subprocess.TimeoutExpired):
        raise Stop("READ_ONLY_METADATA_NOT_AVAILABLE") from None
    insist(result.returncode==0,"READ_ONLY_METADATA_FAILED")
    return result.stdout

def source(sha):
    insist(re.fullmatch("[0-9a-f]{40}",sha) is not None,"SOURCE_SHA_INVALID")
    insist(run("git","-C",str(BASE),"rev-parse","HEAD").decode().strip()==sha,
           "SOURCE_COMMIT_MISMATCH")
    insist(not run("git","-C",str(BASE),"status","--porcelain").strip(),
           "SOURCE_TREE_DIRTY")

def socket_boundary():
    insist(SOCKET.parent.is_dir() and SOCKET.exists(),"HOST_PG_SOCKET_NOT_PRESENT")
    parent=SOCKET.parent.stat()
    s=SOCKET.stat()
    insist(stat.S_ISSOCK(s.st_mode),"HOST_PG_SOCKET_NOT_UNIX_SOCKET")
    # Container UID10001 is not a host PostgreSQL service group member.
    insist(bool(parent.st_mode & stat.S_IXOTH)
           and bool(s.st_mode & stat.S_IWOTH),
           "HOST_SOCKET_UNAVAILABLE_TO_UNPRIVILEGED_UID")
    print("R31_STAGE3_HOST_PG16_SOCKET=PASS_PRESENT_TRAVERSABLE_BY_RESTRICTED_UID")

def login_boundary():
    names=run("sudo","-n","docker","ps","--format","{{.Names}}").decode(
        "utf-8","replace").splitlines()
    matches=[name for name in names if LOGIN_FRAGMENT in name]
    insist(len(matches)==1,"EXISTING_LOGIN_CONTAINER_AMBIGUOUS")
    raw=run("sudo","-n","docker","inspect","--type=container",matches[0])
    try:
        items=json.loads(raw)
    except ValueError: raise Stop("DOCKER_INSPECT_FORMAT_INVALID") from None
    insist(isinstance(items,list) and len(items)==1 and isinstance(items[0],dict),
           "DOCKER_INSPECT_FORMAT_INVALID")
    data=items[0]
    config=data.get("Config") or {}
    host=data.get("HostConfig") or {}
    insist((data.get("State") or {}).get("Running") is True,"LOGIN_NOT_RUNNING")
    insist(data.get("Image")==OLD_IMAGE,"EXISTING_LOGIN_IMAGE_CHANGED")
    insist(config.get("User")=="10001:10001","LOGIN_USER_NOT_PINNED_10001")
    insist(host.get("ReadonlyRootfs") is True and host.get("Privileged") is False,
           "LOGIN_ROOTFS_OR_PRIVILEGE_CHANGED")
    insist(host.get("PortBindings") in ({},None),"LOGIN_HOST_PORTS_PRESENT")
    insist(host.get("UsernsMode") in ("",None),"LOGIN_USER_NAMESPACE_MAPPING_REVIEW")
    # A daemon-wide userns-remap could change file ownership semantics.
    info=run("sudo","-n","docker","info","--format","{{json .SecurityOptions}}")
    try:
        options=json.loads(info)
    except ValueError: raise Stop("DOCKER_DAEMON_SECURITY_METADATA_INVALID") from None
    insist(type(options) is list,"DOCKER_DAEMON_SECURITY_METADATA_INVALID")
    insist(not any("userns" in str(item).lower() for item in options),
           "DOCKER_USERNS_REMAP_REQUIRES_OWNER_MAPPING_REVIEW")
    env=config.get("Env") or []
    insist(type(env) is list,"LOGIN_ENV_FORMAT_INVALID")
    keys=[]
    for entry in env:
        insist(isinstance(entry,str) and "=" in entry,"LOGIN_ENV_FORMAT_INVALID")
        keys.append(entry.split("=",1)[0])
    insist(not any(key in ALLOWED_FLAGS for key in keys),
           "DBSTATUS_ALREADY_ENABLED_OR_SECRET_CONFIGURED")
    mounts=data.get("Mounts") or []
    insist(type(mounts) is list,"LOGIN_MOUNTS_INVALID")
    for item in mounts:
        insist(type(item) is dict,"LOGIN_MOUNTS_INVALID")
        dest=item.get("Destination")
        insist(dest not in ("/var/run/postgresql", "/run/secrets/r31-dbstatus.conninfo"),
               "DBSTATUS_MOUNT_ALREADY_PRESENT")
    print("R31_STAGE3_EXISTING_LOGIN=PASS_NONPRIVILEGED_READONLY_IMAGE_PINNED")
    print("R31_STAGE3_EXISTING_LOGIN_POSTGRES_MOUNTS=NONE")
    print("R31_STAGE3_EXISTING_LOGIN_DBSTATUS_CREDENTIALS=NOT_CONFIGURED")

def main(sha):
    print("=== R31 STAGE 3 POSTGRES SOCKET AND EXISTING CONTAINER BOUNDARY ===")
    source(sha)
    print("R31_STAGE3_SOURCE=PASS_PINNED_CLEAN")
    socket_boundary()
    login_boundary()
    print("R31_STAGE3_SECRET_PROVISION=NOT_PERFORMED")
    print("R31_STAGE3_DOCKER_CHANGES=NONE")
    print("R31_STAGE3_APP_POSTGRES_CONNECTION=NOT_YET_CONNECTED")
    print("R31_STAGE3_PERMANENT_INPLACE_DEPLOYMENT=NOT_PERFORMED")
    return 0

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--source-sha",required=True)
    args=parser.parse_args()
    try: code=main(args.source_sha)
    except Stop as exc:
        reason=str(exc)
        code=2
        print("STOP_R31_STAGE3="+(reason if re.fullmatch("[A-Z0-9_]{3,90}",reason)
                                    else "REVIEW_REQUIRED"))
    except Exception:
        code=2
        print("STOP_R31_STAGE3=UNEXPECTED_METADATA_FAILURE")
    finally:
        print("R31_STAGE3_FINANCIAL_APPLY=LOCKED")
        print("R31_STAGE3_PRODUCTION_RELEASE=BLOCKED")
    raise SystemExit(code)
