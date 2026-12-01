"""U5J.28C-R1: fail closed on Reports 403/503, no financial writes."""
import os
from pathlib import Path
import sys
import unittest
from types import SimpleNamespace
from flask import Flask, g

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "dashboard_source"))
sys.path.insert(0, str(ROOT / "staging/aws_login_v150"))
from private_reports_qa import create_private_reports_qa_blueprint


class ReportsQA(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__)
        self.owner = None
        self.app.register_blueprint(create_private_reports_qa_blueprint())

        @self.app.before_request
        def pretend_verified_session():
            if self.owner is not None:
                g.dil_user = self.owner
                g.dil_identity = {"uid": self.owner.uid}

        self.client = self.app.test_client()

    def test_unauthorized_reports_are_403(self):
        for path in ("/api/reports", "/api/reports/unpaid.csv"):
            res = self.client.get(path)
            self.assertEqual(res.status_code, 403)
            self.assertEqual(res.json["error"], "REPORT_VIEWER_PERMISSION_REQUIRED")

    def test_dashboard_permission_alone_does_not_authorize(self):
        self.owner = SimpleNamespace(uid="test", disabled=False,
                                     custom_claims={"dil_dashboard":True})
        self.assertEqual(self.client.get("/api/reports").status_code,403)

    def test_authorized_no_source_is_503_not_fake_csv(self):
        self.owner = SimpleNamespace(
            uid="test-owner", disabled=False,
            custom_claims={"dil_dashboard":True, "sbi_report_viewer":True})
        for path in ("/api/reports", "/api/reports/unpaid.csv"):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 503)
            self.assertEqual(response.json["error"],"REPORT_DATA_SOURCE_NOT_CONNECTED")
            self.assertFalse(response.json["financial_execution_enabled"])
            self.assertFalse(response.json["reconciliation_executed"])

    def test_unknown_kind_is_404_not_wildcard_export(self):
        self.owner = SimpleNamespace(
            uid="test-owner", disabled=False,
            custom_claims={"dil_dashboard":True, "sbi_report_viewer":True})
        self.assertEqual(
            self.client.get("/api/reports/confidential.csv").status_code, 404)

    def test_existing_dashboard_layout_and_gst_stay_put(self):
        source=(ROOT/"dashboard_source/index.html").read_text()
        self.assertIn('id="ig-gst-report"',source)
        self.assertIn('id="dil-documents-button"',source)
        self.assertIn("REPORT_DATA_SOURCE_NOT_CONNECTED",source)

    def test_source_code_no_financial_write_or_remote_data_access(self):
        src=(ROOT/"staging/aws_login_v150/private_reports_qa.py").read_text()
        for forbidden in ("psycopg", "firestore", "requests.get", "requests.post",
                          "INSERT INTO", "UPDATE sbi_", "DELETE FROM"):
            self.assertNotIn(forbidden,src)

    def test_approved_source_gate_is_readonly_and_hash_pinned(self):
        script=(ROOT/"staging/invoice-gst/u5j28c_master_source_readonly.py").read_text()
        self.assertIn("ba90aa8320a3283debe059be9cd6dd3083795782b13874d9823329f2185de3e0",script)
        self.assertIn("inspect_private_workbook",script)
        self.assertNotIn("psycopg",script)


if __name__=="__main__":
    unittest.main()
