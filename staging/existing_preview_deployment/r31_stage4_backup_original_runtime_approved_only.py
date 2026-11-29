#!/usr/bin/env python3
"""R31 Stage 4: approved ROOT-ONLY ORIGINAL RUNTIME BACKUP.

HOST FILESYSTEM WRITE ONLY, NO DOCKER MUTATIONS, NO SQL OR APPLICATION DEPLOYMENT.
Never print Docker inspect JSON, env values, secret contents, mount source paths,
private network details, Firebase configuration, or full process arguments.

A production operator must separately approve creation of the root-only
sensitive backup and its custody, then type the exact confirmation phrase.
The backup is NOT by itself a validated rollback command.
"""
from __future__ import annotations

import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess

SERVICE_FRAGMENT="sbi-login-workspace"
ORIGINAL_IMAGE="sha256:f1b4c1376a4665de8eea49bb8c18283d743622549a3d4206ca445df32bb262f5"
BACKUP_ROOT=Path("/var/backups/sbi-r31-dbstatus-runtime")
APPROVAL="AUTHORIZE_R31_PRIVATE_ORIGINAL_RUNTIME_BACKUP_ONLY"

class Stop(Exception):
    pass

def require(ok, code):
    if not ok:
        raise Stop(code)

def docker(*args):
    try:
        res=subprocess.run(["/usr/bin/docker",*args],stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL,timeout=20,check=False)
    except (OSError,subprocess.TimeoutExpired):
        raise Stop("DOCKER_METADATA_UNAVAILABLE") from None
    require(res.returncode==0,"DOCKER_METADATA_COMMAND_FAILED")
    return res.stdout

def inspect_one(kind,name):
    try:
        data=json.loads(docker("inspect","--type="+kind,name))
    except (UnicodeError,ValueError):
        raise Stop("DOCKER_METADATA_INVALID") from None
    require(type(data) is list and len(data)==1 and type(data[0]) is dict,
            "DOCKER_METADATA_INVALID")
    return data[0]

def original_profile():
    names=docker("ps","--format","{{.Names}}").decode("utf-8","replace").splitlines()
    hits=[name for name in names if SERVICE_FRAGMENT in name]
    require(len(hits)==1,"ORIGINAL_LOGIN_NOT_UNIQUE")
    name=hits[0]
    row=inspect_one("container",name)
    require(row.get("Name","").lstrip("/")==name,
            "ORIGINAL_CONTAINER_IDENTITY_CHANGED")
    config=row.get("Config") or {}
    host=row.get("HostConfig") or {}
    state=row.get("State") or {}
    net=(row.get("NetworkSettings") or {}).get("Networks") or {}
    mounts=row.get("Mounts") or []
    env=config.get("Env") or []
    require(row.get("Image")==ORIGINAL_IMAGE,"ORIGINAL_IMAGE_CHANGED")
    require(state.get("Running") is True,"ORIGINAL_LOGIN_NOT_RUNNING")
    require(config.get("User")=="10001:10001","ORIGINAL_RUNTIME_USER_CHANGED")
    require(host.get("ReadonlyRootfs") is True and host.get("Privileged") is False,
            "ORIGINAL_SECURITY_BOUNDARY_CHANGED")
    require(host.get("PortBindings") in (None,{}),"ORIGINAL_HOST_PORTS_CHANGED")
    require(host.get("RestartPolicy",{}).get("Name")=="unless-stopped",
            "ORIGINAL_RESTART_POLICY_CHANGED")
    require(type(net) is dict and len(net)==1,
            "ORIGINAL_NETWORK_COUNT_CHANGED")
    require(type(mounts) is list and len(mounts)==2
            and all(type(x) is dict and x.get("Type")=="bind" for x in mounts),
            "ORIGINAL_BIND_MOUNTS_CHANGED")
    require(sum(x.get("RW") is False for x in mounts)==1,
            "ORIGINAL_MOUNT_READONLY_FLAG_CHANGED")
    require(type(env) is list and len(env)==11
            and all(type(x) is str and "=" in x for x in env),
            "ORIGINAL_ENVIRONMENT_COUNT_CHANGED")
    require(type(host.get("Tmpfs")) is dict and len(host["Tmpfs"])==1,
            "ORIGINAL_TMPFS_CHANGED")
    network_name=next(iter(net))
    network_meta=net[network_name]
    aliases=network_meta.get("Aliases") or []
    require(SERVICE_FRAGMENT in aliases or name==SERVICE_FRAGMENT,
            "ORIGINAL_CADDY_SERVICE_ALIAS_MISSING")
    require(not any(x.get("Destination") in
                    ("/var/run/postgresql",
                     "/run/secrets/r31-dbstatus.conninfo")
                    for x in mounts),
            "DATABASE_STATUS_ALREADY_MOUNTED")
    keys={x.split("=",1)[0] for x in env}
    require(not any(key in keys for key in
            ("SBI_R31_DB_STATUS_ENABLED","SBI_R31_DB_STATUS_DSN_FILE")),
            "DATABASE_STATUS_ALREADY_ENABLED")
    image=inspect_one("image",ORIGINAL_IMAGE)
    require(image.get("Id")==ORIGINAL_IMAGE,"ORIGINAL_IMAGE_NOT_PRESENT")
    net_rows=json.loads(docker("network","inspect",network_name))
    require(type(net_rows) is list and len(net_rows)==1
            and type(net_rows[0]) is dict,
            "ORIGINAL_NETWORK_NOT_AVAILABLE")
    return {"container":row,"image":image,"network":net_rows[0]}

