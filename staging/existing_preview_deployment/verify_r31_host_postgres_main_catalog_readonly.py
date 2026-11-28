#!/usr/bin/env python3
"""R31 host PostgreSQL16 central-main catalog status — SAFE READ-ONLY.

Prior operator evidence placed the CENTRAL PostgreSQL 16 main cluster on
this Lightsail host via /var/run/postgresql, NOT in a Docker PG container.
No password or existing app settings are read. No database, table or payment
rows are read. No role, network, Caddy or container modifications are made.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import subprocess

ROOT=Path(__file__).resolve().parents[2]
POLICY=ROOT/"staging/existing_preview_deployment/existing_preview_target_policy.json"
EXPECTED_URL="https://sbi-preview.13-232-241-221.sslip.io/login"
DB="sbi_reconciliation_main"
REPORT_ROLE="sbi_pr129_report_login"

# This query is fixed, not constructed from web/client/environment input.
# psql runs as existing host postgres on an exact local Unix socket and
# starts a READ ONLY transaction. pg_catalog ONLY; never SELECT finance rows.
CATALOG_SQL=r"""
BEGIN READ ONLY;
SET LOCAL statement_timeout = '8s';
SET LOCAL lock_timeout = '2s';
WITH expected_relations AS (
    SELECT c.oid,c.relname,c.relrowsecurity,c.relforcerowsecurity
    FROM pg_catalog.pg_class c
    JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
    WHERE c.relname IN ('invoice_financial_summary','payment_financial_summary')
      AND c.relkind IN ('r','p','v','m')
      AND n.nspname NOT IN ('pg_catalog','information_schema')
      AND n.nspname NOT LIKE 'pg_toast%'
      AND n.nspname NOT LIKE 'pg_temp_%'
), report_role AS (
    SELECT oid,rolcanlogin,rolsuper,rolbypassrls,rolcreaterole,rolcreatedb
    FROM pg_catalog.pg_roles
    WHERE rolname='sbi_pr129_report_login'
)
SELECT pg_catalog.json_build_object(
    'db_readonly_identity',
        current_database()='sbi_reconciliation_main'
        AND session_user='postgres'
        AND current_user='postgres'
        AND current_setting('transaction_read_only')='on',
    'pg16',
        current_setting('server_version_num')::integer BETWEEN 160000 AND 169999,
    'restricted_report_roles',
        (SELECT COUNT(*) FROM report_role
         WHERE rolcanlogin AND NOT rolsuper AND NOT rolbypassrls
           AND NOT rolcreaterole AND NOT rolcreatedb),
    'report_memberships',
        (SELECT COUNT(*) FROM pg_catalog.pg_auth_members m
         JOIN pg_catalog.pg_roles r ON r.oid=m.member
         JOIN pg_catalog.pg_roles granted ON granted.oid=m.roleid
         WHERE r.rolname='sbi_pr129_report_login'
           AND granted.rolname='sbi_report_reader'),
    'expected_summary_objects',
        (SELECT COUNT(*) FROM expected_relations),
    'summary_objects_selectable',
        (SELECT COUNT(*) FROM expected_relations rel CROSS JOIN report_role r
         WHERE pg_catalog.has_table_privilege(r.oid,rel.oid,'SELECT')),
    'summary_objects_with_write_grants',
        (SELECT COUNT(*) FROM expected_relations rel CROSS JOIN report_role r
         WHERE pg_catalog.has_table_privilege(r.oid,rel.oid,'INSERT')
            OR pg_catalog.has_table_privilege(r.oid,rel.oid,'UPDATE')
            OR pg_catalog.has_table_privilege(r.oid,rel.oid,'DELETE')
            OR pg_catalog.has_table_privilege(r.oid,rel.oid,'TRUNCATE')),
    'summary_objects_rls_flags',
        (SELECT COUNT(*) FROM expected_relations
         WHERE relrowsecurity AND relforcerowsecurity),
    'owner_column_names',
        (SELECT COUNT(*) FROM expected_relations rel
         JOIN pg_catalog.pg_attribute a ON a.attrelid=rel.oid
         WHERE a.attnum>0 AND NOT a.attisdropped
           AND a.attname IN ('owner_uid','tenant_id','organization_id',
                              'organisation_id'))
)::text;
ROLLBACK;
"""

class Blocked(Exception): pass

def insist(ok,code):
    if not ok: raise Blocked(code)

def safe_run(args,timeout=15):
    try:
        p=subprocess.run(args,capture_output=True,check=False,timeout=timeout)
    except (OSError,subprocess.TimeoutExpired):
        raise Blocked("LOCAL_READONLY_COMMAND_UNAVAILABLE") from None
    # Deliberately do not echo stdout/stderr on errors; avoid data leakage.
    insist(p.returncode==0,"LOCAL_READONLY_COMMAND_FAILED")
    return p.stdout

def check_source(sha):
    insist(re.fullmatch("[0-9a-f]{40}",sha) is not None,"SOURCE_SHA_INVALID")
    head=safe_run(["git","-C",str(ROOT),"rev-parse","HEAD"]).decode().strip()
    insist(head==sha,"SOURCE_SHA_MISMATCH")
    insist(not safe_run(["git","-C",str(ROOT),"status","--porcelain"]).strip(),
           "SOURCE_DIRTY")
    try:
        policy=json.loads(POLICY.read_text("utf-8"))
    except (OSError,ValueError):
        raise Blocked("EXISTING_TARGET_POLICY_UNAVAILABLE") from None
    insist(policy.get("user_required_url")==EXPECTED_URL
           and policy.get("financial_apply")=="LOCKED"
           and policy.get("production_release")=="BLOCKED"
           and policy.get("actual_deployment_performed") is False,
           "SOURCE_TARGET_OR_FINANCE_LOCK_CHANGED")

def pg_cluster_status(raw):
    try: lines=raw.decode("utf-8","strict").splitlines()
    except UnicodeError: raise Blocked("PG_CLUSTER_OUTPUT_INVALID") from None
    matches=[]
    for line in lines:
        words=line.strip().split()
        if len(words)>=4 and words[0]=="16" and words[1]=="main":
            matches.append(words)
    insist(len(matches)==1,"HOST_PG16_MAIN_CLUSTER_NOT_FOUND")
    version,name,port,status=matches[0][:4]
    insist(port=="5432" and status=="online",
           "HOST_PG16_MAIN_CLUSTER_NOT_ONLINE")
    return True

def validate_catalog(obj):
    insist(type(obj) is dict and set(obj)=={
        "db_readonly_identity","pg16","restricted_report_roles",
        "report_memberships","expected_summary_objects",
        "summary_objects_selectable","summary_objects_with_write_grants",
        "summary_objects_rls_flags","owner_column_names"
    },"CATALOG_METADATA_INVALID")
    insist(obj["db_readonly_identity"] is True and obj["pg16"] is True,
           "WRONG_HOST_POSTGRES_DATABASE_OR_SESSION")
    for key in (
        "restricted_report_roles","report_memberships",
        "expected_summary_objects","summary_objects_selectable",
        "summary_objects_with_write_grants","summary_objects_rls_flags",
        "owner_column_names"
    ):
        insist(type(obj[key]) is int and 0<=obj[key]<=50,
               "CATALOG_COUNT_INVALID")
    insist(obj["summary_objects_with_write_grants"]==0,
           "REPORT_LOGIN_WRITE_GRANTS_DETECTED")
    return obj

def host_catalog():
    pg_cluster_status(safe_run(["pg_lsclusters","-h"]))
    print("R31_HOST_PG16_MAIN=PASS_ONLINE_PORT_5432",flush=True)
    raw=safe_run([
       "sudo","-n","-u","postgres",
       "psql","-X","-qAt","-v","ON_ERROR_STOP=1",
       "-h","/var/run/postgresql","-p","5432",
       "-U","postgres","-d",DB,"-c",CATALOG_SQL
    ],timeout=18)
    # -qAt emits the single json_build_object response, not row data.
    lines=[x.strip() for x in raw.decode("utf-8","replace").splitlines()
           if x.strip()]
    insist(len(lines)==1 and len(lines[0])<3000,
           "CATALOG_RESPONSE_FORMAT_INVALID")
    try: obj=json.loads(lines[0])
    except ValueError: raise Blocked("CATALOG_JSON_INVALID") from None
    return validate_catalog(obj)

def main(sha):
    print("=== R31 HOST PG16 CENTRAL MAIN CATALOG READONLY VERIFICATION ===")
    check_source(sha)
    print("R31_HOST_CATALOG_SOURCE_AND_FINANCE_LOCKS=PASS_PINNED")
    info=host_catalog()
    print("R31_HOST_CENTRAL_MAIN_DB=PASS_CORRECT_DB_READONLY_TRANSACTION")
    print("R31_HOST_REPORT_RESTRICTED_LOGIN="+(
        "PASS" if info["restricted_report_roles"]==1 else "NOT_VERIFIED_OR_CHANGED"))
    print("R31_HOST_REPORT_READER_MEMBERSHIP="+(
        "PRESENT" if info["report_memberships"]>=1 else "MISSING_OR_CHANGED"))
    print("R31_HOST_FINANCE_SUMMARY_OBJECTS_FOUND="+str(info["expected_summary_objects"]))
    print("R31_HOST_FINANCE_SUMMARY_OBJECTS_SELECTABLE="+str(info["summary_objects_selectable"]))
    print("R31_HOST_FINANCE_SUMMARY_WRITE_GRANTS=ZERO")
    print("R31_HOST_FINANCE_SUMMARY_RLS_FLAGS_COUNT="+str(info["summary_objects_rls_flags"]))
    print("R31_HOST_FINANCE_SUMMARY_OWNER_COLUMN_NAMES_COUNT="+str(info["owner_column_names"]))
    # Catalog metadata is not itself a reviewed business source/tenant map.
    print("R31_HOST_CENTRAL_PG_EMPLOYEE_TENANT_AUTHORIZATION=NOT_VERIFIED")
    print("R31_HOST_CENTRAL_PG_LOGIN_CONNECTION=NOT_CONFIGURED")
    print("R31_HOST_CENTRAL_PG_DATA_ROWS=NOT_ACCESSED")
    print("R31_HOST_CENTRAL_PG_APPLICATION_DEPLOYMENT=NOT_PERFORMED")
    if (
        info["restricted_report_roles"]!=1
        or info["report_memberships"]<1
        or info["expected_summary_objects"]!=2
        or info["summary_objects_selectable"]!=2
    ):
        print("R31_HOST_CENTRAL_PG_PERMANENT_REPORT_SOURCE=REVIEW_REQUIRED")
        return 2
    print("R31_HOST_CENTRAL_PG_PERMANENT_REPORT_SOURCE=CATALOG_SHAPE_FOUND_ONLY")
    return 0

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--source-sha",required=True)
    args=parser.parse_args()
    try:
        rc=main(args.source_sha)
    except Blocked as e:
        code=str(e)
        print("STOP=R31_HOST_"+(code if re.fullmatch("[A-Z0-9_]{3,90}",code)
              else "REVIEW_REQUIRED"))
        rc=2
    except (OSError,UnicodeError,ValueError,TypeError,KeyError):
        print("STOP=R31_HOST_UNEXPECTED_METADATA_REVIEW_REQUIRED")
        rc=2
    finally:
        print("R31_HOST_FINANCIAL_APPLY=LOCKED")
        print("R31_HOST_PRODUCTION_RELEASE=BLOCKED")
    raise SystemExit(rc)
