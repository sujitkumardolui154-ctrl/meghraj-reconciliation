#!/usr/bin/env python3
"""R31 — protected SQLite workspace snapshot, not financial DB backup.

PREPARED SOURCE: operator must explicitly approve an AWS-local workspace
database copy. No Docker mutations, Caddy change, PostgreSQL SQL, credential
read, employee financial access, or remote transfer.

The live workspace stays online. SQLite online backup copies a transactionally
consistent committed view even if live writes occur, but it does not include
writes made afterward. Revalidate/refresh before any future maintenance cutover.
The destination remains ON THE SAME HOST, not offsite disaster recovery.
"""
from __future__ import annotations

import argparse
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import subprocess
from urllib.parse import quote
import uuid

import r31_minimal_original_runtime_rollback_readiness_readonly as baseline

ROOT=Path(__file__).resolve().parents[2]
BACKUPS=Path("/var/backups/sbi-r31-dbstatus-runtime")
SNAP_ROOT=BACKUPS/"workspace-snapshots"
APP_FILENAME="workspace.sqlite3"
APP_ENV="SBI_PRIVATE_WORKSPACE_DB"
APP_IN_CONTAINER="/data/workspace.sqlite3"
EXPECTED_SCHEMA={
    "item_id","owner_uid","kind","title","body","priority","status",
    "due_on","created_utc","updated_utc",
}
CONFIRM="AUTHORIZE_R31_PROTECTED_WORKSPACE_SQLITE_SNAPSHOT_ONLY"
MAX_DB_SIZE=2*1024*1024*1024

class Stop(Exception): pass

def require(ok,reason):
    if not ok:
        raise Stop(reason)

def read_command(*args):
    try:
        p=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                         timeout=18,check=False)
    except (OSError,subprocess.TimeoutExpired):
        raise Stop("LOCAL_GIT_METADATA_UNAVAILABLE") from None
    require(p.returncode==0,"LOCAL_GIT_METADATA_COMMAND_FAILED")
    return p.stdout.decode("utf-8","replace").strip()

def source(sha):
    require(re.fullmatch(r"[a-f0-9]{40}",sha) is not None,
            "SNAPSHOT_SOURCE_SHA_INVALID")
    require(read_command("git","-C",str(ROOT),"rev-parse","HEAD")==sha,
            "SNAPSHOT_SOURCE_NOT_PINNED")
    require(not read_command("git","-C",str(ROOT),"status","--porcelain"),
            "SNAPSHOT_SOURCE_DIRTY")
    print("R31_WORKSPACE_SNAPSHOT_SOURCE=PASS_PINNED_CLEAN")

def root_dir(path, label, may_create=False):
    if may_create and not path.exists() and not path.is_symlink():
        path.mkdir(mode=0o700)
    try:
        st=path.lstat()
    except OSError:
        raise Stop(label+"_MISSING") from None
    require(stat.S_ISDIR(st.st_mode) and
            st.st_uid==0 and st.st_gid==0 and
            stat.S_IMODE(st.st_mode)==0o700 and
            st.st_nlink>=2,label+"_UNSAFE")
    return st

def workspace_source():
    original,network=baseline.running_original()
    backup=baseline.inspect("image",baseline.ORIGINAL_IMAGE)
    require(backup.get("Id")==baseline.ORIGINAL_IMAGE,
            "SNAPSHOT_ORIGINAL_IMAGE_MISSING")
    baseline.candidate_image()
    baseline.backup_matches(original,network)
    mounted={x.get("Destination"):x for x in (original.get("Mounts") or [])}
    require(set(mounted)=={"/data","/run/secrets/firebase-service-account.json"},
            "SNAPSHOT_ORIGINAL_MOUNT_DESTINATIONS_CHANGED")
    m=mounted["/data"]
    require(m.get("Type")=="bind" and m.get("RW") is True,
            "SNAPSHOT_WORKSPACE_MOUNT_NOT_HOST_WRITABLE_BIND")
    env=(original.get("Config") or {}).get("Env") or []
    matches=[x.partition("=")[2] for x in env
             if type(x) is str and x.startswith(APP_ENV+"=")]
    require(len(matches)==1 and matches[0]==APP_IN_CONTAINER,
            "SNAPSHOT_WORKSPACE_ENV_CHANGED")
    parent=Path(m.get("Source") or "")
    require(parent.is_absolute() and parent!=Path("/") and
            parent.name and parent.is_dir() and not parent.is_symlink(),
            "SNAPSHOT_WORKSPACE_HOST_DIRECTORY_UNSAFE")
    path=parent/APP_FILENAME
    require(not path.is_symlink(),"SNAPSHOT_WORKSPACE_SQLITE_SYMLINK_REFUSED")
    try: st=path.lstat()
    except OSError: raise Stop("SNAPSHOT_WORKSPACE_SQLITE_NOT_FOUND") from None
    require(stat.S_ISREG(st.st_mode)
            and st.st_nlink==1
            and st.st_uid==10001
            and stat.S_IMODE(st.st_mode)==0o600
            and 512<=st.st_size<=MAX_DB_SIZE,
            "SNAPSHOT_WORKSPACE_SQLITE_TYPE_OWNER_MODE_SIZE_UNSAFE")
    print("R31_WORKSPACE_SNAPSHOT_ORIGINAL_APP=PASS_UNCHANGED_RUNNING")
    print("R31_WORKSPACE_SNAPSHOT_DATA_SOURCE=PASS_ORIGINAL_HOST_MOUNT")
    print("R31_WORKSPACE_SNAPSHOT_DB_FILE=PASS_NON_SYMLINK_OWNER10001_MODE0600")
    print("R31_WORKSPACE_SNAPSHOT_SOURCE_LOCATION=NOT_DISCLOSED")
    return path,st

