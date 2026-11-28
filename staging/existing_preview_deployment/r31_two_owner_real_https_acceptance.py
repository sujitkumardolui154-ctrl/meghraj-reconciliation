#!/usr/bin/env python3
"""Minimum R31 REAL HTTPS two-owner tenant RLS acceptance — NOT a deployer.

This script must only be run *after* a separately authorized deployment of the
single QA read-only route AND short-lived, approved QA-only synthetic fixtures.
It never creates/changes DB records, Docker, Caddy or Firebase users/claims.
Two QA users sign in solely to obtain separate short-lived HTTPS sessions.
No tokens, emails, UIDs, cookies, response bodies or credentials are printed.
"""
from __future__ import annotations

import argparse
import getpass
import http.cookiejar
import json
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
ORIGIN="https://sbi-preview.13-232-241-221.sslip.io"
IDP="https://identitytoolkit.googleapis.com"
ROUTE="/api/r31-private-qa/tenant-rls-source-r3114"
COOKIE="__Host-dil_session"
CSRF="__Host-dil_csrf"
MARKERS={"QA-A","QA-B"}
EXPECTED_KEYS={
    "report","fixture_state","synthetic_owner_fixture_markers",
    "invoice_generation_enabled","gst_generation_enabled",
    "reconciliation_execution_enabled","financial_execution_enabled",
    "production_financial_writes",
}

class Blocked(Exception): pass

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def http_client():
    jar=http.cookiejar.CookieJar()
    opener=urllib.request.build_opener(
        NoRedirect(),urllib.request.HTTPCookieProcessor(jar))
    return opener,jar

def fetch(opener,url,*,method="GET",body=None,headers=None):
    if not(url.startswith(ORIGIN+"/") or url.startswith(IDP+"/")):
        raise Blocked("UNEXPECTED_NETWORK_TARGET")
    if method not in {"GET","HEAD","POST","PUT","PATCH","DELETE","OPTIONS"}:
        raise Blocked("METHOD_NOT_ALLOWED_IN_ACCEPTANCE")
    req=urllib.request.Request(
        url,method=method,data=body,
        headers={"Accept":"application/json",**(headers or {})}
    )
    try:
        with opener.open(req,timeout=15) as response:
            status=response.status
            raw=response.read(8193)
    except urllib.error.HTTPError as ex:
        status=ex.code
        raw=b""  # no untrusted error payload surfaced
    except (urllib.error.URLError,TimeoutError,OSError):
        raise Blocked("EXTERNAL_HTTPS_OR_TLS_FAILED") from None
    if len(raw)>8192:
        raise Blocked("HTTP_RESPONSE_TOO_LARGE")
    return status,raw

def response_json(raw):
    try:
        data=json.loads(raw)
    except (ValueError,UnicodeError):
        raise Blocked("UNEXPECTED_RESPONSE_FORMAT") from None
    if type(data) is not dict:
        raise Blocked("UNEXPECTED_RESPONSE_FORMAT")
    return data

def secure_session(jar):
    matches=[c for c in jar if c.name==COOKIE]
    if len(matches)!=1:
        return False
    c=matches[0]
    attrs={str(k).lower() for k in c._rest}
    return (c.secure is True and c.path=="/" and not c.domain_specified
            and "httponly" in attrs)

def source(sha):
    if re.fullmatch("[0-9a-f]{40}",sha) is None:
        raise Blocked("SOURCE_SHA_INVALID")
    for command,expected in (
        (["git","-C",str(ROOT),"rev-parse","HEAD"],sha),
        (["git","-C",str(ROOT),"status","--porcelain"],"")
    ):
        try:
            p=subprocess.run(command,capture_output=True,text=True,
                             check=False,timeout=10)
        except (OSError,subprocess.TimeoutExpired):
            raise Blocked("SOURCE_CHECK_UNAVAILABLE") from None
        if p.returncode or p.stdout.strip()!=expected:
            raise Blocked("SOURCE_SHA_OR_WORKTREE_MISMATCH")
    try:
        policy=json.loads((ROOT/"staging/existing_preview_deployment/existing_preview_target_policy.json").read_text("utf-8"))
    except (OSError,ValueError):
        raise Blocked("SOURCE_POLICY_UNAVAILABLE") from None
    if not(
        policy.get("user_required_url")==ORIGIN+"/login"
        and policy.get("financial_apply")=="LOCKED"
        and policy.get("production_release")=="BLOCKED"
    ):
        raise Blocked("FINANCIAL_LOCK_OR_URL_CHANGED")

