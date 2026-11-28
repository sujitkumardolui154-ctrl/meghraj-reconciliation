"""R31 in-place *source-only* candidate tests, fake Firebase and fake DB only.

These deliberately do NOT sign in to Google, connect to AWS/PostgreSQL,
enable a running feature flag, create any container, or write payment rows.
"""
from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from flask import Flask

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"dashboard_source"))
sys.path.insert(0,str(ROOT/"staging/aws_login_v150"))

import dashboard_sessions as sessions
import r31_inplace_single_route_qa as route

ENV={
    route.INPLACE_ENV:route.INPLACE_VALUE,
    "SBI_R31_11_4_RUNTIME_ENABLED":route.ADAPTER_ENABLE_FLAG,
}
BASE="https://sbi-preview.13-232-241-221.sslip.io"

def synthetic(code):
    return [{
      "source_row_number":1,"raw_sol":code,
      "source_status":"QA_SYNTHETIC",
      "credit_paise":route.ALLOWED_FIXTURES[code],
    }]

def user(uid="synthetic-r31-qa-a",claims=None,verified=True):
    return SimpleNamespace(
        uid=uid, disabled=False, email_verified=verified,
        custom_claims={"dil_dashboard":True,"dil_admin":False}
           if claims is None else claims,
    )

class InplaceRouteTests(unittest.TestCase):
    def setUp(self):
        self.app=Flask(__name__)
        sessions.install_sessions(self.app)
        self.app.register_blueprint(route.inplace_rls)
        self.app.testing=True

    def call(self,method="GET", *, account=None, rows=None, extra=None,
             headers=None, env=None, role="r3113_login_a"):
        request_headers=dict(headers or {})
        if method not in ("GET","HEAD","OPTIONS"):
            request_headers.setdefault("Origin",BASE)
        with (patch.dict(os.environ,ENV if env is None else env,clear=True),
              patch.object(sessions,"ORIGINS",set(sessions.ORIGINS)|{BASE}),
              patch.object(sessions,"firebase_app",return_value=object()),
              patch.object(sessions.auth,"verify_session_cookie",
                  return_value={"uid":"synthetic-r31-qa-a"}),
              patch.object(sessions.auth,"get_user",
                  return_value=account or user()),
              patch.object(route,"read_tenant_source_only",
                  return_value=[] if rows is None else rows) as reader,
              patch.object(route,"_binding_for_uid",
                  return_value=(role,Path("/run/secrets/r3114-owner-a.env")))):
            with self.app.test_client() as client:
                if account is not False:
                    client.set_cookie(sessions.SESSION_COOKIE,"not-a-real-cookie",
                                      domain="sbi-preview.13-232-241-221.sslip.io",
                                      secure=True)
                result=client.open(route.ROUTE+(extra or ""),method=method,
                                   headers=request_headers,base_url=BASE)
            return result,reader

    def test_empty_qa_database_is_not_proof_of_tenant_isolation(self):
        resp,read=self.call()
        self.assertEqual(resp.status_code,200)
        self.assertEqual(resp.json["fixture_state"],
                         "EMPTY_CANNOT_PROVE_ISOLATION")
        self.assertEqual(resp.json["synthetic_owner_fixture_markers"],[])
        read.assert_called_once()
        self.assertEqual(read.call_args.kwargs,{"limit":3})

    def test_only_sanitized_synthetic_marker_is_returned(self):
        for code in ("QA-A","QA-B"):
            with self.subTest(code=code):
                resp,read=self.call(rows=synthetic(code),role=(
                    "r3113_login_a" if code=="QA-A" else "r3113_login_b"))
                self.assertEqual(resp.status_code,200)
                self.assertEqual(resp.json["synthetic_owner_fixture_markers"],[code])
                self.assertEqual(resp.json["fixture_state"],
                                 "QA_SYNTHETIC_SINGLE_OWNER_ONLY")
                self.assertNotIn("credit_paise",resp.json)
                self.assertNotIn("source_status",resp.json)
                self.assertNotIn("owner_uid",resp.json)
                self.assertFalse(resp.json["financial_execution_enabled"])
                self.assertFalse(resp.json["production_financial_writes"])
                read.assert_called_once()

    def test_other_customer_source_is_failed_closed_without_leak(self):
        for changed in (
            [{**synthetic("QA-A")[0],"raw_sol":"001505"}],
            [{**synthetic("QA-A")[0],"credit_paise":999}],
            [{**synthetic("QA-A")[0],"source_status":"READY"}],
            synthetic("QA-A")+synthetic("QA-B"),
            [{"description":"real financial row"}],
        ):
            with self.subTest(changed=changed):
                resp,_=self.call(rows=changed)
                self.assertEqual(resp.status_code,503)
                self.assertNotIn("001505",resp.get_data(as_text=True))
                self.assertNotIn("999",resp.get_data(as_text=True))
                self.assertFalse(resp.json["financial_execution_enabled"])


    def test_wrong_qa_marker_or_extra_pg_role_denied(self):
        response,_=self.call(rows=synthetic("QA-B"),role="r3113_login_a")
        self.assertEqual(response.status_code,503)
        response,read=self.call(role="r3113_login_c")
        self.assertEqual(response.status_code,403)
        read.assert_not_called()

    def test_account_owner_headers_and_query_params_blocked(self):
        for extra,headers in (
            ("?owner_uid=other",{}),
            ("?pg_role=r3113_login_b",{}),
            ("",{"X-Owner-Uid":"other"}),
            ("",{"X-Pg-Role":"r3113_login_b"}),
            ("",{"X-Tenant-Uid":"other"}),
        ):
            resp,read=self.call(extra=extra,headers=headers)
            with self.subTest(extra=extra,headers=headers):
                self.assertEqual(resp.status_code,400)
                read.assert_not_called()

    def test_anonymous_or_unapproved_user_never_reaches_db(self):
        resp,read=self.call(account=False)
        self.assertEqual(resp.status_code,401)
        read.assert_not_called()
        cases=(
            user(claims={"dil_dashboard":False}),
            user(claims={"dil_dashboard":True,"dil_admin":True}),
            user(uid=sessions.MASTER_UID),
            user(verified=False),
            SimpleNamespace(uid="qa-disabled",disabled=True,
                email_verified=True,custom_claims={"dil_dashboard":True}),
        )
        for bad in cases:
            with self.subTest(bad=bad):
                resp,read=self.call(account=bad)
                self.assertIn(resp.status_code,(403,503))
                read.assert_not_called()

    def test_all_non_get_methods_denied_before_db(self):
        for method in ("HEAD","OPTIONS","POST","PUT","PATCH","DELETE"):
            resp,read=self.call(method=method)
            with self.subTest(method=method):
                self.assertEqual(resp.status_code,405)
                read.assert_not_called()

    def test_inplace_and_adapter_flags_must_both_be_exact(self):
        for cfg in (
            {},
            {route.INPLACE_ENV:"OFF",
             "SBI_R31_11_4_RUNTIME_ENABLED":route.ADAPTER_ENABLE_FLAG},
            {route.INPLACE_ENV:route.INPLACE_VALUE},
            {**ENV,"SBI_R31_PRIVATE_STAGING_ENABLED":"isolated-ownerqa-firebase-csrf-v1"},
            {**ENV,"SBI_R31_11_3_RUNTIME_ENABLED":"private-firebase-rls-readonly-v1"},
        ):
            resp,read=self.call(env=cfg)
            with self.subTest(cfg=cfg):
                self.assertEqual(resp.status_code,503)
                read.assert_not_called()

    def test_candidate_image_omits_broad_qa_stage(self):
        docker=(ROOT/"staging/aws_login_v150/Dockerfile.r31_inplace_single_route_candidate").read_text("utf-8")
        # Exclude active COPY instructions but ignore explanatory comments.
        active=[x.strip() for x in docker.splitlines() if x.strip()
                and not x.lstrip().startswith("#")]
        self.assertNotIn("r31_stage_blueprint.py"," ".join(active))
        self.assertNotIn("r31_11_3_runtime_rls_adapter.py"," ".join(active))
        self.assertIn("r31_inplace_single_route_qa.py"," ".join(active))
        self.assertIn("USER 10001:10001",docker)

    def test_app_startup_registers_new_route_independently(self):
        src=(ROOT/"staging/aws_login_v150/app.py").read_text("utf-8")
        snippet=src.split("# R31 in-place, same-host single-route QA CANDIDATE")[1].split(
            "# R31.6: Firebase-authenticated")[0]
        self.assertIn('os.environ.get("SBI_R31_INPLACE_RLS_ENABLED")',snippet)
        self.assertIn('app.register_blueprint(inplace_rls)',snippet)
        self.assertIn("R31_INPLACE_SINGLE_ROUTE_FAIL_CLOSED",snippet)
        self.assertNotIn("app.register_blueprint(stage_r31)",snippet)

    def test_pinned_postgresql_adapter_remains_readonly_and_qa_only(self):
        a=(ROOT/"staging/aws_login_v150/r31_11_4_runtime_rls_adapter.py").read_text("utf-8")
        self.assertIn('QA_DB = "sbi_r31_11_4_auth_qa_20261126"',a)
        self.assertIn('QA_HOST = "sbi-r3114-private-postgres"',a)
        self.assertIn('SET TRANSACTION READ ONLY',a)
        self.assertIn('default_transaction_read_only=on',a)
        self.assertNotIn('QA_DB = "sbi_reconciliation_main"',a)
        self.assertIn('row_security_active(',a)

if __name__=="__main__":
    unittest.main()
