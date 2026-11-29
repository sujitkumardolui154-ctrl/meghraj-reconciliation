#!/usr/bin/env python3
"""R31 Stage 4: private failed minimal-image Docker build log phase review.

Read-only diagnostic ONLY. No Docker mutations, shell interpolation, SQL,
network calls, secret printing, deletion, image prune or build retry.
Classify recognized BuildKit/classic Docker phases and failure categories.
Labels and classifications are *not* proof of command exit status, provenance,
or successful image creation.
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
PREV_SHA="af47124d1b770eee6f1553cf30921ca6b86c1742"
TAG="sbi-r31-dbstatus-minimal:"+PREV_SHA[:12]
LOG_ROOT=Path("/var/backups/sbi-r31-dbstatus-runtime")
LOG=LOG_ROOT/("minimal-image-build-"+PREV_SHA[:12]+".log")
ORIGINAL_IMAGE="sha256:f1b4c1376a4665de8eea49bb8c18283d743622549a3d4206ca445df32bb262f5"
LOGIN_SUBSTRING="sbi-login-workspace"
MAX_SIZE=8*1024*1024

class Gate(Exception):
    pass

def check(verified, reason):
    if not verified:
        raise Gate(reason)

def call(*args):
    try:
        p=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                         timeout=20,check=False)
    except (OSError,subprocess.TimeoutExpired):
        raise Gate("SOURCE_OR_DOCKER_METADATA_UNAVAILABLE") from None
    return p.returncode,p.stdout.decode("utf-8","replace")

def source(sha):
    check(re.fullmatch(r"[0-9a-f]{40}",sha) is not None,
          "SOURCE_SHA_INVALID")
    r,h=call("git","-C",str(ROOT),"rev-parse","HEAD")
    check(r==0 and h.strip()==sha,"SOURCE_REVISION_MISMATCH")
    r,s=call("git","-C",str(ROOT),"status","--porcelain")
    check(r==0 and not s.strip(),"SOURCE_WORKTREE_CHANGED")
    print("R31_MINIMAL_LOG_PHASE_SOURCE=PASS_PINNED_CLEAN")

def inspect_old_login():
    r,out=call("/usr/bin/docker","ps","--format","{{.Names}}")
    check(r==0,"DOCKER_PS_UNAVAILABLE")
    names=[n for n in out.splitlines() if LOGIN_SUBSTRING in n]
    check(len(names)==1,"ORIGINAL_LOGIN_NOT_UNIQUE")
    r,out=call("/usr/bin/docker","inspect","--type=container",names[0])
    check(r==0,"ORIGINAL_LOGIN_INSPECT_FAILED")
    try:
        rows=json.loads(out)
    except ValueError:
        raise Gate("ORIGINAL_LOGIN_INSPECT_FORMAT_CHANGED") from None
    check(type(rows) is list and len(rows)==1 and type(rows[0]) is dict,
          "ORIGINAL_LOGIN_INSPECT_FORMAT_CHANGED")
    item=rows[0]
    cfg=item.get("Config") or {}
    hc=item.get("HostConfig") or {}
    check(item.get("Image")==ORIGINAL_IMAGE
          and item.get("Name","").lstrip("/")==names[0]
          and (item.get("State") or {}).get("Running") is True
          and cfg.get("User")=="10001:10001"
          and hc.get("ReadonlyRootfs") is True
          and hc.get("Privileged") is False,
          "ORIGINAL_LOGIN_ID_OR_SECURITY_CHANGED")
    print("R31_MINIMAL_LOG_PHASE_ORIGINAL_LOGIN=PASS_UNCHANGED_RUNNING")

def candidate_tag_absent():
    code,_=call("/usr/bin/docker","image","inspect",TAG)
    if code==0:
        print("R31_MINIMAL_LOG_PHASE_CANDIDATE_TAG=PRESENT_HALT")
        raise Gate("CANDIDATE_TAG_APPEARED_DO_NOT_REBUILD")
    print("R31_MINIMAL_LOG_PHASE_CANDIDATE_TAG=ABSENT")

def read_private():
    try:
        parent=LOG_ROOT.lstat()
        st=LOG.lstat()
        check(stat.S_ISDIR(parent.st_mode)
              and parent.st_uid==0 and parent.st_gid==0
              and stat.S_IMODE(parent.st_mode)==0o700,
              "LOG_PARENT_OWNER_OR_MODE_CHANGED")
        check(stat.S_ISREG(st.st_mode)
              and st.st_uid==0 and st.st_gid==0
              and stat.S_IMODE(st.st_mode)==0o600
              and st.st_nlink==1 and 0<st.st_size<=MAX_SIZE,
              "PRIVATE_LOG_OWNER_MODE_OR_SIZE_CHANGED")
        fd=os.open(LOG,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
        try:
            check(os.fstat(fd).st_ino==st.st_ino
                  and os.fstat(fd).st_dev==st.st_dev,
                  "PRIVATE_LOG_REPLACED")
            data=b""
            while len(data)<=MAX_SIZE:
                b=os.read(fd,min(1024*1024,MAX_SIZE+1-len(data)))
                if not b: break
                data+=b
        finally:
            os.close(fd)
        check(len(data)==st.st_size,"PRIVATE_LOG_CHANGED_DURING_READ")
    except OSError:
        raise Gate("PRIVATE_LOG_READ_UNAVAILABLE") from None
    print("R31_MINIMAL_LOG_PHASE_PRIVATE_LOG=PASS_ROOT_0600_READ_MEMORY_ONLY")
    print("R31_MINIMAL_LOG_PHASE_PRIVATE_LOG_CONTENT=NOT_DISCLOSED")
    return data.decode("utf-8","replace")

def phase_classification(s):
    low=s.lower()
    # No arbitrary file lines or fragments are printed.
    phase_patterns=(
        ("BUILD_DEFINITION",("load build definition from","transferring dockerfile")),
        ("BUILD_CONTEXT",("load build context","transferring context","sending build context")),
        ("BASE_IMAGE",("load metadata for docker.io","from python:3.12-slim","pulling from library")),
        ("DEPENDENCIES",("pip install","collecting flask","collecting psycopg")),
        ("COPY_SOURCES",("copy dashboard_source/","copy staging/aws_login_v150/")),
        ("EXPORT",("exporting to image","exporting layers","writing image sha256:","successfully built")),
        ("TAG",("naming to docker.io/library/","successfully tagged")),
    )
    phases=[name for name,needles in phase_patterns
            if any(term in low for term in needles)]
    for name in phases:
        print("R31_MINIMAL_LOG_PHASE_SEEN_"+name+"=YES")
    print("R31_MINIMAL_LOG_PHASE_RECOGNIZED="+str(len(phases)))
    tail=low[-64000:]
    # A *category*, not the full Docker error, to preserve credentials.
    fail_reasons=(
        ("HOST_DISK",("no space left on device","disk quota exceeded")),
        ("BUILD_CONTEXT_MISSING",("failed to calculate checksum","not found: not found","no such file or directory")),
        ("PIP_PACKAGE_NETWORK",("temporary failure in name resolution","name resolution","max retries exceeded","failed to establish a new connection")),
        ("PIP_PACKAGE_INSTALL",("could not find a version that satisfies","no matching distribution found","subprocess-exited-with-error","failed building wheel")),
        ("DOCKER_NETWORK",("failed to fetch","connection timed out","network is unreachable","tls handshake timeout")),
        ("DOCKER_DAEMON",("cannot connect to the docker daemon","permission denied while trying to connect")),
        ("PROCESS_KILLED",("signal: killed","exit code: 137","out of memory","oomkilled")),
        ("BUILD_SOLVE",("failed to solve","failed to build","error: failed")),
        ("BUILD_CANCELLED",("context canceled","context cancelled","build canceled","build cancelled")),
    )
    categories=[name for name,needles in fail_reasons
                if any(needle in tail for needle in needles)]
    for name in categories:
        print("R31_MINIMAL_LOG_PHASE_FAILURE_CATEGORY_"+name+"=PRESENT")
    print("R31_MINIMAL_LOG_PHASE_FAILURE_CATEGORIES="+(
        "NONE_RECOGNIZED" if not categories else str(len(categories))))
    # Terminal markers are useful but may be stale or forged.
    writing=re.findall(r"\bwriting image\s+(sha256:[0-9a-f]{64})\b",low)
    tagging=("naming to docker.io/library/"+TAG in low
             or "successfully tagged "+TAG in low)
    success_hint=bool(writing) and tagging
    print("R31_MINIMAL_LOG_PHASE_SUCCESS_MARKERS="+(
        "PRESENT_NOT_ATTESTED" if success_hint else "NOT_CORROBORATED"))
    print("R31_MINIMAL_LOG_PHASE_NEXT_ACTION="+(
        "SOURCE_BUILD_FAILURE_REVIEW_NO_RETRY" if categories else
        "UNCLASSIFIED_STOP_KEEP_PRIVATE_LOG"))
    print("R31_MINIMAL_LOG_PHASE_PREVIOUS_EXIT_CODE=NOT_CAPTURED")

def main(sha):
    check(os.geteuid()==0,"ROOT_READONLY_METADATA_REQUIRED")
    source(sha)
    inspect_old_login()
    candidate_tag_absent()
    data=read_private()
    phase_classification(data)
    print("R31_MINIMAL_LOG_PHASE_DOCKER_MODIFICATIONS=NONE")
    print("R31_MINIMAL_LOG_PHASE_LOG_MODIFICATIONS=NONE")
    print("R31_MINIMAL_LOG_PHASE_IMAGE_BUILD=NOT_PERFORMED")
    print("R31_MINIMAL_LOG_PHASE_PERMANENT_CUTOVER=NOT_PERFORMED")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--source-sha",required=True)
    args=p.parse_args()
    try:
        main(args.source_sha)
        status=0
    except Gate as e:
        error=str(e)
        print("STOP_R31_MINIMAL_LOG_PHASE="+(
            error if re.fullmatch(r"[A-Z_0-9]{3,110}",error)
            else "SECURITY_REVIEW_REQUIRED"))
        status=2
    except Exception:
        print("STOP_R31_MINIMAL_LOG_PHASE=UNEXPECTED_READONLY_REVIEW_REQUIRED")
        status=2
    finally:
        print("FINANCIAL_APPLY=LOCKED")
        print("PRODUCTION_RELEASE=BLOCKED")
    raise SystemExit(status)