def ro_db(path):
    # Read the existing SQLite file only; do NOT use sqlite3.connect(path)
    # without mode=ro because that would create a missing source DB.
    uri="file:"+quote(str(path),safe="/")+"?mode=ro"
    return sqlite3.connect(uri,uri=True,timeout=12)

def sql_readonly_validation(path):
    try:
        with closing(ro_db(path)) as conn:
            conn.execute("PRAGMA query_only=ON")
            cols={str(row[1]) for row in
                  conn.execute("PRAGMA table_info(personal_items)").fetchall()}
            require(EXPECTED_SCHEMA.issubset(cols),
                    "SNAPSHOT_WORKSPACE_SCHEMA_UNEXPECTED")
            mode=str(conn.execute("PRAGMA journal_mode").fetchone()[0]).lower()
            require(mode in {"delete","truncate","persist","wal","memory","off"},
                    "SNAPSHOT_SQLITE_JOURNAL_MODE_UNEXPECTED")
    except sqlite3.Error:
        raise Stop("SNAPSHOT_SQLITE_READONLY_CONNECTION_FAILED") from None
    print("R31_WORKSPACE_SNAPSHOT_SCHEMA=PASS_PERSONAL_ITEMS")
    print("R31_WORKSPACE_SNAPSHOT_SQLITE_SOURCE=READONLY_OPEN_NO_ROW_MUTATION")

def assert_file_identity(path,st):
    try: after=path.lstat()
    except OSError: raise Stop("SNAPSHOT_SOURCE_DISAPPEARED") from None
    require(after.st_dev==st.st_dev and after.st_ino==st.st_ino
            and after.st_uid==st.st_uid and after.st_mode==st.st_mode
            and after.st_nlink==1,
            "SNAPSHOT_SOURCE_IDENTITY_CHANGED")

def choose_backup_path():
    root_dir(BACKUPS,"SNAPSHOT_PARENT_BACKUP_ROOT")
    root_dir(SNAP_ROOT,"SNAPSHOT_WORKSPACE_ROOT",may_create=True)
    stamp=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    unique=uuid.uuid4().hex[:12]
    path=SNAP_ROOT/("workspace-"+stamp+"-"+unique+".sqlite3")
    require(not path.exists() and not path.is_symlink(),
            "SNAPSHOT_BACKUP_FILENAME_COLLISION")
    return path

