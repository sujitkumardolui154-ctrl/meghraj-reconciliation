#!/usr/bin/env python3
"""R31 Stage4: approved legacy-login runtime-preservation metadata, READ-ONLY.

Use only after previous preflight PASS. This check is NOT a new historical QA.
Never print environment VALUES, source bind paths, aliases, TLS/private keys,
Firebase settings, DB connection strings, tokens, or Docker inspect JSON.
Never modify Docker/Postgres/Caddy. The exact runtime still needs a private
operator-owned backup/release plan before a permanent replacement.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
SERVICE = "sbi-login-workspace"
OLD_ID = "sha256:f1b4c1376a4665de8eea49bb8c18283d743622549a3d4206ca445df32bb262f5"

class Stop(Exception):
    pass

def ensure(cond, label):
    if not cond:
        raise Stop(label)

def run(*args):
    try:
        p = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                           timeout=15, check=False)
    except (OSError, subprocess.TimeoutExpired):
        raise Stop("LOCAL_DOCKER_OR_GIT_METADATA_UNAVAILABLE") from None
    ensure(p.returncode == 0, "LOCAL_METADATA_COMMAND_FAILED")
    return p.stdout.decode("utf-8", "replace")

def source(sha):
    ensure(re.fullmatch(r"[a-f0-9]{40}", sha) is not None,
           "SOURCE_SHA_INVALID")
    ensure(run("git","-C",str(ROOT),"rev-parse","HEAD").strip() == sha,
           "SOURCE_HEAD_CHANGED")
    ensure(not run("git","-C",str(ROOT),"status","--porcelain").strip(),
           "SOURCE_TREE_DIRTY")
    print("R31_STAGE4_PROFILE_SOURCE=PASS_PINNED_CLEAN")

def inspect_runtime():
    names = run("docker","ps","--format","{{.Names}}").splitlines()
    selected = [x for x in names if SERVICE in x]
    ensure(len(selected)==1,"LOGIN_RUNTIME_NOT_UNIQUE")
    raw=run("docker","inspect","--type=container",selected[0])
    try:
        items=json.loads(raw)
    except ValueError:
        raise Stop("DOCKER_INSPECT_INVALID_JSON") from None
    ensure(type(items) is list and len(items)==1 and type(items[0]) is dict,
           "DOCKER_INSPECT_SHAPE_CHANGED")
    row=items[0]
    config=row.get("Config") or {}
    host=row.get("HostConfig") or {}
    networks=(row.get("NetworkSettings") or {}).get("Networks") or {}
    mounts=row.get("Mounts") or []
    env=config.get("Env") or []
    labels=config.get("Labels") or {}
    state=row.get("State") or {}
    ensure(row.get("Name","").lstrip("/")==selected[0],
           "RUNTIME_INSPECT_NAME_MISMATCH")
    ensure(row.get("Image")==OLD_ID,"ORIGINAL_IMAGE_ID_CHANGED")
    ensure(state.get("Running") is True,"ORIGINAL_LOGIN_NOT_RUNNING")
    ensure(config.get("User")=="10001:10001","ORIGINAL_LOGIN_UID_CHANGED")
    ensure(host.get("ReadonlyRootfs") is True,"ROOT_FILESYSTEM_NOT_READONLY")
    ensure(host.get("Privileged") is False,"RUNTIME_PRIVILEGED")
    ensure(host.get("NetworkMode") not in ("host","none",None,""),
           "NETWORK_MODE_UNAPPROVED")
    ensure(host.get("PortBindings") in (None,{}),
           "LOGIN_PUBLISHED_PORTS_UNEXPECTED")
    ensure(type(networks) is dict and len(networks)==1,
           "ORIGINAL_NETWORK_COUNT_CHANGED")
    ensure(type(mounts) is list and len(mounts)==2 and all(type(m) is dict for m in mounts),
           "ORIGINAL_MOUNT_COUNT_CHANGED")
    ensure(type(env) is list and len(env)==11
           and all(type(x) is str and "=" in x for x in env),
           "ORIGINAL_ENVIRONMENT_COUNT_CHANGED")
    ensure(type(labels) is dict,"DOCKER_LABELS_INVALID")
    ensure(not any((m.get("Destination") in (
        "/var/run/postgresql","/run/secrets/r31-dbstatus.conninfo"
    )) for m in mounts),"R31_POSTGRES_BIND_ALREADY_PRESENT")

    # Only print counts, safe classifications and yes/no checks.
    bind = sum(m.get("Type") == "bind" for m in mounts)
    named = sum(m.get("Type") == "volume" for m in mounts)
    tmpfs = sum(m.get("Type") == "tmpfs" for m in mounts)
    other = len(mounts)-bind-named-tmpfs
    ensure(other==0,"UNRECOGNIZED_MOUNT_TYPE")
    compose_project=labels.get("com.docker.compose.project")
    compose_service=labels.get("com.docker.compose.service")
    has_compose=(type(compose_project) is str and bool(compose_project)
                 and type(compose_service) is str and bool(compose_service))
    # Caddy must be able to continue resolving the same service alias. The
    # operator must privately inspect actual network and compose definitions.
    network=next(iter(networks.values()))
    ensure(type(network) is dict,"NETWORK_METADATA_INVALID")
    aliases=network.get("Aliases") or []
    ensure(type(aliases) is list,"NETWORK_ALIAS_METADATA_INVALID")
    stable_dns = SERVICE in aliases or selected[0] == SERVICE
    original_mounts_ro = sum(m.get("RW") is False for m in mounts)
    restart=(host.get("RestartPolicy") or {}).get("Name","")
    ensure(restart in ("no","always","on-failure","unless-stopped",""),
           "UNEXPECTED_RESTART_POLICY")
    tmpfs_config=host.get("Tmpfs") or {}
    ensure(type(tmpfs_config) is dict,"TMPFS_CONFIG_UNEXPECTED")
    print("R31_STAGE4_PROFILE_LOGIN_CONTAINER=PASS_UNIQUE_PINNED_ORIGINAL")
    print("R31_STAGE4_PROFILE_NONROOT_READONLY_NO_HOST_PORTS=PASS")
    print("R31_STAGE4_PROFILE_NETWORK_COUNT=1")
    print("R31_STAGE4_PROFILE_OLD_MOUNTS=2")
    print("R31_STAGE4_PROFILE_OLD_MOUNT_TYPES=BIND_%d_VOLUME_%d_TMPFS_%d" % (bind,named,tmpfs))
    print("R31_STAGE4_PROFILE_OLD_MOUNTS_READ_ONLY=%d" % original_mounts_ro)
    print("R31_STAGE4_PROFILE_OLD_ENV_COUNT=11")
    print("R31_STAGE4_PROFILE_DOCKER_COMPOSE_MANAGED="+("YES" if has_compose else "NO"))
    print("R31_STAGE4_PROFILE_CADDY_UPSTREAM_ALIAS="+("PRESENT" if stable_dns else "NEEDS_PRIVATE_REVIEW"))
    print("R31_STAGE4_PROFILE_ORIGINAL_RESTART_POLICY="+(restart or "UNSET"))
    print("R31_STAGE4_PROFILE_ORIGINAL_TMPFS_COUNT="+str(len(tmpfs_config)))
    print("R31_STAGE4_PROFILE_ORIGINAL_ENTRYPOINT="+("PRESENT" if config.get("Entrypoint") else "IMAGE_DEFAULT"))
    print("R31_STAGE4_PROFILE_ORIGINAL_COMMAND="+("PRESENT" if config.get("Cmd") else "IMAGE_DEFAULT"))
    print("R31_STAGE4_PROFILE_ENV_VALUES_MOUNT_SOURCES=NOT_DISCLOSED")
    print("R31_STAGE4_PROFILE_PRIVATE_RUNTIME_BACKUP=REQUIRED_BEFORE_CUTOVER")
    print("R31_STAGE4_PROFILE_DOCKER_MODIFICATIONS=NONE")
    print("R31_STAGE4_PROFILE_DATABASE_QUERIES=NONE")

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--source-sha",required=True)
    args=parser.parse_args()
    ensure(os.geteuid()==0,"ROOT_READ_ONLY_METADATA_REQUIRED")
    source(args.source_sha)
    inspect_runtime()
    print("R31_STAGE4_PROFILE_STATUS=READONLY_ACCEPTED_FOR_RELEASE_DESIGN")
    return 0

if __name__=="__main__":
    try:
        result=main()
    except Stop as err:
        reason=str(err)
        print("STOP_R31_STAGE4_PROFILE="+(reason if re.fullmatch(r"[A-Z_0-9]{3,100}",reason)
              else "OPERATOR_REVIEW_REQUIRED"))
        result=2
    except Exception:
        print("STOP_R31_STAGE4_PROFILE=UNEXPECTED_METADATA_FAILURE")
        result=2
    finally:
        print("FINANCIAL_APPLY=LOCKED")
        print("PRODUCTION_RELEASE=BLOCKED")
    raise SystemExit(result)
