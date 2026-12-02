"""Synthetic scope tests. Firebase and DB are deliberately not connected."""
import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] /
                       "staging/aws_login_v150"))
from flask import Flask, g, jsonify, request
import b12_employee_qa_policy as policy
from b12_personal_browser_policy import personal_request_permitted

def user(uid="employee-a", disabled=False, **claims):
    return SimpleNamespace(uid=uid, disabled=disabled,
                           custom_claims={"dil_dashboard": True, **claims})

def assignment(sol, active=True):
    return {"active": active, "sol_ids": [sol],
            "features": ["synthetic_records"]}

MAPPING = {"version": 1, "assignments": {
    "employee-a": assignment("0001"),
    "employee-b": assignment("0002"),
}}

class ScopeTests(unittest.TestCase):
    def scope(self, u=None, identity=None, mapping=None):
        return policy.scope_for(
            u or user(), identity or {"uid": "employee-a"},
            MAPPING if mapping is None else mapping)

    def test_distinct_sol(self):
        self.assertEqual(self.scope(), {"0001"})
        self.assertEqual(self.scope(user("employee-b"),
                                    {"uid": "employee-b"}), {"0002"})

    def test_missing_mapping(self):
        with self.assertRaises(policy.ScopeDenied):
            self.scope(user("unknown"), {"uid": "unknown"})

    def test_disabled(self):
        with self.assertRaises(policy.ScopeDenied):
            self.scope(user(disabled=True))

    def test_claim_required(self):
        with self.assertRaises(policy.ScopeDenied):
            self.scope(user(dil_dashboard=False))

    def test_admin_not_employee(self):
        with self.assertRaises(policy.ScopeDenied):
            self.scope(user(dil_admin=True))

    def test_identity_mismatch(self):
        with self.assertRaises(policy.ScopeDenied):
            self.scope(identity={"uid": "employee-b"})

    def test_revoked_mapping(self):
        with self.assertRaises(policy.ScopeDenied):
            self.scope(mapping={"version": 1, "assignments": {
                "employee-a": assignment("0001", False)}})

    def test_numeric_sol_denied(self):
        with self.assertRaises(policy.ScopeDenied):
            self.scope(mapping={"version": 1, "assignments": {
                "employee-a": assignment(1)}})

    def test_duplicate_sol_denied(self):
        entry = assignment("0001")
        entry["sol_ids"].append("0001")
        with self.assertRaises(policy.ScopeDenied):
            self.scope(mapping={"version": 1, "assignments": {"employee-a": entry}})

    def test_duplicate_json_key_denied(self):
        with self.assertRaises(policy.ScopeDenied):
            policy._unique_object([("uid", 1), ("uid", 2)])

    def test_cross_sol_denied(self):
        with self.assertRaises(policy.ScopeDenied):
            policy.select_records(self.scope(), "0002")

    def test_record_guess_no_leak(self):
        self.assertEqual(policy.select_records(self.scope(), record_id="QA-B"), [])

    def test_leading_zeros_preserved(self):
        self.assertEqual([r["record_id"] for r in
                          policy.select_records(frozenset({"0001"}))], ["QA-A"])
        self.assertEqual([r["record_id"] for r in
                          policy.select_records(frozenset({"1"}))], ["QA-SBISA"])

    def test_route_allowlist(self):
        for route in ("/dashboard", "/api/dil/chat", "/api/awb/track",
                      "/api/bulk-report/status", "/api/invoice-gst/finalize",
                      "/api/payment-reconciliation/apply", "/api/imports/apply"):
            for method in ("GET", "POST", "DELETE"):
                self.assertFalse(policy.employee_request_permitted(route, method))
        self.assertTrue(policy.employee_request_permitted("/api/employee-qa/records", "GET"))
        self.assertFalse(policy.employee_request_permitted("/api/employee-qa/records", "POST"))

    def test_financial_owner_post_denied(self):
        for route in ("/api/invoice-gst/finalize", "/api/invoice-gst/cancellations",
                      "/api/credit-notes/finalize", "/api/payment-reconciliation/apply",
                      "/api/imports/apply"):
            self.assertFalse(personal_request_permitted(route, "POST"))

class RouteTests(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__)
        self.app.testing = True
        policy.install_employee_qa(self.app)

        # Test-only authentication seam. Never used in a live app.
        @self.app.before_request
        def synthetic_verified_identity():
            uid = request.headers.get("X-QA-Identity")
            if not uid:
                return jsonify(error="Login required"), 401
            g.dil_user = user(uid)
            g.dil_identity = {"uid": uid}
            if not policy.employee_request_permitted(request.path, request.method):
                return jsonify(error="EMPLOYEE_ROUTE_DENIED"), 403
            try:
                policy.authorize_employee()
            except policy.ScopeDenied:
                return jsonify(error="EMPLOYEE_SCOPE_DENIED"), 403

        self.client = self.app.test_client()
        self.env = patch.dict(os.environ, {"B12_EMPLOYEE_QA_ENABLED": "synthetic-only-v1"})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.map = patch.object(policy, "read_assignments", return_value=MAPPING)
        self.map.start()
        self.addCleanup(self.map.stop)

    def get(self, suffix="", uid="employee-a"):
        return self.client.get("/api/employee-qa/records"+suffix,
                               headers={"X-QA-Identity": uid} if uid else {})

    def test_anonymous(self):
        self.assertEqual(self.get(uid=None).status_code, 401)

    def test_employee_a(self):
        self.assertEqual(self.get().json["records"],
                         [{"record_id": "QA-A", "sol_id": "0001"}])

    def test_employee_b(self):
        self.assertEqual(self.get(uid="employee-b").json["records"],
                         [{"record_id": "QA-B", "sol_id": "0002"}])

    def test_cross_scope(self):
        self.assertEqual(self.get("?sol_id=0002").status_code, 403)

    def test_query_tampering(self):
        for query in ("?sol_id=0001&sol_id=0002", "?owner=employee-b",
                      "?sol_id=1", "?sol_id=*"):
            self.assertEqual(self.get(query).status_code, 403)

    def test_record_guess(self):
        self.assertEqual(self.get("?record_id=QA-B").json["records"], [])

    def test_feature_off(self):
        with patch.dict(os.environ, {"B12_EMPLOYEE_QA_ENABLED": "0"}):
            self.assertEqual(self.get().status_code, 403)

    def test_mapping_failure(self):
        with patch.object(policy, "read_assignments", side_effect=policy.ScopeDenied):
            self.assertEqual(self.get().status_code, 403)

    def test_post_denied(self):
        r = self.client.post("/api/employee-qa/records",
                             headers={"X-QA-Identity": "employee-a"})
        self.assertEqual(r.status_code, 403)

if __name__ == "__main__":
    unittest.main()