def snapshot(path,source_stat):
    # The source SQLite DB is not modified by the backup SQL statements.
    destination=choose_backup_path()
    capacity=os.statvfs(SNAP_ROOT)
    available=capacity.f_bavail*capacity.f_frsize
    require(available>=max(64*1024*1024,source_stat.st_size*3),
            "SNAPSHOT_HOST_FREE_SPACE_INSUFFICIENT")
    print("R31_WORKSPACE_SNAPSHOT_HOST_SPACE=PASS_CAPACITY_HEADROOM")
    temp=destination.with_suffix(".partial")
    require(not temp.exists() and not temp.is_symlink(),
            "SNAPSHOT_PARTIAL_ALREADY_EXISTS")
    print("R31_WORKSPACE_SNAPSHOT_STAGE=SOURCE_RECHECKED")
    assert_file_identity(path,source_stat)
    try:
        with closing(ro_db(path)) as src:
            src.execute("PRAGMA query_only=ON")
            # Exclusive create at 0600. sqlite3 can open an existing file, so
            # precreate securely with O_EXCL/O_NOFOLLOW before connecting.
            descriptor=os.open(temp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|
                               os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
            try:
                os.fchown(descriptor,0,0)
                os.fchmod(descriptor,0o600)
            finally:
                os.close(descriptor)
            with closing(sqlite3.connect(str(temp),timeout=15)) as dst:
                src.backup(dst,pages=128,sleep=0.05)
                dst.commit()
        meta=temp.lstat()
        require(stat.S_ISREG(meta.st_mode) and meta.st_uid==0
                and meta.st_gid==0 and meta.st_nlink==1
                and stat.S_IMODE(meta.st_mode)==0o600,
                "SNAPSHOT_BACKUP_OWNER_MODE_INVALID")
        print("R31_WORKSPACE_SNAPSHOT_STAGE=SQLITE_BACKUP_COMPLETED")
        with closing(ro_db(temp)) as verify:
            result=verify.execute("PRAGMA quick_check").fetchall()
            require(result==[("ok",)],"SNAPSHOT_SQLITE_QUICK_CHECK_FAILED")
            cols={str(x[1]) for x in
                  verify.execute("PRAGMA table_info(personal_items)").fetchall()}
            require(EXPECTED_SCHEMA.issubset(cols),
                    "SNAPSHOT_BACKUP_SCHEMA_INCOMPLETE")
        # Optionally calculate a hash in memory, but do not print a fingerprint
        # of personal notes/tasks; never include contents in GitHub/chat.
        with open(temp,"rb") as file:
            digest=hashlib.file_digest(file,"sha256").hexdigest()
        require(bool(re.fullmatch("[a-f0-9]{64}",digest)),
                "SNAPSHOT_BACKUP_HASH_FAILED")
        require(not destination.exists(),"SNAPSHOT_FINAL_PATH_COLLISION")
        os.replace(temp,destination)
        fsyncdir=os.open(SNAP_ROOT,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(fsyncdir)
        finally:os.close(fsyncdir)
        print("R31_WORKSPACE_SNAPSHOT=PASS_CREATED_ROOT_ONLY")
        print("R31_WORKSPACE_SNAPSHOT_INTEGRITY=PASS_SQLITE_QUICK_CHECK")
        print("R31_WORKSPACE_SNAPSHOT_SCHEMA=PASS_REQUIRED_COLUMNS")
        print("R31_WORKSPACE_SNAPSHOT_OWNER_MODE=ROOT_0600_PARENT_0700")
        print("R31_WORKSPACE_SNAPSHOT_CHECKSUM=CALCULATED_NOT_DISCLOSED")
        print("R31_WORKSPACE_SNAPSHOT_DATA_CONTENTS=NOT_DISCLOSED")
        print("R31_WORKSPACE_SNAPSHOT_LOCATION=PRIVATE_AWS_HOST_ONLY")
    except (sqlite3.Error,OSError) as exc:
        # Preserve any root-protected partial evidence; do not expose errors,
        # source file paths, SQLite queries or workspace data in terminal.
        raise Stop("SNAPSHOT_PRIVATE_COPY_UNVERIFIED_REVIEW_REQUIRED") from None

def main(sha,mode):
    require(os.geteuid()==0,"SNAPSHOT_ROOT_OPERATOR_REQUIRED")
    source(sha)
    live_path,stat_at_check=workspace_source()
    sql_readonly_validation(live_path)
    root_dir(BACKUPS,"SNAPSHOT_PARENT_BACKUP_ROOT")
    if mode=="preflight":
        print("R31_WORKSPACE_SNAPSHOT_PREFLIGHT=PASS_SOURCE_AND_MOUNT_READONLY")
        print("R31_WORKSPACE_SNAPSHOT_FILE_CREATED=NO")
        print("R31_WORKSPACE_SNAPSHOT_RESTORE=NOT_TESTED")
        print("R31_WORKSPACE_SNAPSHOT_DOCKER_CHANGES=NONE")
        return
    print("R31_WORKSPACE_SNAPSHOT_ACTION=HOST_ONLY_PROTECTED_COPY_REQUIRES_APPROVAL")
    print("R31_WORKSPACE_SNAPSHOT_APP_WRITES=NOT_PAUSED")
    try:
        answer=input("Type "+CONFIRM+" to create one private snapshot: ")
    except EOFError:
        raise Stop("SNAPSHOT_APPROVAL_NOT_RECEIVED") from None
    require(answer==CONFIRM,"SNAPSHOT_APPROVAL_NOT_RECEIVED")
    snapshot(live_path,stat_at_check)
    print("R31_WORKSPACE_SNAPSHOT_POST_SNAPSHOT_WRITES=NOT_INCLUDED")
    print("R31_WORKSPACE_SNAPSHOT_REFRESH_BEFORE_CUTOVER=REQUIRED")
    print("R31_WORKSPACE_SNAPSHOT_OFFSITE_RECOVERY=NOT_PROVIDED")
    print("R31_WORKSPACE_SNAPSHOT_RESTORE=NOT_TESTED")
    print("R31_WORKSPACE_SNAPSHOT_DOCKER_CHANGES=NONE")
    print("R31_WORKSPACE_SNAPSHOT_POSTGRES_QUERIES=NONE")
    print("R31_WORKSPACE_SNAPSHOT_CUTOVER=NOT_AUTHORIZED")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--source-sha",required=True)
    parser.add_argument("--mode",choices=("preflight","snapshot"),default="preflight")
    args=parser.parse_args()
    try:
        main(args.source_sha,args.mode)
        rc=0
    except (Stop,baseline.Stop) as e:
        code=str(e)
        print("STOP_R31_WORKSPACE_SNAPSHOT="+(
            code if re.fullmatch(r"[A-Z_0-9]{3,110}",code)
            else "OPERATOR_REVIEW_REQUIRED"))
        rc=2
    except Exception:
        print("STOP_R31_WORKSPACE_SNAPSHOT=UNEXPECTED_OPERATOR_REVIEW_REQUIRED")
        rc=2
    finally:
        print("FINANCIAL_APPLY=LOCKED")
        print("PRODUCTION_RELEASE=BLOCKED")
    raise SystemExit(rc)
