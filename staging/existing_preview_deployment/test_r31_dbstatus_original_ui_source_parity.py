#!/usr/bin/env python3
"""R31 minimal original-AWS-login UI: exact source parity, OFFLINE ONLY.

No requests, SQL, Docker, credentials, network calls or writes.
The source branch is rooted at the immutable LIVE original AWS image source
revision, with only (1) one default-OFF blueprint hook in app.py,
(2) one reviewed status module and (3) a new Dockerfile that uses the
unchanged original 18 COPY sources and the new module.
"""
from __future__ import annotations

from pathlib import Path
import re
import shlex
import subprocess

ROOT=Path(__file__).resolve().parents[2]
BASE="0d60f11f4ababea3b4d39f784dcb4949ac050ead"
BASE_DOCKER="staging/aws_login_v150/Dockerfile"
NEW_DOCKER="staging/aws_login_v150/Dockerfile.r31_dbstatus_exact_original_ui_candidate"
APP="staging/aws_login_v150/app.py"
STATUS="staging/aws_login_v150/r31_admin_database_status_readonly.py"
APP_HOOK='''# R31 Database Status: the ONLY new AWS route, disabled by default.
# The original dashboard, Firebase login, Control Tower and personal workspace
# remain identical to the already-running source revision 0d60f11f4aba.
if os.environ.get("SBI_R31_DB_STATUS_ENABLED") == "admin-readonly-metadata-v1":
    if any(os.environ.get(name) is not None for name in (
        "SBI_R31_PRIVATE_STAGING_ENABLED",
        "SBI_R31_11_3_RUNTIME_ENABLED",
        "SBI_R31_11_4_RUNTIME_ENABLED",
        "SBI_R31_INPLACE_RLS_ENABLED",
        "SBI_R31_PAYMENT_SOURCE_READONLY_ENABLED",
    )):
        raise RuntimeError("R31_DB_STATUS_UNAPPROVED_MULTIFEATURE_FLAGS")
    from r31_admin_database_status_readonly import db_status_readonly
    app.register_blueprint(db_status_readonly)

'''
HEADER='''# R31: immutable status-only extension of ORIGINAL LIVE AWS login source.
# All original 18 copied files are unchanged EXCEPT app.py's one flag-gated blueprint.
# This image contains no Finance Apply writer, invoice generators or private QA routes.
# No deployment permission is implied by this source-only Dockerfile.
'''
ORIGINAL_RUN='RUN python -m pip install --no-cache-dir -r /tmp/requirements.txt'
NEW_RUN=ORIGINAL_RUN+' && \\'+'''\n    python -m pip install --no-cache-dir 'psycopg[binary]>=3.2,<4' '''
NEW_RUN=NEW_RUN.rstrip()
ORIGINAL_COPY="COPY staging/aws_login_v150/app.py /app/app.py"
NEW_COPY=ORIGINAL_COPY+'''
# ONLY one new source module; do not copy unrelated reconciliation routes.
COPY staging/aws_login_v150/r31_admin_database_status_readonly.py /app/r31_admin_database_status_readonly.py'''
ORIGINAL_USER="USER 10001:10001"
NEW_USER='''# Empty private secret mount directory, with no credential data in image.
RUN install -d -o root -g root -m 0755 /run/secrets
USER 10001:10001'''

def cmd(*args):
    return subprocess.check_output(("git","-C",str(ROOT),*args),
                                   stderr=subprocess.DEVNULL).decode()

def original(path):
    return cmd("show",BASE+":"+path)

def copyfiles(source):
    files=[]
    for line in source.splitlines():
        if not line.startswith("COPY "):
            continue
        tokens=shlex.split(line)
        assert len(tokens)>=3 and tokens[0]=="COPY"
        files+=tokens[1:-1]
    return files

def test_source():
    assert cmd("cat-file","-t",BASE).strip()=="commit"
    old_docker=original(BASE_DOCKER)
    new_docker=(ROOT/NEW_DOCKER).read_text(encoding="utf-8")
    assert new_docker.startswith(HEADER)
    stripped=new_docker.removeprefix(HEADER)
    assert stripped.count(NEW_RUN)==1
    stripped=stripped.replace(NEW_RUN,ORIGINAL_RUN,1)
    assert stripped.count(NEW_COPY)==1
    stripped=stripped.replace(NEW_COPY,ORIGINAL_COPY,1)
    assert stripped.count(NEW_USER)==1
    stripped=stripped.replace(NEW_USER,ORIGINAL_USER,1)
    assert stripped==old_docker, "New Dockerfile changes more than approved three additions"
    old_list=copyfiles(old_docker)
    new_list=copyfiles(new_docker)
    assert len(old_list)==18 and len(new_list)==19
    assert len(set(old_list))==18 and len(set(new_list))==19
    assert set(new_list)==set(old_list)|{STATUS}
    changed=[]
    for path in old_list:
        old_oid=cmd("rev-parse",BASE+":"+path).strip()
        new_oid=cmd("hash-object",path).strip()
        if old_oid!=new_oid: changed.append(path)
    assert changed==[APP], "An original packaged AWS source changed unexpectedly: "+str(changed)
    old_app=original(APP)
    new_app=(ROOT/APP).read_text(encoding="utf-8")
    assert new_app.count(APP_HOOK)==1
    assert new_app.replace(APP_HOOK,"")==old_app, "Original app modified beyond one flag-guarded route"
    assert cmd("hash-object",STATUS).strip()=="9fa41bd90aad752cdb425b275da5ab3da0325dea"
    print("R31_MINIMAL_ORIGINAL_APP_PACKAGED_FILES=18_EXACT_SOURCE_IDS")
    print("R31_MINIMAL_UI_ASSETS=ALL_ORIGINAL_BLOBS_UNCHANGED")
    print("R31_MINIMAL_ONLY_CHANGED_ORIGINAL_MODULE=APP_PY_ONE_FLAGGED_HOOK")
    print("R31_MINIMAL_NEW_MODULE=EXACT_REVIEWED_ADMIN_READONLY_CATALOG")
    print("R31_MINIMAL_DOCKERFILE_DIFF=ONLY_PSYCOPG_STATUS_COPY_MOUNTPOINT")
    print("R31_MINIMAL_DB_STATUS_FLAG=DEFAULT_OFF")
    print("R31_MINIMAL_DOCKER_BUILD=NOT_PERFORMED")
    print("R31_MINIMAL_AWS_DEPLOYMENT=NOT_PERFORMED")
    print("FINANCIAL_APPLY=LOCKED")
    print("PRODUCTION_RELEASE=BLOCKED")

if __name__=="__main__":
    test_source()
