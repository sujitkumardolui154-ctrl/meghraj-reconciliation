#!/usr/bin/env python3
"""R31 Stage 4 — PRIVATELY RESTORE a protected SQLite backup IN MEMORY ONLY.

Root-read-only audit of the already-approved snapshot produced by
r31_workspace_sqlite_snapshot_guarded.py. No copy back to the live database,
no writing to the original host SQLite database, no Docker changes,
no PostgreSQL SQL, and no sensitive data or filesystem paths printed.

This verifies the most recent *completed* protected snapshot is readable,
integrity-checks and can be restored into an isolated sqlite3 :memory:
database with a matching schema and row count. It does not prove off-host
recovery, freshness at future cutover, or complete incident recovery.
For excessive snapshots, fail closed rather than consuming unbounded RAM.
"""
from __future__ import annotations

import argparse
from contextlib import closing
import os
from pathlib import Path
import re
import sqlite3
import stat
from urllib.parse import quote

import r31_minimal_original_runtime_rollback_readiness_readonly as baseline
import r31_workspace_sqlite_snapshot_guarded as snapshot_source

ROOT=Path(__file__).resolve().parents[2]
BACKUP_ROOT=snapshot_source.BACKUPS
SNAP_ROOT=snapshot_source.SNAP_ROOT
REQUIRED_COLS=snapshot_source.EXPECTED_SCHEMA
MAX_IN_MEMORY_BYTES=128*1024*1024
FILE_NAME=re.compile(r"workspace-[0-9]{8}T[0-9]{6}Z-[a-f0-9]{12}\.sqlite3")

class Stop(Exception):
    pass

def require(condition, code):
    if not condition:
        raise Stop(code)

def check_root_directory(path, label):
    try:
        st=path.lstat()
    except OSError:
        raise Stop(label+"_MISSING") from None
    require(stat.S_ISDIR(st.st_mode) and
            st.st_uid==0 and st.st_gid==0 and
            stat.S_IMODE(st.st_mode)==0o700 and
            st.st_nlink>=2, label+"_UNSAFE")
    return st

def select_snapshot():
    check_root_directory(BACKUP_ROOT,"ORIGINAL_BACKUP_ROOT")
    check_root_directory(SNAP_ROOT,"WORKSPACE_SNAPSHOT_DIRECTORY")
    candidates=[]
    try:
        for item in SNAP_ROOT.iterdir():
            if FILE_NAME.fullmatch(item.name):
                s=item.lstat()
                require(stat.S_ISREG(s.st_mode)
                        and s.st_uid==0 and s.st_gid==0
                        and stat.S_IMODE(s.st_mode)==0o600
                        and s.st_nlink==1,
                        "WORKSPACE_BACKUP_FILE_PROTECTION_CHANGED")
                require(512<=s.st_size<=snapshot_source.MAX_DB_SIZE,
                        "WORKSPACE_BACKUP_SIZE_UNEXPECTED")
                candidates.append((item.name,item,s))
    except OSError:
        raise Stop("WORKSPACE_BACKUP_DIRECTORY_UNREADABLE") from None
    require(bool(candidates),"NO_COMPLETED_WORKSPACE_BACKUP")
    candidates.sort(key=lambda entry:entry[0])
    _,path,st=candidates[-1]
    require(st.st_size<=MAX_IN_MEMORY_BYTES,
            "WORKSPACE_BACKUP_TOO_LARGE_FOR_SAFE_MEMORY_RESTORE")
    print("R31_SQLITE_RESTORE_PROTECTED_BACKUP=PASS_ROOT_0600")
    print("R31_SQLITE_RESTORE_SNAPSHOT_SELECTION=LATEST_COMPLETED_FILENAME")
    print("R31_SQLITE_RESTORE_HOST_RAM_LIMIT=PASS_BOUNDED")
    print("R31_SQLITE_RESTORE_SNAPSHOT_FILENAME=NOT_DISCLOSED")
    return path,st

def open_private_readonly(path):
    # immutable means the completed snapshot is read-only even if a SQLite
    # journal is absent; it should never be modified by this verification.
    uri="file:"+quote(str(path),safe="/")+"?mode=ro&immutable=1"
    conn=sqlite3.connect(uri,uri=True,timeout=8)
    conn.execute("PRAGMA query_only=ON")
    return conn

