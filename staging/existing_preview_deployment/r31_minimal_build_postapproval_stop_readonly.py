#!/usr/bin/env python3
"""R31 minimal image build: ONE NEW failure diagnosis, STRICTLY READ ONLY.

Classifies the private Docker build log and missing/colliding candidate tag.
Does not alter log, image, containers, filesystem, Git or PostgreSQL.
Never prints Docker inspect, log lines, environment values, secrets or paths.
The earlier build raised an unexpected exception after typed approval; there
is not yet enough evidence to attribute that to a log collision or build.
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
PREVIOUS_BUILD_SOURCE="af47124d1b770eee6f1553cf30921ca6b86c1742"
TAG="sbi-r31-dbstatus-minimal:"+PREVIOUS_BUILD_SOURCE[:12]
LOG_ROOT=Path("/var/backups/sbi-r31-dbstatus-runtime")
LOG=LOG_ROOT/("minimal-image-build-"+PREVIOUS_BUILD_SOURCE[:12]+".log")
ORIGINAL_IMAGE="sha256:f1b4c1376a4665de8eea49bb8c18283d743622549a3d4206ca445df32bb262f5"
ORIGINAL="sbi-login-workspace"

class Stop(Exception):
    pass

def guard(value, reason):
    if not value:
        raise Stop(reason)

def run(args):
    try:
        p=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                         timeout=20,check=False)
    except (OSError,subprocess.TimeoutExpired):
        raise Stop("READONLY_METADATA_UNAVAILABLE") from None
    return p.returncode,p.stdout.decode("utf-8","replace")

def source(sha):
    guard(re.fullmatch(r"[0-9a-f]{40}",sha) is not None,"SOURCE_SHA_INVALID")
    r,head=run(["git","-C",str(ROOT),"rev-parse","HEAD"])
    guard(r==0 and head.strip()==sha,"SOURCE_CHECKOUT_SHA_MISMATCH")
    r,status=run(["git","-C",str(ROOT),"status","--porcelain"])
    guard(r==0 and not status.strip(),"SOURCE_WORKTREE_CHANGED")
    print("R31_MINIMAL_DIAG_SOURCE=PASS_PINNED_CLEAN")

def unchanged_original():
    r,out=run(["/usr/bin/docker","ps","--format","{{.Names}}"])
    guard(r==0,"DOCKER_PS_UNAVAILABLE")
    matches=[x for x in out.splitlines() if ORIGINAL in x]
    guard(len(matches)==1,"OLD_LOGIN_NOT_UNIQUE_RUNNING")
    r,raw=run(["/usr/bin/docker","inspect","--type=container",matches[0]])
    guard(r==0,"OLD_LOGIN_INSPECT_UNAVAILABLE")
    try:
        doc=json.loads(raw)
    except ValueError:
        raise Stop("OLD_LOGIN_INSPECT_JSON_INVALID") from None
    guard(type(doc) is list and len(doc)==1 and type(doc[0]) is dict,
          "OLD_LOGIN_INSPECT_INVALID_SHAPE")
    item=doc[0]
    guard(item.get("Image")==ORIGINAL_IMAGE
          and (item.get("State") or {}).get("Running") is True
          and item.get("Name","").lstrip("/")==matches[0],
          "ORIGINAL_IMAGE_OR_LOGIN_CHANGED")
    print("R31_MINIMAL_DIAG_OLD_LOGIN=PASS_UNCHANGED_RUNNING")

def image_tag():
    r,raw=run(["/usr/bin/docker","image","inspect",TAG])
    if r:
        print("R31_MINIMAL_DIAG_CANDIDATE_TAG=ABSENT")
        return
    try:
        doc=json.loads(raw)
    except ValueError:
        raise Stop("CANDIDATE_IMAGE_INSPECT_MALFORMED") from None
    guard(type(doc) is list and len(doc)==1 and type(doc[0]) is dict,
          "CANDIDATE_IMAGE_INSPECT_MALFORMED")
    image_id=doc[0].get("Id")
    guard(type(image_id) is str and
          re.fullmatch(r"sha256:[a-f0-9]{64}",image_id),
          "CANDIDATE_IMAGE_ID_INVALID")
    print("R31_MINIMAL_DIAG_CANDIDATE_TAG=PRESENT")
    print("R31_MINIMAL_DIAG_CANDIDATE_IMAGE_ID="+image_id)
    print("R31_MINIMAL_DIAG_CANDIDATE_DEPLOYMENT=NOT_AUTHORIZED")

def log_check():
    try:
        parent=LOG_ROOT.lstat()
        guard(stat.S_ISDIR(parent.st_mode)
              and parent.st_uid==0 and parent.st_gid==0
              and stat.S_IMODE(parent.st_mode)==0o700,
              "PRIVATE_BUILD_LOG_DIRECTORY_UNSAFE")
        if not LOG.exists() and not LOG.is_symlink():
            print("R31_MINIMAL_DIAG_PRIVATE_BUILD_LOG=ABSENT")
            print("R31_MINIMAL_DIAG_LOG_COLLISION=NOT_SUPPORTED_BY_METADATA")
            return
        metadata=LOG.lstat()
        guard(stat.S_ISREG(metadata.st_mode)
              and metadata.st_uid==0 and metadata.st_gid==0
              and stat.S_IMODE(metadata.st_mode)==0o600
              and metadata.st_nlink==1,
              "PRIVATE_BUILD_LOG_METADATA_UNSAFE")
        guard(0<=metadata.st_size<=8*1024*1024,
              "PRIVATE_BUILD_LOG_TOO_LARGE")
        fd=os.open(LOG,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
        try:
            second=os.fstat(fd)
            guard(second.st_dev==metadata.st_dev
                  and second.st_ino==metadata.st_ino
                  and second.st_size==metadata.st_size,
                  "PRIVATE_BUILD_LOG_CHANGED_DURING_READ")
            content=os.read(fd,8*1024*1024+1)
        finally:
            os.close(fd)
        guard(len(content)==metadata.st_size,"PRIVATE_BUILD_LOG_SIZE_MISMATCH")
    except OSError:
        raise Stop("PRIVATE_BUILD_LOG_METADATA_UNAVAILABLE") from None
    print("R31_MINIMAL_DIAG_PRIVATE_BUILD_LOG=PRESENT_ROOT_0600")
    print("R31_MINIMAL_DIAG_PRIVATE_BUILD_LOG_CONTENT=NOT_DISCLOSED")
    print("R31_MINIMAL_DIAG_PRIVATE_BUILD_LOG_SIZE="+(
         "EMPTY" if not content else "NONEMPTY"))
    low=content.lower()
    classification=(
        "EMPTY_NO_BUILD_OUTPUT" if not content
        else "DOCKER_BUILD_FAILURE_MARKER" if any(x in low for x in
             (b"failed to solve",b"error: failed",b"failed to build",
              b"error: subprocess-exited-with-error",b"error: could not"))
        else "BUILD_OUTPUT_PRESENT_NO_CLASSIFIED_FAILURE")
    print("R31_MINIMAL_DIAG_PRIVATE_BUILD_LOG_CLASS="+classification)
    print("R31_MINIMAL_DIAG_LOG_NAME_COLLISION=WOULD_BLOCK_SAME_SHA_RERUN")
    # Presence does not establish whether Docker build was attempted/completed.
    print("R31_MINIMAL_DIAG_PREVIOUS_DOCKER_BUILD_ATTEMPT=UNDETERMINED")

def main(sha):
    guard(os.geteuid()==0,"READONLY_ROOT_METADATA_REQUIRED")
    source(sha)
    unchanged_original()
    image_tag()
    log_check()
    print("R31_MINIMAL_DIAG_DOCKER_WRITES=NONE")
    print("R31_MINIMAL_DIAG_LOG_WRITES=NONE")
    print("R31_MINIMAL_DIAG_REBUILD=NOT_PERFORMED")
    print("R31_MINIMAL_DIAG_APP_CUTOVER=NOT_PERFORMED")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--source-sha",required=True)
    opts=parser.parse_args()
    try:
        main(opts.source_sha)
        exitcode=0
    except Stop as exc:
        code=str(exc)
        print("STOP_R31_MINIMAL_DIAG="+(
            code if re.fullmatch(r"[A-Z0-9_]{3,110}",code)
            else "OPERATOR_REVIEW_REQUIRED"))
        exitcode=2
    except Exception:
        print("STOP_R31_MINIMAL_DIAG=UNEXPECTED_READONLY_METADATA_FAILURE")
        exitcode=2
    finally:
        print("FINANCIAL_APPLY=LOCKED")
        print("PRODUCTION_RELEASE=BLOCKED")
    raise SystemExit(exitcode)
