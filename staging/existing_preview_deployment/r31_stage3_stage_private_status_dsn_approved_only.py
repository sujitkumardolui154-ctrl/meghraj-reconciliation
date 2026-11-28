#!/usr/bin/env python3
"""R31 Stage 3: ONE DBA/owner-authorized creation of private host conninfo file.

MUTATES HOST FILESYSTEM: execute only with separately approved Stage 3
credential staging change ticket and confirmation. Does NOT connect to PG,
launch/restart Docker, modify existing apps, edit HBA, or print secrets.

Exact Docker bind source:
 /var/lib/sbi-r31-dbstatus/secrets/r31-dbstatus.conninfo
Exact intended container mount:
 /run/secrets/r31-dbstatus.conninfo (read-only, UID 10001)
"""
from __future__ import annotations

import getpass
import os
from pathlib import Path
import re
import stat

BASE=Path("/var/lib/sbi-r31-dbstatus")
DIR=BASE/"secrets"
FILE=DIR/"r31-dbstatus.conninfo"
APPROVAL="APPROVE_R31_PRIVATE_DBSTATUS_SECRET_STAGE_ONLY"
MIN_LEN=16
MAX_LEN=256

class Refusal(Exception): pass

def require(test,why):
    if not test: raise Refusal(why)

def secure_dir(p):
    if not p.exists():
        p.mkdir(mode=0o700)
    require(not p.is_symlink() and p.is_dir(),"SECRET_DIR_UNSAFE")
    st=p.stat()
    require(st.st_uid==0 and st.st_gid==0
            and stat.S_IMODE(st.st_mode)==0o700,
            "SECRET_DIRECTORY_MUST_BE_ROOT_0700")

def quote_libpq(text):
    # In libpq keyword-value format, escape backslash and single-quote inside
    # a quoted value. Never print or log this output.
    return "'" + text.replace("\\","\\\\").replace("'","\\'") + "'"

def main():
    require(os.geteuid()==0,"ROOT_OPERATOR_REQUIRED")
    require(not FILE.exists() and not FILE.is_symlink(),
            "SECRET_ALREADY_EXISTS_NEVER_OVERWRITE")
    print("R31_STAGE3_SECRET_TARGET=DEDICATED_METADATA_ONLY_ROLE")
    print("R31_STAGE3_SECRET_SCOPE=PRIVATE_FILE_ONLY_NO_APP_DEPLOYMENT")
    print("No passwords are displayed or logged. Keep a private backup/rotation plan.")
    try:
        entered=input("Type "+APPROVAL+" to stage the private credential: ")
    except EOFError:
        raise Refusal("APPROVAL_NOT_ENTERED") from None
    require(entered==APPROVAL,"APPROVAL_NOT_ENTERED")
    password=getpass.getpass("Existing SCRAM role password (hidden): ")
    confirm=getpass.getpass("Repeat existing role password (hidden): ")
    require(password==confirm,"PASSWORD_CONFIRMATION_FAILED")
    require(MIN_LEN <= len(password) <= MAX_LEN
            and not any(ch in password for ch in ("\n","\r","\x00")),
            "PASSWORD_FORMAT_NOT_APPROVED")
    # These strings are not logged. Never use PGPASSWORD in process env or
    # place a password in shell history or process command-line arguments.
    conninfo=(
        "host=/var/run/postgresql port=5432 "
        "dbname=sbi_reconciliation_main "
        "user=sbi_r31_dbstatus_login "
        "password="+quote_libpq(password)+"\n"
    )
    require(len(conninfo.encode("utf-8"))<=2048,"CONNINFO_TOO_LARGE")
    secure_dir(BASE)
    secure_dir(DIR)
    # Atomic O_EXCL + O_NOFOLLOW: do not overwrite an existing secret.
    fd=os.open(FILE,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    try:
        try:
            os.fchown(fd,10001,10001)
            os.fchmod(fd,0o600)
            with os.fdopen(fd,"wb") as fp:
                fd=-1
                fp.write(conninfo.encode("utf-8"))
                fp.flush()
                os.fsync(fp.fileno())
        finally:
            if fd >= 0: os.close(fd)
        st=FILE.stat()
        require(st.st_uid==10001 and st.st_gid==10001
                and stat.S_IMODE(st.st_mode)==0o600
                and st.st_nlink==1 and stat.S_ISREG(st.st_mode),
                "SECRET_FILE_OWNER_OR_MODE_INVALID")
    except BaseException:
        FILE.unlink(missing_ok=True)
        raise
    print("R31_STAGE3_PRIVATE_DSN_FILE=CREATED_UID10001_MODE0600")
    print("R31_STAGE3_SECRET_PARENT=ROOT_ONLY_0700")
    print("R31_STAGE3_APP_SOCKET_MOUNT=NOT_PERFORMED")
    print("R31_STAGE3_APP_SECRET_MOUNT=NOT_PERFORMED")
    print("R31_STAGE3_EXISTING_APP=UNCHANGED")
    print("R31_STAGE3_PERMANENT_RELEASE=NOT_AUTHORIZED")
    return 0

if __name__=="__main__":
    try:
        code=main()
    except Refusal as e:
        label=str(e)
        print("STOP_R31_STAGE3_SECRET="+(
            label if re.fullmatch("[A-Z0-9_]{3,90}",label) else "REVIEW_REQUIRED"))
        code=2
    except Exception:
        print("STOP_R31_STAGE3_SECRET=OPERATOR_OR_FILESYSTEM_REVIEW_REQUIRED")
        code=2
    finally:
        print("FINANCIAL_APPLY=LOCKED")
        print("PRODUCTION_RELEASE=BLOCKED")
    raise SystemExit(code)