def snapshot_signature(conn):
    integrity=conn.execute("PRAGMA integrity_check").fetchall()
    require(integrity==[("ok",)],"SNAPSHOT_SQLITE_INTEGRITY_FAILED")
    columns={str(row[1]) for row in
             conn.execute("PRAGMA table_info(personal_items)").fetchall()}
    require(REQUIRED_COLS.issubset(columns),
            "SNAPSHOT_PERSONAL_ITEMS_SCHEMA_CHANGED")
    row=conn.execute("SELECT COUNT(*) FROM personal_items").fetchone()
    require(row is not None and type(row[0]) is int and row[0]>=0,
            "SNAPSHOT_PERSONAL_ITEMS_COUNT_INVALID")
    return columns,row[0]

def recover_in_memory(path, stat_before):
    try:
        with closing(open_private_readonly(path)) as source:
            expected_cols,expected_count=snapshot_signature(source)
            # No temporary on-disk database; all recovery pages stay in RAM.
            with closing(sqlite3.connect(":memory:",timeout=15)) as recovered:
                recovered.execute("PRAGMA temp_store=MEMORY")
                source.backup(recovered,pages=128,sleep=0.03)
                cols,count=snapshot_signature(recovered)
                require(cols==expected_cols and count==expected_count,
                        "MEMORY_RESTORE_SCHEMA_OR_COUNT_MISMATCH")
                recovered.execute("PRAGMA query_only=ON")
    except sqlite3.Error:
        raise Stop("SQLITE_MEMORY_RESTORE_ENGINE_ERROR") from None
    try:
        after=path.lstat()
    except OSError:
        raise Stop("SNAPSHOT_FILE_DISAPPEARED_DURING_RESTORE") from None
    require(after.st_dev==stat_before.st_dev
            and after.st_ino==stat_before.st_ino
            and after.st_size==stat_before.st_size
            and after.st_mtime_ns==stat_before.st_mtime_ns,
            "SNAPSHOT_FILE_CHANGED_DURING_RESTORE")
    print("R31_SQLITE_RESTORE_SNAPSHOT_INTEGRITY=PASS_FULL_INTEGRITY_CHECK")
    print("R31_SQLITE_RESTORE_ISOLATED_MEMORY_DATABASE=PASS_RESTORED")
    print("R31_SQLITE_RESTORE_SCHEMA_AND_ROW_COUNT=PASS_MATCH_PRIVATE")
    print("R31_SQLITE_RESTORE_PERSONAL_DATA=NOT_PRINTED")
    print("R31_SQLITE_RESTORE_SOURCE_FILE=UNCHANGED")
    print("R31_SQLITE_RESTORE_HOST_OUTPUT_FILES=NONE")

def verify_live_original(sha):
    baseline.source(sha)
    live,network=baseline.running_original()
    image=baseline.inspect("image",baseline.ORIGINAL_IMAGE)
    require(image.get("Id")==baseline.ORIGINAL_IMAGE,
            "ORIGINAL_LOGIN_IMAGE_MISSING")
    baseline.candidate_image()
    baseline.backup_matches(live,network)
    print("R31_SQLITE_RESTORE_ORIGINAL_LOGIN=PASS_RUNNING_UNCHANGED")
    print("R31_SQLITE_RESTORE_ORIGINAL_PROFILE=PASS_PRIVATE_BACKUP_MATCH")

def main(sha):
    require(os.geteuid()==0,"ROOT_READONLY_OPERATOR_REQUIRED")
    verify_live_original(sha)
    path,st=select_snapshot()
    recover_in_memory(path,st)
    print("R31_SQLITE_RESTORE_READINESS=PASS_ISOLATED_MEMORY_ONLY")
    print("R31_SQLITE_RESTORE_OFFSITE_RECOVERY=NOT_TESTED")
    print("R31_SQLITE_RESTORE_FRESHNESS_AT_CUTOVER=NOT_VERIFIED")
    print("R31_SQLITE_RESTORE_LIVE_DB_MODIFICATIONS=NONE")
    print("R31_SQLITE_RESTORE_DOCKER_CHANGES=NONE")
    print("R31_SQLITE_RESTORE_POSTGRES_QUERIES=NONE")
    print("R31_SQLITE_RESTORE_CUTOVER=NOT_AUTHORIZED")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--source-sha",required=True)
    args=parser.parse_args()
    try:
        main(args.source_sha)
        status=0
    except (Stop,baseline.Stop) as e:
        reason=str(e)
        print("STOP_R31_SQLITE_RESTORE="+(
            reason if re.fullmatch(r"[A-Z_0-9]{3,110}",reason)
            else "OPERATOR_REVIEW_REQUIRED"))
        status=2
    except Exception:
        print("STOP_R31_SQLITE_RESTORE=UNEXPECTED_READONLY_REVIEW_REQUIRED")
        status=2
    finally:
        print("FINANCIAL_APPLY=LOCKED")
        print("PRODUCTION_RELEASE=BLOCKED")
    raise SystemExit(status)