def confirm():
    if not(sys.stdin.isatty() and sys.stdout.isatty()):
        raise Blocked("INTERACTIVE_APPROVAL_REQUIRED")
    print("QA-A must be the preapproved employee mapped to role r3113_login_a.")
    print("QA-B must be the preapproved employee mapped to role r3113_login_b.")
    print("Requires an approved, deployed QA-only route and TWO temporary")
    print("non-customer QA-A / QA-B fixtures in the isolated R31 QA database.")
    print("No financial DB writes, role grants, deployment, fixture loading or cleanup.")
    phrase=input("Enter QA_ROUTE_AND_FIXTURES_SEPARATELY_APPROVED: ").strip()
    if phrase!="QA_ROUTE_AND_FIXTURES_SEPARATELY_APPROVED":
        raise Blocked("QA_DEPLOYMENT_OR_FIXTURE_APPROVAL_MISSING")

def firebase_key():
    opener,_=http_client()
    status,raw=fetch(opener,ORIGIN+"/auth/config")
    if status!=200:
        raise Blocked("FIREBASE_CONFIG_UNAVAILABLE")
    key=response_json(raw).get("apiKey")
    if type(key) is not str or re.fullmatch("[A-Za-z0-9_-]{10,256}",key) is None:
        raise Blocked("FIREBASE_CONFIG_INVALID")
    return key

def authenticate(index,key):
    opener,jar=http_client()
    # Never print the employee emails; previously tested identities stay local.
    email=getpass.getpass(f"QA employee {index} email (hidden): ").strip()
    if len(email)>254 or re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+",email) is None:
        raise Blocked("TEST_EMAIL_INVALID")
    pw=getpass.getpass(f"QA employee {index} password (hidden): ")
    if not pw:
        raise Blocked("TEST_PASSWORD_EMPTY")
    try:
        status,raw=fetch(opener,
            IDP+"/v1/accounts:signInWithPassword?key="+urllib.parse.quote(key,safe=""),
            method="POST",
            body=json.dumps({"email":email,"password":pw,"returnSecureToken":True}).encode(),
            headers={"Content-Type":"application/json"})
    finally:
        pw=None
    if status!=200:
        raise Blocked("TEST_USER_SIGNIN_FAILED")
    firebase=response_json(raw)
    uid=firebase.get("localId")
    token=firebase.get("idToken")
    if (type(uid) is not str or not uid or type(token) is not str
        or not 200<=len(token)<=12000
        or firebase.get("email","").casefold()!=email.casefold()):
        raise Blocked("TEST_USER_IDENTITY_UNVERIFIED")
    status,raw=fetch(opener,ORIGIN+"/auth/csrf")
    if status!=200:
        raise Blocked("TEST_USER_CSRF_UNAVAILABLE")
    csrf=response_json(raw).get("csrf_token")
    if type(csrf) is not str or re.fullmatch("[0-9a-f]{64}",csrf) is None:
        raise Blocked("TEST_USER_CSRF_INVALID")
    try:
        status,raw=fetch(opener,ORIGIN+"/auth/session",method="POST",
            body=json.dumps({"idToken":token}).encode(),
            headers={"Content-Type":"application/json","Origin":ORIGIN,"X-DIL-CSRF":csrf})
    finally:
        token=None
    if status!=200 or response_json(raw).get("ok") is not True:
        raise Blocked("EXISTING_HTTPS_SESSION_NOT_ACCEPTED")
    if not secure_session(jar):
        raise Blocked("SESSION_COOKIE_NOT_SECURE")
    status,raw=fetch(opener,ORIGIN+"/auth/me")
    if status!=200:
        raise Blocked("TEST_USER_SESSION_NOT_VERIFIED")
    auth=response_json(raw)
    if (auth.get("email","").casefold()!=email.casefold()
        or auth.get("administrator") is not False):
        raise Blocked("SESSION_IS_NOT_CORRECT_NONADMIN_QA_EMPLOYEE")
    # Both values stay solely in process memory.
    return opener,uid,email.casefold()

def validate_marker(response):
    if set(response)!=EXPECTED_KEYS:
        raise Blocked("QA_ENDPOINT_RESPONSE_CONTRACT_MISMATCH")
    if (response.get("report")!="R31_INPLACE_TENANT_RLS_SYNTHETIC_QA_ONLY"
        or response.get("fixture_state")!="QA_SYNTHETIC_SINGLE_OWNER_ONLY"
        or any(response.get(name) is not False for name in (
            "invoice_generation_enabled","gst_generation_enabled",
            "reconciliation_execution_enabled","financial_execution_enabled",
            "production_financial_writes"
        ))):
        raise Blocked("QA_ENDPOINT_WRONG_SCOPE_OR_EMPTY_DATA")
    markers=response.get("synthetic_owner_fixture_markers")
    if type(markers) is not list or len(markers)!=1 or markers[0] not in MARKERS:
        raise Blocked("QA_TENANT_OWN_FIXTURE_NOT_EXACTLY_ONE")
    return markers[0]

