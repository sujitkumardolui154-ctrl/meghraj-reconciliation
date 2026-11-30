"""B12.5 exact public attack-surface delta tests; historical QA is reused."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "staging" / "aws_login_v150"
sys.path.insert(0, str(SRC))

from b12_personal_browser_policy import personal_request_permitted


class B12PersonalBrowserPolicyTest(unittest.TestCase):
    def test_owner_login_paths(self):
        for path, method in (
            ("/healthz", "GET"),
            ("/login", "GET"),
            ("/login.css", "GET"),
            ("/auth/csrf", "GET"),
            ("/auth/session", "POST"),
            ("/auth/logout", "POST"),
        ):
            self.assertTrue(personal_request_permitted(path, method),
                            (path, method))
        self.assertFalse(personal_request_permitted("/auth/session", "GET"))
        self.assertFalse(personal_request_permitted("/auth/config", "POST"))

    def test_existing_bulk_report_preserved_read_only(self):
        self.assertTrue(personal_request_permitted(
            "/api/bulk-report/generate", "POST"
        ))
        self.assertTrue(personal_request_permitted(
            "/api/bulk-report/status", "GET"
        ))
        self.assertFalse(personal_request_permitted(
            "/api/bulk-report/status", "POST"
        ))

    def test_preview_routes_can_run_without_financial_apply(self):
        for path in (
            "/api/invoice-gst/preview",
            "/api/invoice-gst/annexure/parse",
            "/api/credit-notes/lookup",
            "/api/credit-notes/preview",
            "/api/payment-reconciliation/preflight",
        ):
            self.assertTrue(personal_request_permitted(path, "POST"), path)

    def test_ledger_and_invoice_writes_are_never_allowed(self):
        for path in (
            "/api/invoice-gst/finalize",
            "/api/invoice-gst/cancellations",
            "/api/credit-notes/finalize",
            "/api/payments/apply",
            "/api/reconciliation/apply",
            "/api/invoice-gst/unknown-write",
        ):
            self.assertFalse(personal_request_permitted(path, "POST"), path)
        for method in ("PUT", "PATCH", "DELETE"):
            self.assertFalse(personal_request_permitted(
                "/api/invoice-gst/preview", method
            ))

    def test_private_evidence_upload_is_separately_disabled(self):
        self.assertFalse(personal_request_permitted(
            "/api/payment-evidence/upload", "POST"
        ))
        self.assertTrue(personal_request_permitted(
            "/api/payment-evidence/upload", "POST", evidence_upload=True
        ))

    def test_personal_nonfinancial_notes_only(self):
        self.assertTrue(personal_request_permitted(
            "/control-tower/api/workspace", "POST"
        ))
        self.assertTrue(personal_request_permitted(
            "/control-tower/api/workspace/abc-123", "PATCH"
        ))
        self.assertFalse(personal_request_permitted(
            "/control-tower/api/workspace/../../etc/passwd", "DELETE"
        ))
        self.assertFalse(personal_request_permitted(
            "/api/unknown-action", "POST"
        ))

    def test_entrypoint_and_image_preserve_security_boundaries(self):
        entry = (SRC / "b12_personal_browser_entrypoint.py").read_text()
        docker = (SRC / "Dockerfile.b12_personal_browser_candidate").read_text()
        self.assertIn('app.config["TRUSTED_HOSTS"] = [SITE_HOST]', entry)
        self.assertIn("ORIGINS.clear()", entry)
        self.assertIn("is_master(", entry)
        self.assertIn("from bulk_reports import bulk_report", entry)
        self.assertIn("app.register_blueprint(bulk_report)", entry)
        self.assertIn('"SBI_INVOICE_GST_FINALIZE_ENABLED": "0"', entry)
        self.assertIn('"SBI_CREDIT_NOTE_FINALIZE_ENABLED": "0"', entry)
        self.assertIn('"SBI_PRIVATE_REPORTS_QA_ENABLED": "0"', entry)
        self.assertNotIn("from private_entrypoint import app", entry)
        self.assertIn("b12_personal_browser_entrypoint:app", docker)
        self.assertIn("USER 10001:10001", docker)
        self.assertNotIn("443:443", docker)


if __name__ == "__main__":
    unittest.main()
