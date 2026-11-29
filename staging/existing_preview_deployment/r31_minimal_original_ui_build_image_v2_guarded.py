#!/usr/bin/env python3
"""R31 minimal original-UI Database Status — BUILD ONLY (V2 diagnostics).

Requires an existing AWS Lightsail host, exact clean SHA-pinned Git worktree,
original immutable login container still running, root-private rollback inspect
backup and an interactive owner authorization. This writes only a NEW local
Docker image + private build log. It NEVER starts/stops/replaces an application
container, changes Caddy/Firebase/DB roles, adds PostgreSQL mounts or connects DB.

No entire-repository Docker build context; only exact original-UI Dockerfile
COPY sources (18 original + 1 reviewed metadata module). No AWS credentials,
PostgreSQL password, .git or root backup ever enter the build context.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import shlex
import stat
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[2]
DOCKERFILE=ROOT/"staging/aws_login_v150/Dockerfile.r31_dbstatus_exact_original_ui_candidate"
PARITY=ROOT/"staging/existing_preview_deployment/test_r31_dbstatus_original_ui_source_parity.py"
BACKUP_ROOT=Path("/var/backups/sbi-r31-dbstatus-runtime")
ORIGINAL_IMAGE="sha256:f1b4c1376a4665de8eea49bb8c18283d743622549a3d4206ca445df32bb262f5"
LOGIN_FRAGMENT="sbi-login-workspace"
APPROVAL="AUTHORIZE_R31_MINIMAL_ORIGINAL_UI_IMAGE_BUILD_ONLY"
COPY_PREFIXES=("dashboard_source/","staging/aws_login_v150/","staging/railway_public/")
APP_SOURCE="staging/aws_login_v150/app.py"
NEW_MODULE="staging/aws_login_v150/r31_admin_database_status_readonly.py"

class Stop(Exception):
    pass

STAGE={"name":"PREFLIGHT"}
def mark_stage(value):
    # Fixed safe stage names only; never expose local paths, log lines or secrets.
    if value not in {
        "PREFLIGHT","SOURCE_PASS","OLD_RUNTIME_PASS","BACKUP_PASS",
        "TAG_AVAILABLE","OWNER_APPROVAL_PASS","CONTEXT_STARTED",
        "CONTEXT_COPIED","PRIVATE_LOG_CREATED","DOCKER_BUILD_RUNNING",
        "DOCKER_BUILD_RETURNED","IMAGE_INSPECT","COMPLETE"}:
        raise Stop("INVALID_BUILD_STAGE")
    STAGE["name"]=value
    print("R31_MINIMAL_V2_STAGE="+value,flush=True)

def print_private_log_category(path):
    # Classify only; do not display build output, paths or values.
    import re as _re
    import stat as _stat
    fd=None
    try:
        info=path.lstat()
        if not (_stat.S_ISREG(info.st_mode) and info.st_uid==0 and
                info.st_gid==0 and _stat.S_IMODE(info.st_mode)==0o600 and
                info.st_nlink==1 and 0<=info.st_size<=8*1024*1024):
            print("R31_MINIMAL_V2_PRIVATE_LOG=REVIEW_REQUIRED")
            return
        fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
        tail=b""
        while True:
            chunk=os.read(fd,1024*1024)
            if not chunk: break
            tail=(tail+chunk)[-128*1024:]
        low=tail.lower()
        categories={
            "DISK_SPACE":(b"no space left on device",b"disk quota exceeded"),
            "PIP_OR_NETWORK":(b"no matching distribution found",b"temporary failure in name resolution",b"could not find a version",b"failed to establish a new connection",b"read timed out"),
            "CONTEXT":(b"failed to calculate checksum",b"source file not found",b"not found: not found"),
            "BUILD_RUNTIME":(b"failed to solve",b"executor failed",b"error: failed",b"returned a non-zero code"),
            "CANCELLED":(b"context canceled",b"context cancelled",b"signal: killed"),
        }
        hits=[k for k,v in categories.items() if any(item in low for item in v)]
        print("R31_MINIMAL_V2_PRIVATE_LOG=ROOT_0600_PRESERVED_NOT_DISCLOSED")
        print("R31_MINIMAL_V2_FAILURE_CATEGORY="+(",".join(hits) if hits else "UNCLASSIFIED"))
    except OSError:
        print("R31_MINIMAL_V2_PRIVATE_LOG=NOT_READABLE_REVIEW_REQUIRED")
    finally:
        if fd is not None: os.close(fd)

def require(value, label):
    if not value:
        raise Stop(label)

def exec_read(*args, timeout=20):
    try:
        completed=subprocess.run(
            args,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
            timeout=timeout,check=False)
    except (OSError,subprocess.TimeoutExpired):
        raise Stop("LOCAL_METADATA_COMMAND_UNAVAILABLE") from None
    require(completed.returncode==0,"LOCAL_METADATA_COMMAND_FAILED")
    return completed.stdout.decode("utf-8","replace").strip()

def docker_inspect(kind, name):
    try:
        docs=json.loads(exec_read("/usr/bin/docker","inspect",
                                  "--type="+kind,name))
    except ValueError:
        raise Stop("DOCKER_INSPECT_INVALID_JSON") from None
    require(type(docs) is list and len(docs)==1
            and type(docs[0]) is dict,"DOCKER_INSPECT_UNEXPECTED_SHAPE")
    return docs[0]

def original_runtime():
    names=exec_read("/usr/bin/docker","ps","--format","{{.Names}}").splitlines()
    matched=[name for name in names if LOGIN_FRAGMENT in name]
    require(len(matched)==1,"ORIGINAL_LOGIN_NOT_UNIQUE_RUNNING")
    old=docker_inspect("container",matched[0])
    conf=old.get("Config") or {}
    host=old.get("HostConfig") or {}
    nets=(old.get("NetworkSettings") or {}).get("Networks") or {}
    mounts=old.get("Mounts") or []
    env=conf.get("Env") or []
    require(old.get("Name","").lstrip("/")==matched[0]
            and old.get("Image")==ORIGINAL_IMAGE
            and (old.get("State") or {}).get("Running") is True,
            "ORIGINAL_CONTAINER_IDENTITY_CHANGED")
    require(conf.get("User")=="10001:10001"
            and host.get("ReadonlyRootfs") is True
            and host.get("Privileged") is False
            and host.get("PortBindings") in ({},None)
            and (host.get("RestartPolicy") or {}).get("Name")=="unless-stopped",
            "ORIGINAL_CONTAINER_SECURITY_CHANGED")
    require(type(nets) is dict and len(nets)==1
            and type(mounts) is list and len(mounts)==2
            and type(env) is list and len(env)==11,
            "ORIGINAL_RUNTIME_PROFILE_CHANGED")
    require(type(host.get("Tmpfs")) is dict and len(host["Tmpfs"])==1,
            "ORIGINAL_TMPFS_PROFILE_CHANGED")
    aliases=next(iter(nets.values())).get("Aliases") or []
    require(LOGIN_FRAGMENT in aliases or matched[0]==LOGIN_FRAGMENT,
            "ORIGINAL_CADDY_SERVICE_ALIAS_MISSING")
    require(not any(m.get("Destination") in (
            "/var/run/postgresql","/run/secrets/r31-dbstatus.conninfo")
            for m in mounts),"ORIGINAL_DATABASE_STATUS_ALREADY_MOUNTED")
    require(docker_inspect("image",ORIGINAL_IMAGE).get("Id")==ORIGINAL_IMAGE,
            "ORIGINAL_ROLLBACK_IMAGE_NOT_PRESENT")
    return old.get("Id")

def private_rollback_backup():
    try:
        st=BACKUP_ROOT.lstat()
        require(stat.S_ISDIR(st.st_mode) and st.st_uid==0 and st.st_gid==0
                and stat.S_IMODE(st.st_mode)==0o700,
                "PRIVATE_BACKUP_ROOT_NOT_PROTECTED")
        generations=[d for d in BACKUP_ROOT.iterdir()
                     if d.name.startswith("before-dbstatus-")
                     and d.is_dir() and not d.is_symlink()]
        def valid(d):
            ds=d.lstat()
            if ds.st_uid!=0 or ds.st_gid!=0 or stat.S_IMODE(ds.st_mode)!=0o700:
                return False
            for name in ("original-container.inspect.json",
                         "original-image.inspect.json",
                         "original-network.inspect.json"):
                file=d/name
                fs=file.lstat()
                if not (stat.S_ISREG(fs.st_mode) and fs.st_uid==0
                        and fs.st_gid==0 and stat.S_IMODE(fs.st_mode)==0o600
                        and fs.st_nlink==1):
                    return False
            return True
        require(any(valid(d) for d in generations),
                "PRIVATE_ORIGINAL_RUNTIME_BACKUP_MISSING")
    except OSError:
        raise Stop("PRIVATE_ORIGINAL_RUNTIME_BACKUP_UNAVAILABLE") from None

def source_and_copylist(sha):
    require(re.fullmatch(r"[0-9a-f]{40}",sha) is not None,
            "PINNED_SHA_INVALID")
    require(exec_read("git","-C",str(ROOT),"rev-parse","HEAD")==sha,
            "SOURCE_HEAD_MISMATCH")
    require(not exec_read("git","-C",str(ROOT),"status","--porcelain"),
            "SOURCE_TREE_NOT_CLEAN")
    require(DOCKERFILE.is_file() and not DOCKERFILE.is_symlink(),
            "MINIMAL_DOCKERFILE_UNSAFE")
    require(PARITY.is_file() and not PARITY.is_symlink(),
            "EXACT_SOURCE_PARITY_CHECK_MISSING")
    test=subprocess.run([sys.executable,"-B",str(PARITY)],
                        stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                        timeout=30,check=False)
    require(test.returncode==0,"MINIMAL_ORIGINAL_UI_SOURCE_PARITY_FAILED")
    dockerfile=DOCKERFILE.read_text(encoding="utf-8")
    names=[]
    for line in dockerfile.splitlines():
        line=line.strip()
        if not line.startswith("COPY "):
            continue
        tokens=shlex.split(line)
        require(len(tokens)>=3 and tokens[0]=="COPY"
                and not tokens[1].startswith("--"),"DOCKER_COPY_SYNTAX_UNAPPROVED")
        for name in tokens[1:-1]:
            require(name.startswith(COPY_PREFIXES)
                    and not any(v in name for v in ("..","*","?","[","]","$","\\")),
                    "COPY_SOURCE_OUTSIDE_EXACT_ALLOWLIST")
            file=ROOT/name
            require(file.is_file() and not file.is_symlink(),
                    "COPY_SOURCE_MISSING_OR_SYMLINK")
            components=file.relative_to(ROOT).parts
            require(all(not ROOT.joinpath(*components[:i]).is_symlink()
                        for i in range(1,len(components))),
                    "COPY_SOURCE_PARENT_SYMLINK")
            names.append(name)
    require(len(names)==19 and len(set(names))==19,
            "COPY_FILE_COUNT_NOT_EXACT_ORIGINAL_PLUS_ONE")
    require(APP_SOURCE in names and NEW_MODULE in names,
            "APP_OR_METADATA_MODULE_NOT_INCLUDED")
    require("SBI_R31_DB_STATUS_ENABLED" not in dockerfile,
            "FEATURE_MUST_NOT_BE_ENABLED_IN_DOCKER_IMAGE")
    return dockerfile,names

def build(sha):
    require(os.geteuid()==0,"ROOT_OPERATOR_APPROVAL_REQUIRED")
    mark_stage("PREFLIGHT")
    dockerfile,names=source_and_copylist(sha)
    mark_stage("SOURCE_PASS")
    original_id=original_runtime()
    mark_stage("OLD_RUNTIME_PASS")
    private_rollback_backup()
    mark_stage("BACKUP_PASS")
    tag="sbi-r31-dbstatus-minimal:"+sha[:12]
    existing=subprocess.run(["/usr/bin/docker","image","inspect",tag],
                             stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                             timeout=15,check=False)
    require(existing.returncode!=0,"MINIMAL_IMAGE_TAG_ALREADY_EXISTS_STOP")
    mark_stage("TAG_AVAILABLE")
    print("R31_MINIMAL_IMAGE_BUILD_SOURCE=PASS_PINNED_CLEAN")
    print("R31_MINIMAL_ORIGINAL_UI_SOURCE_PARITY=PASS_18_ORIGINAL_PLUS_ONE_MODULE")
    print("R31_MINIMAL_ORIGINAL_LOGIN=PASS_UNCHANGED_RUNNING")
    print("R31_MINIMAL_PRIVATE_ROLLBACK_EVIDENCE=PASS_HOST_ROOT_ONLY")
    print("R31_MINIMAL_IMAGE_TAG=NEW_UNOCCUPIED")
    print("R31_MINIMAL_BUILD_CONTEXT=ONLY_19_ALLOWED_SOURCE_FILES")
    print("R31_MINIMAL_IMAGE_BUILD_CONTAINS_SECRETS=NO")
    print("R31_MINIMAL_EXISTING_DOCKER_IMAGES=NOT_DELETED_OR_RETAGGED")
    try:
        approval=input("Type "+APPROVAL+" to build image ONLY: ")
    except EOFError:
        raise Stop("BUILD_ONLY_OWNER_APPROVAL_MISSING") from None
    require(approval==APPROVAL,"BUILD_ONLY_OWNER_APPROVAL_MISSING")
    mark_stage("OWNER_APPROVAL_PASS")
    require(original_runtime()==original_id,
            "ORIGINAL_CONTAINER_CHANGED_AFTER_APPROVAL")
    require(subprocess.run(["/usr/bin/docker","image","inspect",tag],
            stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
            timeout=15,check=False).returncode!=0,
            "MINIMAL_IMAGE_TAG_CHANGED_AFTER_APPROVAL")
    log=BACKUP_ROOT/("minimal-image-build-"+sha[:12]+".log")
    require(not log.is_symlink(),"PRIVATE_LOG_SYMLINK_REFUSED")
    with tempfile.TemporaryDirectory(prefix="r31-original-ui-image-") as temporary:
        context=Path(temporary)
        mark_stage("CONTEXT_STARTED")
        (context/"Dockerfile").write_text(dockerfile,encoding="utf-8")
        (context/"Dockerfile").chmod(0o600)
        for source in names:
            dest=context/source
            dest.parent.mkdir(parents=True,exist_ok=True)
            with open(ROOT/source,"rb") as src,open(dest,"xb") as output:
                while True:
                    chunk=src.read(1024*1024)
                    if not chunk: break
                    output.write(chunk)
            dest.chmod(0o644)
        mark_stage("CONTEXT_COPIED")
        try:
            fd=os.open(log,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
        except FileExistsError:
            raise Stop("PRIVATE_BUILD_LOG_ALREADY_EXISTS_STOP") from None
        mark_stage("PRIVATE_LOG_CREATED")
        try:
            os.fchown(fd,0,0)
            os.fchmod(fd,0o600)
            with os.fdopen(fd,"wb") as buildlog:
                fd=-1
                try:
                    mark_stage("DOCKER_BUILD_RUNNING")
                    result=subprocess.run(
                        ["/usr/bin/docker","build",
                         "--file",str(context/"Dockerfile"),
                         "--build-arg","SBI_SOURCE_SHA="+sha,
                         "--tag",tag,str(context)],
                        stdout=buildlog,stderr=subprocess.STDOUT,
                        timeout=1200,check=False)
                except subprocess.TimeoutExpired:
                    raise Stop("MINIMAL_BUILD_TIMEOUT_PRIVATE_LOG") from None
                except OSError:
                    raise Stop("MINIMAL_DOCKER_BUILD_EXECUTION_FAILED") from None
                mark_stage("DOCKER_BUILD_RETURNED")
                print("R31_MINIMAL_V2_DOCKER_BUILD_EXIT_STATUS="+("ZERO" if result.returncode==0 else "NONZERO"))
                buildlog.flush()
                os.fsync(buildlog.fileno())
        finally:
            if fd>=0: os.close(fd)
        if result.returncode!=0:
            print_private_log_category(log)
            raise Stop("MINIMAL_BUILD_NONZERO_PRIVATE_LOG_PRESERVED")
    mark_stage("IMAGE_INSPECT")
    image=docker_inspect("image",tag)
    image_id=image.get("Id")
    config=image.get("Config") or {}
    labels=config.get("Labels") or {}
    env=config.get("Env") or []
    require(type(image_id) is str
            and re.fullmatch(r"sha256:[0-9a-f]{64}",image_id),
            "MINIMAL_IMAGE_DIGEST_UNVERIFIED")
    require(image_id not in (ORIGINAL_IMAGE,
         "sha256:6964528787a1ff669464e7e4a9d35f219238390dbee1d33d3cc5913e9a257555"),
            "NEW_MINIMAL_IMAGE_IDENTICAL_TO_PRIOR_IMAGE_UNEXPECTED")
    require(config.get("User")=="10001:10001"
            and config.get("WorkingDir")=="/app"
            and labels.get("org.opencontainers.image.revision")==sha
            and "SBI_SOURCE_SHA="+sha in env,
            "MINIMAL_IMAGE_RUNTIME_CONTRACT_NOT_VERIFIED")
    require(tag in (image.get("RepoTags") or []),
            "MINIMAL_IMAGE_TAG_NOT_PINNED")
    require(original_runtime()==original_id,
            "ORIGINAL_LOGIN_CHANGED_DURING_BUILD")
    mark_stage("COMPLETE")
    print("R31_MINIMAL_CANDIDATE_IMAGE_BUILD=PASS")
    print("R31_MINIMAL_CANDIDATE_IMAGE_ID="+image_id)
    print("R31_MINIMAL_CANDIDATE_SOURCE_REVISION=PASS_PINNED_40CHAR_SHA")
    print("R31_MINIMAL_CANDIDATE_NONROOT_USER=PASS_10001_10001")
    print("R31_MINIMAL_ORIGINAL_LOGIN=STILL_RUNNING_UNCHANGED")
    print("R31_MINIMAL_BUILD_LOG=ROOT_ONLY_0600")
    print("R31_MINIMAL_NEW_APP_CONTAINER=NOT_CREATED")
    print("R31_MINIMAL_POSTGRES_MOUNTS=NOT_ADDED")
    print("R31_MINIMAL_CADDY_FIREBASE=UNCHANGED")
    print("R31_MINIMAL_PERMANENT_CUTOVER=NOT_AUTHORIZED")
    return 0

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--source-sha",required=True)
    values=parser.parse_args()
    try:
        rc=build(values.source_sha)
    except Stop as e:
        key=str(e)
        print("STOP_R31_MINIMAL_IMAGE_BUILD="+(
            key if re.fullmatch(r"[A-Z0-9_]{3,110}",key)
            else "OPERATOR_REVIEW_REQUIRED"))
        rc=2
    except Exception as err:
        # Safely identify the failure class and current known stage; do not
        # print exception text, paths, Docker log output or credentials.
        types={"FileExistsError","FileNotFoundError","PermissionError",
               "TimeoutExpired","OSError","TypeError","ValueError",
               "IsADirectoryError","NotADirectoryError"}
        typename=type(err).__name__
        print("R31_MINIMAL_V2_EXCEPTION_CLASS="+(typename if typename in types else "OTHER"))
        print("STOP_R31_MINIMAL_IMAGE_BUILD=UNEXPECTED_AT_"+STAGE["name"])
        rc=2
    finally:
        print("FINANCIAL_APPLY=LOCKED")
        print("PRODUCTION_RELEASE=BLOCKED")
    raise SystemExit(rc)