def check_negative(opener):
    for suffix,headers in (
        ("?owner_uid=wrong",{}),
        ("?pg_role=r3113_login_b",{}),
        ("",{"X-Owner-Uid":"wrong"}),
        ("",{"X-Pg-Role":"r3113_login_b"}),
    ):
        status,_=fetch(opener,ORIGIN+ROUTE+suffix,headers=headers)
        if status!=400:
            raise Blocked("QA_IDENTITY_SPOOFING_NOT_REJECTED")
    for method in ("HEAD","OPTIONS","POST","PUT","PATCH","DELETE"):
        status,_=fetch(opener,ORIGIN+ROUTE,method=method,
            headers={"Origin":ORIGIN},
            body=b"" if method in ("POST","PUT","PATCH","DELETE") else None)
        if status!=405:
            raise Blocked("QA_NON_READONLY_METHOD_NOT_DENIED")

def run(sha):
    print("=== R31 MINIMUM REAL HTTPS A/B TENANT RLS ACCEPTANCE ===",flush=True)
    source(sha)
    confirm()
    anon,_=http_client()
    status,_=fetch(anon,ORIGIN+ROUTE)
    if status!=401:
        raise Blocked("ANONYMOUS_QA_ROUTE_NOT_DENIED")
    print("R31_E2E_ANONYMOUS_QA_GET=DENIED_401",flush=True)
    key=firebase_key()
    a,a_uid,a_email=authenticate("QA-A",key)
    b,b_uid,b_email=authenticate("QA-B",key)
    if a_uid==b_uid or a_email==b_email:
        raise Blocked("TWO_DISTINCT_USERS_NOT_CONFIRMED")
    print("R31_E2E_TWO_NONADMIN_SESSIONS=PASS_IN_THIS_RUN",flush=True)
    st_a,raw_a=fetch(a,ORIGIN+ROUTE)
    st_b,raw_b=fetch(b,ORIGIN+ROUTE)
    if st_a!=200 or st_b!=200:
        raise Blocked("REAL_HTTPS_RLS_ROUTE_NOT_READY")
    marker_a=validate_marker(response_json(raw_a))
    marker_b=validate_marker(response_json(raw_b))
    if marker_a!="QA-A" or marker_b!="QA-B":
        raise Blocked("TWO_WAY_TENANT_RLS_OR_APPROVED_OWNER_MAPPING_NOT_CONFIRMED")
    print("R31_E2E_A_SEES_ONE_SYNTHETIC_MARKER=PASS",flush=True)
    print("R31_E2E_B_SEES_OTHER_SYNTHETIC_MARKER=PASS",flush=True)
    print("R31_E2E_CROSS_TENANT_MARKERS=ABSENT_BOTH_DIRECTIONS",flush=True)
    check_negative(a)
    check_negative(b)
    print("R31_E2E_FORGED_OWNER_ROLE_AND_UNSUPPORTED_METHODS=DENIED",flush=True)
    print("R31_E2E_REAL_TWO_OWNER_HTTPS_RLS=PASS_TARGETED_ROUTE_ONLY",flush=True)
    print("R31_E2E_FINANCIAL_DATA_WRITES=NONE_BY_TEST_HARNESS",flush=True)
    print("R31_E2E_SYNTHETIC_FIXTURE_CLEANUP=SEPARATE_DBA_VERIFICATION_REQUIRED",flush=True)
    # No /auth/logout: this app's logout revokes refresh tokens.
    return 0

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--source-sha",required=True)
    args=p.parse_args()
    try:
        result=run(args.source_sha)
    except Blocked as exc:
        code=str(exc)
        print("STOP=R31_E2E_"+(
            code if re.fullmatch("[A-Z0-9_]{3,90}",code) else "REVIEW_REQUIRED"
        ),flush=True)
        result=2
    except (OSError,TypeError,ValueError,UnicodeError):
        print("STOP=R31_E2E_UNEXPECTED_RUNTIME_CHECK_FAILURE",flush=True)
        result=2
    finally:
        print("R31_E2E_FINANCIAL_APPLY=LOCKED",flush=True)
        print("R31_E2E_PRODUCTION_RELEASE=BLOCKED",flush=True)
    raise SystemExit(result)
