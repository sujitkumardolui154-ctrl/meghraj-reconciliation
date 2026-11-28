#!/usr/bin/env python3
"""R31 necessary central PostgreSQL source discovery, metadata only.

No databases/SQL/network connections or Docker changes are performed.
Never print Docker environment or data source URLs: they may contain secrets.
This check identifies whether the existing Lightsail login has even been
configured for central PostgreSQL access; it cannot prove access or data.
"""
from __future__ import annotations
import argparse
import json
import re
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
POLICY=ROOT/"staging/existing_preview_deployment/existing_preview_target_policy.json"
SQL=ROOT/"staging/existing_preview_deployment/r31_central_postgresql_catalog_readonly.sql"
EXPECTED_URL="https://sbi-preview.13-232-241-221.sslip.io/login"
LOGIN="sbi-login-workspace"
KNOWN_NON_CENTRAL=frozenset(("sbi-r3114-private-postgres",
                            "sbi-synthetic-postgres-38-31"))
PG_CLIENT_KEYS=frozenset(("PGHOST","PGDATABASE","PGSERVICE","DATABASE_URL",
                          "POSTGRES_URL","POSTGRES_URI","SQLALCHEMY_DATABASE_URI"))
class Blocked(Exception):
    pass

def insist(ok,why):
    if not ok: raise Blocked(why)

def run(args):
    try:
        r=subprocess.run(args,capture_output=True,check=False,timeout=15)
    except (OSError,subprocess.TimeoutExpired):
        raise Blocked("READONLY_METADATA_TOOL_UNAVAILABLE") from None
    # Raw stderr/stdout could contain private env/config. Never expose it.
    insist(r.returncode==0,"READONLY_METADATA_COMMAND_FAILED")
    return r.stdout

def check_source(sha):
    insist(re.fullmatch("[0-9a-f]{40}",sha) is not None,"SOURCE_SHA_INVALID")
    insist(run(["git","-C",str(ROOT),"rev-parse","HEAD"]).decode().strip()==sha,
           "SOURCE_SHA_MISMATCH")
    insist(not run(["git","-C",str(ROOT),"status","--porcelain"]).strip(),
           "SOURCE_DIRTY")
    try:
        p=json.loads(POLICY.read_text("utf-8"))
        sql=SQL.read_text("utf-8")
    except (OSError,ValueError,UnicodeError):
        raise Blocked("REVIEW_SOURCES_UNAVAILABLE") from None
    insist(
        p.get("user_required_url")==EXPECTED_URL
        and p.get("financial_apply")=="LOCKED"
        and p.get("production_release")=="BLOCKED"
        and p.get("actual_deployment_performed") is False,
        "APP_TARGET_OR_LOCK_CHANGED",
    )
    insist(
        "BEGIN TRANSACTION READ ONLY;" in sql
        and "ROLLBACK;" in sql
        and "sbi_reconciliation_main" in sql
        and "sbi_pr129_report_login" in sql
        and "pg_catalog.pg_class" in sql
        and "R31_CENTRAL_PG_REAL_HTTPS_TENANT_ACCESS=NOT_TESTED" in sql,
        "CENTRAL_CATALOG_SOURCE_SCOPE_CHANGED",
    )

def parse_containers(blob):
    result=[]
    for line in blob.decode("utf-8","replace").splitlines():
        parts=line.split("|",1)
        insist(len(parts)==2,"DOCKER_PS_FORMAT_UNEXPECTED")
        name,img=(s.strip() for s in parts)
        insist(bool(name) and bool(img),"DOCKER_PS_FORMAT_UNEXPECTED")
        result.append((name,img))
    return result

def inventory(containers,env):
    if type(env) is not list:
        raise Blocked("CONTAINER_ENV_METADATA_INVALID")
    names=[]
    for item in env:
        insist(type(item) is str and "=" in item,
               "CONTAINER_ENV_METADATA_INVALID")
        names.append(item.partition("=")[0])
    # No values, endpoints, credentials, IDs, paths or env names printed.
    hints=PG_CLIENT_KEYS.intersection(names)
    pg=[name for name,image in containers
        if "postgres" in image.casefold() and name not in KNOWN_NON_CENTRAL]
    return (
        "PRESENT_UNVERIFIED" if hints else "ABSENT_IN_CURRENT_LOGIN",
        len(pg),
    )

def main(sha):
    print("=== R31 PERMANENT CENTRAL POSTGRESQL SOURCE DISCOVERY — READONLY ===")
    check_source(sha)
    print("R31_PG_SOURCE_PINNED_AND_LOCKS=PASS")
    containers=parse_containers(run([
        "sudo","-n","docker","ps","--format","{{.Names}}|{{.Image}}"
    ]))
    matches=[name for name,img in containers if LOGIN in name]
    insist(len(matches)==1,"EXISTING_LOGIN_NOT_FOUND_OR_AMBIGUOUS")
    try:
        raw=run(["sudo","-n","docker","container","inspect",matches[0]])
        objects=json.loads(raw)
    except (UnicodeError,ValueError):
        raise Blocked("DOCKER_INSPECT_INVALID") from None
    insist(type(objects) is list and len(objects)==1
           and type(objects[0]) is dict,"DOCKER_INSPECT_INVALID")
    login=objects[0]
    insist(login.get("State",{}).get("Running") is True,
           "EXISTING_LOGIN_NOT_RUNNING")
    hints,count=inventory(containers, (login.get("Config") or {}).get("Env"))
    print("R31_PG_SOURCE_LOGIN_CLIENT_METADATA="+hints)
    print("R31_PG_SOURCE_LOCAL_NON_QA_POSTGRES_IMAGE_COUNT="+str(count))
    # A local PG image is not an approved main DB, and an external RDS service
    # would not be discovered by docker ps. Neither observation is proof.
    print("R31_PG_SOURCE_MAIN_DATABASE_LOCATION=NOT_VERIFIED")
    print("R31_PG_SOURCE_AUTHORIZED_REPORT_ROLE_SESSION=NOT_TESTED")
    print("R31_PG_SOURCE_MAIN_FINANCIAL_SCHEMA=NOT_TESTED")
    print("R31_PG_SOURCE_EMPLOYEE_OWNER_RLS=NOT_TESTED")
    print("R31_PG_SOURCE_SQL_CATALOG_PROBE=PREPARED_SEPARATE_APPROVED_SESSION_ONLY")
    print("R31_PG_SOURCE_DATA_MIGRATION=NONE")
    print("R31_PG_SOURCE_AWS_DEPLOYMENT=NOT_PERFORMED")
    return 0

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--source-sha",required=True)
    args=p.parse_args()
    try:
        exitcode=main(args.source_sha)
    except Blocked as ex:
        code=str(ex)
        print("STOP=R31_PG_SOURCE_"+(code if re.fullmatch("[A-Z0-9_]{3,90}",code)
              else "UNEXPECTED_REFUSAL"))
        exitcode=2
    except (OSError,TypeError,ValueError,UnicodeError,KeyError):
        print("STOP=R31_PG_SOURCE_READONLY_METADATA_INVALID")
        exitcode=2
    finally:
        print("R31_PG_SOURCE_FINANCIAL_APPLY=LOCKED")
        print("R31_PG_SOURCE_PRODUCTION_RELEASE=BLOCKED")
    raise SystemExit(exitcode)
