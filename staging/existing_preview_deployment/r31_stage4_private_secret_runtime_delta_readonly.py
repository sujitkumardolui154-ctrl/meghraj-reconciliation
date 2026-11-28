#!/usr/bin/env python3
"""R31 Stage 4: ONE NEW secret-file/runtime-delta preflight (READ-ONLY).

No password contents, environment values, mounted file contents, SQL,
Docker image builds or container actions. The previously approved Stage 3
socket/Docker tests need NOT be repeated.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import stat
import subprocess

ROOT = Path(__file__).resolve().parents[2]
HOST_SECRET = Path("/var/lib/sbi-r31-dbstatus/secrets/r31-dbstatus.conninfo")
LOGIN = "sbi-login-workspace"
EXPECTED_IMAGE = "sha256:f1b4c1376a4665de8eea49bb8c18283d743622549a3d4206ca445df32bb262f5"

class Gate(Exception):
    pass

def require(condition, message):
    if not condition:
        raise Gate(message)

def get(*args):
    try:
        result=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                              timeout=12,check=False)
    except (OSError,subprocess.TimeoutExpired):
        raise Gate("HOST_METADATA_UNAVAILABLE") from None
    require(result.returncode==0,"HOST_METADATA_COMMAND_FAILED")
    return result.stdout.decode("utf-8","replace")

def source_check(sha):
    require(re.fullmatch(r"[0-9a-f]{40}",sha) is not None,"SOURCE_SHA_INVALID")
    require(get("git","-C",str(ROOT),"rev-parse","HEAD").strip()==sha,
            "SOURCE_COMMIT_MISMATCH")
    require(not get("git","-C",str(ROOT),"status","--porcelain").strip(),
            "SOURCE_TREE_CHANGED")

def stat_secret():
    for directory in (HOST_SECRET.parent.parent,HOST_SECRET.parent):
        try:
            st=directory.lstat()
        except OSError:
            raise Gate("SECRET_PARENT_MISSING") from None
        require(stat.S_ISDIR(st.st_mode) and st.st_uid==0 and st.st_gid==0
                and stat.S_IMODE(st.st_mode)==0o700,
                "SECRET_PARENT_OWNER_OR_MODE_CHANGED")
    try:
        st=HOST_SECRET.lstat()
    except OSError:
        raise Gate("SECRET_FILE_MISSING") from None
    require(stat.S_ISREG(st.st_mode) and not HOST_SECRET.is_symlink()
            and st.st_uid==10001 and st.st_gid==10001
            and stat.S_IMODE(st.st_mode)==0o600
            and st.st_nlink==1 and 8<=st.st_size<=2048,
            "SECRET_FILE_OWNER_MODE_OR_FORMAT_CHANGED")
    # File content not read. A cryptographic verifier or DSN is NEVER printed.
    print("R31_STAGE4_HOST_SECRET_FILE=PASS_UID10001_MODE0600_SIZE_ONLY")
    print("R31_STAGE4_HOST_SECRET_PARENTS=PASS_ROOT_0700")
    print("R31_STAGE4_SECRET_CONTENT=NOT_READ")

def runtime_metadata():
    names=get("docker","ps","--format","{{.Names}}").splitlines()
    # Reuse Stage 3's already verified compose-compatible matching rule.
    # Never select a container only by substring when multiple candidates exist:
    # unique match + pinned image digest + runtime security checks are required.
    candidates=[name for name in names if LOGIN in name]
    require(len(candidates)==1,"EXISTING_LOGIN_CONTAINER_AMBIGUOUS_OR_ABSENT")
    selected=candidates[0]
    output=get("docker","inspect","--type=container",selected)
    try:
        rows=json.loads(output)
    except ValueError:
        raise Gate("DOCKER_INSPECT_SHAPE_CHANGED") from None
    require(type(rows) is list and len(rows)==1 and type(rows[0]) is dict,
            "DOCKER_INSPECT_SHAPE_CHANGED")
    item=rows[0]
    require(item.get("Name","").lstrip("/")==selected,
            "EXISTING_LOGIN_INSPECT_IDENTITY_MISMATCH")
    config=item.get("Config") or {}
    host=item.get("HostConfig") or {}
    networks=(item.get("NetworkSettings") or {}).get("Networks") or {}
    require(item.get("Image")==EXPECTED_IMAGE,"ORIGINAL_LOGIN_IMAGE_CHANGED")
    require((item.get("State") or {}).get("Running") is True,"LOGIN_NOT_RUNNING")
    require(config.get("User")=="10001:10001","LOGIN_USER_CHANGED")
    require(host.get("ReadonlyRootfs") is True and host.get("Privileged") is False,
            "CONTAINER_PRIVILEGE_CONTRACT_CHANGED")
    require(type(networks) is dict and bool(networks),"LOGIN_NETWORKS_NOT_FOUND")
    mounts=item.get("Mounts") or []
    require(type(mounts) is list,"LOGIN_MOUNTS_SHAPE_INVALID")
    require(all(type(m) is dict for m in mounts),"LOGIN_MOUNTS_SHAPE_INVALID")
    require(not any(
        m.get("Destination") in (
            "/var/run/postgresql",
            "/run/secrets/r31-dbstatus.conninfo"
        ) for m in mounts),"PG_MOUNTS_ALREADY_CHANGED")
    # No raw environment values or mount sources printed.
    env=config.get("Env") or []
    require(type(env) is list and all(type(x) is str and "=" in x for x in env),
            "LOGIN_ENV_SHAPE_INVALID")
    keys={x.split("=",1)[0] for x in env}
    require(not any(key in keys for key in (
        "SBI_R31_DB_STATUS_ENABLED",
        "SBI_R31_DB_STATUS_DSN_FILE",
    )),"DBSTATUS_ALREADY_CONFIGURED")
    print("R31_STAGE4_LOGIN_CONTAINER=PASS_UNIQUE_COMPOSE_COMPATIBLE_MATCH")
    print("R31_STAGE4_EXISTING_LOGIN=PASS_UNCHANGED_ORIGINAL_IMAGE")
    print("R31_STAGE4_EXISTING_LOGIN_NETWORK_COUNT="+str(len(networks)))
    print("R31_STAGE4_EXISTING_LOGIN_MOUNT_COUNT="+str(len(mounts)))
    print("R31_STAGE4_EXISTING_LOGIN_ENV_COUNT="+str(len(env)))
    print("R31_STAGE4_EXISTING_LOGIN_RUNTIME_VALUES=NOT_DISCLOSED")
    print("R31_STAGE4_PG_SOCKET_BIND=NOT_PRESENT")
    print("R31_STAGE4_STATUS_SECRET_BIND=NOT_PRESENT")

def main(sha):
    require(os.geteuid()==0,"HOST_ROOT_READONLY_METADATA_REQUIRED")
    source_check(sha)
    print("R31_STAGE4_PRECHECK_SOURCE=PASS_PINNED_CLEAN")
    stat_secret()
    runtime_metadata()
    print("R31_STAGE4_RUNTIME_PROFILE_REVIEW=REQUIRED_BEFORE_PERMANENT_REPLACEMENT")
    print("R31_STAGE4_DOCKER_BUILD=NOT_PERFORMED")
    print("R31_STAGE4_DOCKER_CONTAINER_REPLACEMENT=NOT_PERFORMED")
    print("R31_STAGE4_ADMIN_POSTGRES_CONNECTION=NOT_TESTED_FROM_APP")
    return 0

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--source-sha",required=True)
    opts=parser.parse_args()
    try:
        status=main(opts.source_sha)
    except Gate as exc:
        message=str(exc)
        print("STOP_R31_STAGE4="+(
            message if re.fullmatch(r"[A-Z0-9_]{3,90}",message)
            else "SECURITY_REVIEW_REQUIRED"))
        status=2
    except Exception:
        print("STOP_R31_STAGE4=UNEXPECTED_OPERATOR_REVIEW_REQUIRED")
        status=2
    finally:
        print("FINANCIAL_APPLY=LOCKED")
        print("PRODUCTION_RELEASE=BLOCKED")
    raise SystemExit(status)
