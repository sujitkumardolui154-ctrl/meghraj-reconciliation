#!/usr/bin/env python3
"""R31 Stage 4: read-only private Docker build-log provenance corroboration.

Never echo private build log contents, env values, secret strings, Docker inspect
JSON, paths of original mounts, or Firebase configurations. Does not create,
stop, run, build, retag, or remove a Docker image/container.

A successful result is local corroboration, NOT a cryptographic attestation
or release/cutover approval. Do not repeat historical/financial QA.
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
SOURCE_BUILD_SHA="5668d2f652c5e7ecc143604c44814f7122a852bf"
TAG="sbi-r31-dbstatus-permanent:"+SOURCE_BUILD_SHA[:12]
EXPECTED_IMAGE_ID="sha256:6964528787a1ff669464e7e4a9d35f219238390dbee1d33d3cc5913e9a257555"
BACKUP_ROOT=Path("/var/backups/sbi-r31-dbstatus-runtime")
LOG=BACKUP_ROOT/("status-image-build-"+SOURCE_BUILD_SHA[:12]+".log")
ORIGINAL_IMAGE="sha256:f1b4c1376a4665de8eea49bb8c18283d743622549a3d4206ca445df32bb262f5"
SERVICE="sbi-login-workspace"

class Stop(Exception): pass

def guard(condition, code):
    if not condition:
        raise Stop(code)

def run(*args):
    try:
        p=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                         timeout=15,check=False)
    except (OSError, subprocess.TimeoutExpired):
        raise Stop("SOURCE_OR_DOCKER_METADATA_UNAVAILABLE") from None
    guard(p.returncode==0,"SOURCE_OR_DOCKER_METADATA_COMMAND_FAILED")
    return p.stdout.decode("utf-8","replace")

def verify_source(sha):
    guard(re.fullmatch(r"[0-9a-f]{40}",sha) is not None,"SOURCE_SHA_INVALID")
    guard(run("git","-C",str(ROOT),"rev-parse","HEAD").strip()==sha,
          "SOURCE_REVISION_MISMATCH")
    guard(not run("git","-C",str(ROOT),"status","--porcelain").strip(),
          "SOURCE_TREE_CHANGED")
    print("R31_STAGE4_LOG_REVIEW_SOURCE=PASS_PINNED_CLEAN")

def docker_inspect(kind, name):
    try:
        raw=json.loads(run("/usr/bin/docker","inspect","--type="+kind,name))
    except (TypeError,ValueError):
        raise Stop("DOCKER_INSPECT_FORMAT_INVALID") from None
    guard(type(raw) is list and len(raw)==1 and type(raw[0]) is dict,
          "DOCKER_INSPECT_FORMAT_INVALID")
    return raw[0]

def verify_old_login():
    names=run("/usr/bin/docker","ps","--format","{{.Names}}").splitlines()
    selected=[name for name in names if SERVICE in name]
    guard(len(selected)==1,"ORIGINAL_LOGIN_AMBIGUOUS_OR_ABSENT")
    old=docker_inspect("container",selected[0])
    config=old.get("Config") or {}
    host=old.get("HostConfig") or {}
    guard(old.get("Name","").lstrip("/")==selected[0]
          and old.get("Image")==ORIGINAL_IMAGE
          and (old.get("State") or {}).get("Running") is True,
          "ORIGINAL_LOGIN_CHANGED")
    guard(config.get("User")=="10001:10001"
          and host.get("ReadonlyRootfs") is True
          and host.get("Privileged") is False
          and host.get("PortBindings") in (None,{}),
          "ORIGINAL_SECURITY_RUNTIME_CHANGED")
    print("R31_STAGE4_ORIGINAL_LOGIN=PASS_UNCHANGED_RUNNING")

def verify_candidate():
    img=docker_inspect("image",TAG)
    config=img.get("Config") or {}
    labels=config.get("Labels") or {}
    env=config.get("Env") or []
    guard(img.get("Id")==EXPECTED_IMAGE_ID,
          "EXISTING_CANDIDATE_IMAGE_ID_CHANGED")
    guard(type(labels) is dict and
          labels.get("org.opencontainers.image.revision")==SOURCE_BUILD_SHA,
          "EXISTING_CANDIDATE_SOURCE_LABEL_CHANGED")
    guard(config.get("User")=="10001:10001"
          and config.get("WorkingDir")=="/app",
          "EXISTING_CANDIDATE_RUNTIME_CHANGED")
    guard(type(env) is list and
          "SBI_SOURCE_SHA="+SOURCE_BUILD_SHA in env,
          "EXISTING_CANDIDATE_SOURCE_ENV_CHANGED")
    guard(TAG in (img.get("RepoTags") or []),
          "EXISTING_CANDIDATE_TAG_CHANGED")
    print("R31_STAGE4_CANDIDATE_IMAGE_ID=PASS_UNCHANGED_REPORTED_DIGEST")
    print("R31_STAGE4_CANDIDATE_IMAGE_SOURCE=PASS_PINNED_BUILD_SHA")
    return EXPECTED_IMAGE_ID

def safe_log_read():
    try:
        directory=BACKUP_ROOT.lstat()
        st=LOG.lstat()
    except OSError:
        raise Stop("PRIVATE_BUILD_LOG_MISSING") from None
    guard(stat.S_ISDIR(directory.st_mode)
          and directory.st_uid==0 and directory.st_gid==0
          and stat.S_IMODE(directory.st_mode)==0o700,
          "PRIVATE_LOG_DIRECTORY_UNSAFE")
    guard(stat.S_ISREG(st.st_mode)
          and st.st_uid==0 and st.st_gid==0
          and stat.S_IMODE(st.st_mode)==0o600
          and st.st_nlink==1 and 1<=st.st_size<=4*1024*1024,
          "PRIVATE_BUILD_LOG_OWNER_MODE_OR_SIZE_UNSAFE")
    flags=os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC
    try:
        fd=os.open(LOG,flags)
        try:
            current=os.fstat(fd)
            guard(stat.S_ISREG(current.st_mode) and current.st_dev==st.st_dev
                  and current.st_ino==st.st_ino and current.st_size==st.st_size,
                  "PRIVATE_BUILD_LOG_CHANGED_DURING_READ")
            payload=os.read(fd,4*1024*1024+1)
        finally:
            os.close(fd)
    except OSError:
        raise Stop("PRIVATE_BUILD_LOG_NOT_READABLE") from None
    guard(0<len(payload)<=4*1024*1024,
          "PRIVATE_BUILD_LOG_TOO_LARGE")
    print("R31_STAGE4_PRIVATE_BUILD_LOG=PASS_ROOT_ONLY_READ_IN_MEMORY")
    print("R31_STAGE4_PRIVATE_BUILD_LOG_CONTENT=NOT_DISCLOSED")
    return payload.decode("utf-8","replace")

def evaluate(log, image_id):
    # BuildKit: "#NN writing image sha256:... done"
    # Legacy builder: "Successfully built <12-or-64 hex>".
    # Only compare exact embedded image identifiers, never echo log excerpts.
    exact_writing=re.findall(
        r"\bwriting image\s+(sha256:[a-f0-9]{64})\b",log,re.I)
    legacy=re.findall(r"\bSuccessfully built\s+([a-f0-9]{12,64})\b",log,re.I)
    digest=image_id.removeprefix("sha256:")
    buildkit_ok=bool(exact_writing) and set(x.lower() for x in exact_writing)=={image_id}
    classic_ok=bool(legacy) and all(digest.startswith(x.lower()) for x in legacy)
    image_ok=(buildkit_ok or classic_ok)
    escaped=re.escape(TAG)
    buildkit_tag=bool(re.search(
        r"\bnaming to\s+(?:docker\.io/library/)?"+escaped+r"(?:\s|$)",
        log,re.I|re.M))
    legacy_tag=bool(re.search(
        r"\bSuccessfully tagged\s+(?:docker\.io/library/)?"+escaped+r"(?:\s|$)",
        log,re.I|re.M))
    tag_ok=buildkit_tag or legacy_tag
    if image_ok:
        print("R31_STAGE4_PRIVATE_LOG_IMAGE_DIGEST=PASS_MATCHES_CANDIDATE")
    else:
        print("R31_STAGE4_PRIVATE_LOG_IMAGE_DIGEST=NOT_CORROBORATED")
    if tag_ok:
        print("R31_STAGE4_PRIVATE_LOG_IMAGE_TAG=PASS_MATCHES_CANDIDATE")
    else:
        print("R31_STAGE4_PRIVATE_LOG_IMAGE_TAG=NOT_CORROBORATED")
    guard(image_ok and tag_ok,"BUILD_LOG_PROVENANCE_NOT_CORROBORATED")
    print("R31_STAGE4_IMAGE_LOCAL_BUILD_RECORD=CORROBORATED_NOT_ATTESTED")
    print("R31_STAGE4_IMAGE_RELEASE_APPROVAL=STILL_REQUIRED")
    print("R31_STAGE4_RUNTIME_PARITY_ROLLBACK=STILL_REQUIRED")

def main(sha):
    guard(os.geteuid()==0,"ROOT_READONLY_METADATA_REQUIRED")
    verify_source(sha)
    verify_old_login()
    image_id=verify_candidate()
    log=safe_log_read()
    evaluate(log,image_id)
    print("R31_STAGE4_DOCKER_MODIFICATIONS=NONE")
    print("R31_STAGE4_CANDIDATE_REBUILD=NOT_PERFORMED")
    print("R31_STAGE4_PERMANENT_CUTOVER=NOT_PERFORMED")
    return 0

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--source-sha",required=True)
    args=parser.parse_args()
    try:
        code=main(args.source_sha)
    except Stop as exc:
        reason=str(exc)
        print("STOP_R31_STAGE4_LOG_REVIEW="+(
            reason if re.fullmatch(r"[A-Z0-9_]{3,110}",reason)
            else "OPERATOR_REVIEW_REQUIRED"))
        code=2
    except Exception:
        print("STOP_R31_STAGE4_LOG_REVIEW=UNEXPECTED_REVIEW_REQUIRED")
        code=2
    finally:
        print("FINANCIAL_APPLY=LOCKED")
        print("PRODUCTION_RELEASE=BLOCKED")
    raise SystemExit(code)