def ensure_backup_directory():
    require(BACKUP_ROOT.parent.is_dir()
            and not BACKUP_ROOT.parent.is_symlink(),
            "HOST_BACKUP_PARENT_UNSAFE")
    if not BACKUP_ROOT.exists() and not BACKUP_ROOT.is_symlink():
        BACKUP_ROOT.mkdir(mode=0o700)
    st=BACKUP_ROOT.lstat()
    require(stat.S_ISDIR(st.st_mode)
            and st.st_uid==0 and st.st_gid==0
            and stat.S_IMODE(st.st_mode)==0o700,
            "BACKUP_ROOT_PERMISSIONS_INVALID")

def write_secure(path, data):
    fd=os.open(path, os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    try:
        os.fchown(fd,0,0)
        os.fchmod(fd,0o600)
        with os.fdopen(fd,"wb") as file:
            fd=-1
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
    finally:
        if fd>=0: os.close(fd)
    st=path.lstat()
    require(stat.S_ISREG(st.st_mode) and st.st_uid==0
            and stat.S_IMODE(st.st_mode)==0o600
            and st.st_nlink==1,
            "BACKUP_FILE_PERMISSIONS_INVALID")

def main():
    require(os.geteuid()==0,"ROOT_OPERATOR_REQUIRED")
    private=original_profile()
    print("=== R31 STAGE 4 ORIGINAL LOGIN PRIVATE BACKUP ===")
    print("R31_STAGE4_PREBACKUP_IMAGE=PASS_ORIGINAL_PINNED")
    print("R31_STAGE4_PREBACKUP_RUNTIME=PASS_ONE_NETWORK_TWO_BINDS_ELEVEN_ENV_ONE_TMPFS")
    print("R31_STAGE4_BACKUP_SCOPE=HOST_ROOT_ONLY_SENSITIVE_RUNTIME_METADATA")
    print("R31_STAGE4_DOCKER_ACTIONS=NONE")
    print("R31_STAGE4_DATABASE_ACTIONS=NONE")
    try:
        confirmation=input("Type "+APPROVAL+" to create private backup: ")
    except EOFError:
        raise Stop("OPERATOR_APPROVAL_NOT_RECEIVED") from None
    require(confirmation==APPROVAL,"OPERATOR_APPROVAL_NOT_RECEIVED")
    # Abort if original runtime was replaced between inspection and approval.
    after=original_profile()
    require(after["container"].get("Id")==private["container"].get("Id")
            and after["container"].get("Image")==private["container"].get("Image"),
            "ORIGINAL_CONTAINER_CHANGED_DURING_APPROVAL")
    ensure_backup_directory()
    moment=datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    directory=BACKUP_ROOT/("before-dbstatus-"+moment)
    directory.mkdir(mode=0o700)
    require(stat.S_IMODE(directory.lstat().st_mode)==0o700,
            "BACKUP_GENERATION_UNSAFE")
    # Full inspect is sensitive. Store on the private host only.
    files={
      "original-container.inspect.json":after["container"],
      "original-image.inspect.json":after["image"],
      "original-network.inspect.json":after["network"],
    }
    for filename,data in files.items():
        raw=(json.dumps(data,sort_keys=True,indent=2)+"\n").encode("utf-8")
        write_secure(directory/filename,raw)
    dfd=os.open(directory,os.O_RDONLY|os.O_DIRECTORY)
    try: os.fsync(dfd)
    finally: os.close(dfd)
    print("R31_STAGE4_ORIGINAL_RUNTIME_BACKUP=CREATED_PRIVATE_ROOT_ONLY")
    print("R31_STAGE4_ORIGINAL_CONTAINER_INSPECT=BACKED_UP_NOT_DISCLOSED")
    print("R31_STAGE4_ORIGINAL_IMAGE_INSPECT=BACKED_UP_NOT_DISCLOSED")
    print("R31_STAGE4_ORIGINAL_NETWORK_INSPECT=BACKED_UP_NOT_DISCLOSED")
    print("R31_STAGE4_BACKUP_OWNER_MODE=ROOT_0700_FILES_0600")
    print("R31_STAGE4_ROLLBACK_COMMAND=NOT_YET_AUTHORIZED")
    print("R31_STAGE4_NEW_DOCKER_IMAGE=NOT_BUILT")
    print("R31_STAGE4_CONTAINER_REPLACEMENT=NOT_PERFORMED")
    print("R31_STAGE4_CONNECTION_MOUNTS=NOT_INSTALLED")
    return 0

if __name__=="__main__":
    try: rc=main()
    except Stop as exc:
        label=str(exc)
        print("STOP_R31_STAGE4_BACKUP="+(
          label if re.fullmatch(r"[A-Z0-9_]{3,100}",label)
          else "SECURITY_REVIEW_REQUIRED"))
        rc=2
    except Exception:
        print("STOP_R31_STAGE4_BACKUP=UNEXPECTED_OPERATOR_REVIEW_REQUIRED")
        rc=2
    finally:
        print("FINANCIAL_APPLY=LOCKED")
        print("PRODUCTION_RELEASE=BLOCKED")
    raise SystemExit(rc)
