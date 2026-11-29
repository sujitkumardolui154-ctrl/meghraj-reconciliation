#!/usr/bin/env python3
"""R31 Stage 4: ORIGINAL AWS LOGIN PRIVATE ROLLBACK READINESS (READ ONLY).

Never create/restart/reconfigure Docker containers, PostgreSQL or Caddy.
Do not disclose or upload sensitive Docker inspect JSON, environment values,
mount source paths, network configuration, secrets or backup contents.

Tests that the root-only original Docker inspect evidence still describes
the exact *running* original login and that BOTH original and newly built
candidate immutable image IDs remain locally available. This does NOT
construct, authorize, or execute a rollback; it precedes that separate gate.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import stat
import subprocess

ROOT=Path(__file__).resolve().parents[2]
BACKUP_ROOT=Path("/var/backups/sbi-r31-dbstatus-runtime")
LOGIN_FRAGMENT="sbi-login-workspace"
ORIGINAL_IMAGE="sha256:f1b4c1376a4665de8eea49bb8c18283d743622549a3d4206ca445df32bb262f5"
NEW_BUILD_SOURCE="5c3164375b06decc07a48e51ade095b1c28c68ee"
CANDIDATE_TAG="sbi-r31-dbstatus-minimal:"+NEW_BUILD_SOURCE[:12]
CANDIDATE_IMAGE="sha256:a493c8f4372b75b234d19e29c55d4b007d0a601801e9f8396d0e56400b941930"
BACKUP_NAMES=("original-container.inspect.json",
              "original-image.inspect.json",
              "original-network.inspect.json")

class Stop(Exception): pass

def require(ok, code):
    if not ok: raise Stop(code)

def stdout(*argv):
    try:
        p=subprocess.run(argv,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                         timeout=20,check=False)
    except (OSError,subprocess.TimeoutExpired):
        raise Stop("METADATA_COMMAND_UNAVAILABLE") from None
    require(p.returncode==0,"METADATA_COMMAND_FAILED")
    return p.stdout.decode("utf-8","replace")

def inspect(kind,name):
    try:
        data=json.loads(stdout("/usr/bin/docker","inspect","--type="+kind,name))
    except ValueError:
        raise Stop("DOCKER_INSPECT_JSON_INVALID") from None
    require(type(data) is list and len(data)==1 and type(data[0]) is dict,
            "DOCKER_INSPECT_SHAPE_CHANGED")
    return data[0]

def source(sha):
    require(re.fullmatch(r"[a-f0-9]{40}",sha) is not None,"SOURCE_SHA_INVALID")
    require(stdout("git","-C",str(ROOT),"rev-parse","HEAD").strip()==sha,
            "SOURCE_HEAD_CHANGED")
    require(not stdout("git","-C",str(ROOT),"status","--porcelain").strip(),
            "SOURCE_TREE_NOT_CLEAN")
    print("R31_ROLLBACK_READINESS_SOURCE=PASS_PINNED_CLEAN")

def private_json(path, base):
    require(path.parent==base,"UNEXPECTED_PRIVATE_BACKUP_PATH")
    fd=None
    try:
        st=path.lstat()
        require(stat.S_ISREG(st.st_mode) and st.st_uid==0 and st.st_gid==0
                and stat.S_IMODE(st.st_mode)==0o600 and st.st_nlink==1
                and 100<=st.st_size<=3*1024*1024,
                "PROTECTED_INSPECT_FILE_OWNER_OR_MODE_CHANGED")
        fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
        check=os.fstat(fd)
        require(check.st_dev==st.st_dev and check.st_ino==st.st_ino
                and check.st_size==st.st_size,
                "PROTECTED_INSPECT_REPLACED_DURING_READ")
        data=b""
        while len(data)<st.st_size:
            chunk=os.read(fd,min(65536,st.st_size-len(data)))
            if not chunk: break
            data+=chunk
        require(len(data)==st.st_size,
                "PROTECTED_INSPECT_SHORT_READ")
        obj=json.loads(data)
        require(type(obj) is dict,"PROTECTED_INSPECT_SHAPE_INVALID")
        return obj
    except (ValueError,UnicodeError):
        raise Stop("PROTECTED_INSPECT_JSON_INVALID") from None
    except OSError:
        raise Stop("PROTECTED_INSPECT_NOT_ACCESSIBLE") from None
    finally:
        if fd is not None: os.close(fd)

def candidate_image():
    image=inspect("image",CANDIDATE_TAG)
    config=image.get("Config") or {}
    label=config.get("Labels") or {}
    env=config.get("Env") or []
    require(image.get("Id")==CANDIDATE_IMAGE,
            "NEW_IMAGE_ID_CHANGED_OR_MISSING")
    require(type(label) is dict and
            label.get("org.opencontainers.image.revision")==NEW_BUILD_SOURCE
            and config.get("User")=="10001:10001"
            and config.get("WorkingDir")=="/app",
            "NEW_IMAGE_SOURCE_OR_USER_CHANGED")
    require(type(env) is list and
            "SBI_SOURCE_SHA="+NEW_BUILD_SOURCE in env,
            "NEW_IMAGE_SOURCE_ENV_CHANGED")
    require(CANDIDATE_TAG in (image.get("RepoTags") or []),
            "NEW_IMAGE_TAG_CHANGED")
    print("R31_ROLLBACK_READINESS_NEW_IMAGE=PASS_IMMUTABLE_PINNED_NONROOT")
    print("R31_ROLLBACK_READINESS_NEW_IMAGE_DIGEST="+CANDIDATE_IMAGE)

def running_original():
    names=stdout("/usr/bin/docker","ps","--format","{{.Names}}").splitlines()
    options=[name for name in names if LOGIN_FRAGMENT in name]
    require(len(options)==1,"ORIGINAL_LOGIN_NOT_UNIQUE_RUNNING")
    live=inspect("container",options[0])
    cfg=live.get("Config") or {}
    host=live.get("HostConfig") or {}
    net=(live.get("NetworkSettings") or {}).get("Networks") or {}
    mounts=live.get("Mounts") or []
    env=cfg.get("Env") or []
    require(live.get("Name","").lstrip("/")==options[0]
            and live.get("Image")==ORIGINAL_IMAGE
            and (live.get("State") or {}).get("Running") is True,
            "ORIGINAL_LOGIN_IDENTITY_CHANGED")
    require(cfg.get("User")=="10001:10001"
            and host.get("ReadonlyRootfs") is True
            and host.get("Privileged") is False
            and host.get("PortBindings") in (None,{})
            and (host.get("RestartPolicy") or {}).get("Name")=="unless-stopped",
            "ORIGINAL_RUNTIME_SECURITY_DRIFT")
    require(type(net) is dict and len(net)==1 and
            type(mounts) is list and len(mounts)==2 and
            all(type(m) is dict and m.get("Type")=="bind" for m in mounts) and
            sum(m.get("RW") is False for m in mounts)==1 and
            type(env) is list and len(env)==11 and
            type(host.get("Tmpfs")) is dict and len(host["Tmpfs"])==1,
            "ORIGINAL_RUNTIME_PROFILE_DRIFT")
    network_name=next(iter(net))
    aliases=net[network_name].get("Aliases") or []
    require(LOGIN_FRAGMENT in aliases or options[0]==LOGIN_FRAGMENT,
            "ORIGINAL_CADDY_ALIAS_MISSING")
    require(not any(m.get("Destination") in (
            "/var/run/postgresql","/run/secrets/r31-dbstatus.conninfo")
            for m in mounts),"DBSTATUS_MOUNTS_ALREADY_PRESENT")
    require("SBI_R31_DB_STATUS_ENABLED" not in {e.split("=",1)[0] for e in env}
            and "SBI_R31_DB_STATUS_DSN_FILE" not in
                {e.split("=",1)[0] for e in env},
            "ORIGINAL_DBSTATUS_FLAGS_ALREADY_PRESENT")
    print("R31_ROLLBACK_READINESS_ORIGINAL_LOGIN=PASS_RUNNING_UNCHANGED")
    print("R31_ROLLBACK_READINESS_ORIGINAL_NETWORKS=ONE_ALIAS_PRESENT")
    print("R31_ROLLBACK_READINESS_ORIGINAL_BINDS=TWO_ONE_READONLY")
    print("R31_ROLLBACK_READINESS_ORIGINAL_ENV_COUNT=11")
    print("R31_ROLLBACK_READINESS_ORIGINAL_TMPFS_COUNT=1")
    return live,network_name

def backup_matches(live,network_name):
    try: st=BACKUP_ROOT.lstat()
    except OSError: raise Stop("BACKUP_ROOT_MISSING") from None
    require(stat.S_ISDIR(st.st_mode) and st.st_uid==0 and st.st_gid==0
            and stat.S_IMODE(st.st_mode)==0o700,
            "BACKUP_ROOT_NOT_ROOT_ONLY")
    found=0
    for directory in BACKUP_ROOT.iterdir():
        if not directory.name.startswith("before-dbstatus-"):continue
        st=directory.lstat()
        require(stat.S_ISDIR(st.st_mode) and st.st_uid==0
                and st.st_gid==0 and stat.S_IMODE(st.st_mode)==0o700,
                "BACKUP_GENERATION_UNSAFE")
        try:
            old,old_image,old_network=[
                private_json(directory/name,directory) for name in BACKUP_NAMES
            ]
        except Stop:
            raise
        oldcfg=old.get("Config") or {}
        oldhost=old.get("HostConfig") or {}
        livecfg=live.get("Config") or {}
        livehost=live.get("HostConfig") or {}
        oldnets=(old.get("NetworkSettings") or {}).get("Networks") or {}
        livenets=(live.get("NetworkSettings") or {}).get("Networks") or {}
        old_mounts=old.get("Mounts") or []
        live_mounts=live.get("Mounts") or []
        static_match=(
            old.get("Id")==live.get("Id") and
            old.get("Image")==live.get("Image") and
            old.get("Name")==live.get("Name") and
            oldcfg==livecfg and
            oldhost==livehost and
            old_mounts==live_mounts and
            oldnets==livenets and
            old_image.get("Id")==ORIGINAL_IMAGE and
            old_network.get("Name")==network_name
        )
        if static_match:
            current_network=inspect("network",network_name)
            require(old_network.get("Id")==current_network.get("Id"),
                    "ORIGINAL_NETWORK_ID_CHANGED")
            found+=1
    require(found>=1,"NO_PROTECTED_BACKUP_MATCHES_CURRENT_ORIGINAL")
    print("R31_ROLLBACK_READINESS_PRIVATE_BACKUP=PASS_STATIC_ORIGINAL_PROFILE_IDENTICAL")
    print("R31_ROLLBACK_READINESS_BACKUP_CONTENT=NOT_DISCLOSED")
    print("R31_ROLLBACK_READINESS_PRIOR_IMAGE=PASS_AVAILABLE_IMMUTABLE")
    # Do not show mount source locations or examine their sensitive contents.
    mounts=live.get("Mounts") or []
    for m in mounts:
        src=m.get("Source")
        require(type(src) is str and src.startswith("/"),
                "ORIGINAL_MOUNT_SOURCE_INVALID")
        try:
            sm=os.lstat(src)
        except OSError:
            raise Stop("ORIGINAL_MOUNT_SOURCE_MISSING") from None
        require(stat.S_ISREG(sm.st_mode) or stat.S_ISDIR(sm.st_mode),
                "ORIGINAL_MOUNT_SOURCE_NOT_REGULAR")
    print("R31_ROLLBACK_READINESS_ORIGINAL_MOUNT_SOURCES=PASS_PRESENT_NOT_READ")
    print("R31_ROLLBACK_READINESS_CURRENT_VS_BACKUP=PASS_NO_STATIC_DRIFT")

def main(sha):
    require(os.geteuid()==0,"HOST_ROOT_READONLY_REVIEW_REQUIRED")
    source(sha)
    live,network_name=running_original()
    original_image=inspect("image",ORIGINAL_IMAGE)
    require(original_image.get("Id")==ORIGINAL_IMAGE,
            "ORIGINAL_IMAGE_LOCAL_STORE_MISSING")
    candidate_image()
    backup_matches(live,network_name)
    print("R31_ROLLBACK_READINESS_FULL_LAUNCH_RECONSTRUCTION=NOT_PERFORMED")
    print("R31_ROLLBACK_READINESS_EXECUTABLE_ROLLBACK_TEST=NOT_PERFORMED")
    print("R31_ROLLBACK_READINESS_CUTOVER_APPROVAL=NOT_GRANTED")
    print("R31_ROLLBACK_READINESS_DOCKER_CHANGES=NONE")
    print("R31_ROLLBACK_READINESS_DATABASE_QUERIES=NONE")
    print("R31_ROLLBACK_READINESS_SENSITIVE_VALUES=NOT_PRINTED")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--source-sha",required=True)
    arguments=parser.parse_args()
    try:
        main(arguments.source_sha)
        rc=0
    except Stop as problem:
        code=str(problem)
        print("STOP_R31_ROLLBACK_READINESS="+(
              code if re.fullmatch(r"[A-Z0-9_]{3,110}",code)
              else "OPERATOR_REVIEW_REQUIRED"))
        rc=2
    except Exception:
        print("STOP_R31_ROLLBACK_READINESS=UNEXPECTED_READONLY_REVIEW_REQUIRED")
        rc=2
    finally:
        print("FINANCIAL_APPLY=LOCKED")
        print("PRODUCTION_RELEASE=BLOCKED")
    raise SystemExit(rc)
