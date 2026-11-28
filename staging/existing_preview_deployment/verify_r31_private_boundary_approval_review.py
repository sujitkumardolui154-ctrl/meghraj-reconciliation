#!/usr/bin/env python3
"""Review R31 same-host trust-boundary decision register. NO APPROVAL GRANTED.

Source + JSON only. Does NOT contact Docker, AWS, Firebase, Postgres, GitHub
or existing HTTPS site. Prints no private user/DB/token details. A PASS only
confirms that the current trust-boundary decision is pending and locked.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
REG=ROOT/"staging/existing_preview_deployment/r31_private_rls_boundary_approval_register.json"
PKG=ROOT/"staging/existing_preview_deployment/R31_PRIVATE_RLS_BOUNDARY_APPROVAL_PACKAGE_20261129.md"
ADAPTER=ROOT/"staging/aws_login_v150/r31_inplace_single_route_qa.py"
EXPECTED_URL="https://sbi-preview.13-232-241-221.sslip.io/login"
EXPECTED_GATES={
    "AP-01_ARCHITECTURE_CHOICE":"PENDING",
    "AP-02_EXISTING_HOST_NETWORK_INGRESS":"PENDING",
    "AP-03_BROKER_SERVICE_AUTH_AND_FIREBASE":"PENDING",
    "AP-04_QA_DB_NETWORK_AND_SECRET_OWNERSHIP":"PENDING",
    "AP-05_BROKER_SOURCE_PEER_REVIEW":"NOT_DEVELOPED",
    "AP-06_SYNTHETIC_FIXTURE_LIFECYCLE":"PENDING",
    "AP-07_ROLLBACK_AND_CHANGE_CONTROL":"PENDING",
    "AP-08_INPLACE_DEPLOYMENT_AUTHORIZATION":"NOT_AUTHORIZED",
    "AP-09_REAL_HTTPS_TWO_TENANT_ACCEPTANCE":"NOT_TESTED",
    "AP-10_MTLS_OR_EQUIVALENT_SECURITY_REVIEW":"PENDING",
}

class Refuse(Exception): pass

def validate_register(obj, text, source):
    if type(obj) is not dict:
        return False
    a=obj.get("architecture")
    state=obj.get("runtime_state")
    if type(a) is not dict or type(state) is not dict:
        return False
    return (
        obj.get("schema")=="SBI-R31-PRIVATE-RLS-TRUST-BOUNDARY-APPROVAL-V1"
        and obj.get("existing_login_url")==EXPECTED_URL
        and obj.get("platform_change_authorized") is False
        and obj.get("domain_purchase_authorized") is False
        and obj.get("financial_apply")=="LOCKED"
        and obj.get("production_release")=="BLOCKED"
        and obj.get("approvals_are_not_inferred_from_source_or_ci") is True
        and obj.get("gates")==EXPECTED_GATES
        and a.get("recommended")=="B_PRIVATE_SAME_HOST_RLS_BROKER"
        and a.get("approved") is None
        and a.get("decision_status")=="PENDING_INDEPENDENT_REVIEW"
        and a.get("direct_login_to_qa_pg") is False
        and a.get("no_public_broker_listener") is True
        and a.get("no_qa_pg_credentials_in_login") is True
        and a.get("broker_source_implemented") is False
        and all(state.get(key) is False for key in (
            "new_single_route_deployed",
            "existing_login_connected_to_qa_db",
            "broker_deployed",
            "qa_db_port_published",
            "real_https_tenant_rls_tested",
            "synthetic_fixtures_authorized"
        ))
        and "**Recommendation for review: Option B" in text
        and "NOT an implementation or deployment authorization" not in text or False
    )

# The register is intentionally a *pending-state-only* review guard, not an
# approval automation. A signed review later requires a separate contract.
def pending_review(obj, text, route_source):
    if not type(obj) is dict:
        return False
    if not validate_register_core(obj,text):
        return False
    return (
        "read_tenant_source_only(user,limit=3)" in route_source
        and "_binding_for_uid(user.uid)" in route_source
        and "R31 private" not in route_source[:30].lower()
    )

def validate_register_core(obj,text):
    a=obj.get("architecture")
    state=obj.get("runtime_state")
    if type(a) is not dict or type(state) is not dict:
        return False
    required_falses=(
        "new_single_route_deployed",
        "existing_login_connected_to_qa_db",
        "broker_deployed",
        "qa_db_port_published",
        "real_https_tenant_rls_tested",
        "synthetic_fixtures_authorized",
    )
    return (
        obj.get("schema")=="SBI-R31-PRIVATE-RLS-TRUST-BOUNDARY-APPROVAL-V1"
        and obj.get("existing_login_url")==EXPECTED_URL
        and obj.get("platform_change_authorized") is False
        and obj.get("domain_purchase_authorized") is False
        and obj.get("financial_apply")=="LOCKED"
        and obj.get("production_release")=="BLOCKED"
        and obj.get("approvals_are_not_inferred_from_source_or_ci") is True
        and obj.get("gates")==EXPECTED_GATES
        and a.get("recommended")=="B_PRIVATE_SAME_HOST_RLS_BROKER"
        and a.get("approved") is None
        and a.get("decision_status")=="PENDING_INDEPENDENT_REVIEW"
        and a.get("direct_login_to_qa_pg") is False
        and a.get("no_public_broker_listener") is True
        and a.get("no_qa_pg_credentials_in_login") is True
        and a.get("broker_source_implemented") is False
        and all(type(state.get(key)) is bool and state[key] is False
                for key in required_falses)
        and "**Recommendation for review: Option B" in text
        and "**This document requests approval; it does not grant any of it.**" in text
    )

def pinned(sha):
    if re.fullmatch(r"[0-9a-f]{40}",sha) is None:
        raise Refuse("SOURCE_SHA_INVALID")
    for cmd,expect in (
        (["git","-C",str(ROOT),"rev-parse","HEAD"],sha),
        (["git","-C",str(ROOT),"status","--porcelain"],""),
    ):
        try:
            p=subprocess.run(cmd,check=False,text=True,capture_output=True,timeout=12)
        except (OSError,subprocess.TimeoutExpired):
            raise Refuse("GIT_CHECK_UNAVAILABLE") from None
        if p.returncode or p.stdout.strip()!=expect:
            raise Refuse("SOURCE_UNPINNED_OR_DIRTY")

def main(sha):
    print("=== R31 PRIVATE RLS TRUST BOUNDARY APPROVAL REVIEW ===",flush=True)
    pinned(sha)
    try:
        obj=json.loads(REG.read_text("utf-8"))
        text=PKG.read_text("utf-8")
        route_source=ADAPTER.read_text("utf-8")
    except (OSError,UnicodeError,ValueError):
        raise Refuse("REVIEW_SOURCES_MISSING_OR_INVALID") from None
    if not pending_review(obj,text,route_source):
        raise Refuse("PENDING_APPROVAL_CONTRACT_DRIFT")
    print("R31_BOUNDARY_EXISTING_URL=PASS_SAME_HOST",flush=True)
    print("R31_BOUNDARY_CURRENT_RUNTIME_BASELINE=OPERATOR_REPORTED_PASS_SEPARATE_EVIDENCE",flush=True)
    print("R31_BOUNDARY_DIRECT_LOGIN_PG_ACCESS=DISALLOWED_BY_DESIGN",flush=True)
    print("R31_BOUNDARY_PRIVATE_BROKER=RECOMMENDED_NOT_IMPLEMENTED",flush=True)
    print("R31_BOUNDARY_APPROVAL_GATES=10_PENDING_OR_NOT_TESTED",flush=True)
    print("R31_BOUNDARY_INDEPENDENT_SECURITY_APPROVAL=NOT_GRANTED",flush=True)
    print("R31_BOUNDARY_DEPLOYMENT=NOT_AUTHORIZED",flush=True)
    print("R31_BOUNDARY_FIXTURE_WRITES=NOT_AUTHORIZED",flush=True)
    print("R31_BOUNDARY_REAL_HTTPS_A_B=NOT_TESTED",flush=True)
    print("R31_BOUNDARY_SOURCE_REVIEW=PASS_PENDING_STATE_ONLY",flush=True)
    return 0

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--source-sha",required=True)
    args=p.parse_args()
    try:
        result=main(args.source_sha)
    except Refuse as exc:
        reason=str(exc)
        reason=reason if re.fullmatch(r"[A-Z0-9_]{3,90}",reason) else "REVIEW_REQUIRED"
        print("STOP=R31_BOUNDARY_"+reason,flush=True)
        result=2
    except (OSError,TypeError,ValueError,KeyError,UnicodeError):
        print("STOP=R31_BOUNDARY_REVIEW_ERROR",flush=True)
        result=2
    finally:
        print("R31_BOUNDARY_FINANCIAL_APPLY=LOCKED",flush=True)
        print("R31_BOUNDARY_PRODUCTION_RELEASE=BLOCKED",flush=True)
    raise SystemExit(result)
