"""U5J.27 isolated module composition contract; no AWS/DB/credentials."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "staging/aws_login_v150/app.py"
DOCKER = ROOT / "staging/private_multisite/Dockerfile.private_multisite_review"
ENTRY = ROOT / "staging/private_multisite/private_entrypoint.py"
HTML = ROOT / "dashboard_source/index.html"

class PrivateInvoiceComposition(unittest.TestCase):
    def test_private_registration_is_opt_in(self):
        source = APP.read_text()
        self.assertIn('os.environ.get("SBI_PRIVATE_INVOICE_UI_ENABLED") == "1"', source)
        for blueprint in ("create_invoice_gst_blueprint",
                          "create_invoice_cancellation_blueprint",
                          "create_credit_note_blueprint"):
            self.assertIn("app.register_blueprint("+blueprint, source)

    def test_auth_claims_and_csrf_required(self):
        source = APP.read_text()
        for claim in ("sbi_invoice_creator", "sbi_invoice_canceller",
                      "sbi_credit_note_creator", "dil_dashboard"):
            self.assertIn(claim, source)
        self.assertIn("csrf_valid=_invoice_csrf_valid", source)
        self.assertIn("can_read=_invoice_report_viewer", source)
        self.assertNotIn("SBI_INVOICE_GST_FINALIZE_ENABLED", source)
        self.assertNotIn("SBI_CREDIT_NOTE_FINALIZE_ENABLED", source)
        self.assertNotIn("SBI_INVOICE_GST_DATABASE_URL", source)

    def test_all_approved_modules_packaged(self):
        docker = DOCKER.read_text()
        for asset in ("sbi_report_access.py", "invoice_gst_core.py",
                      "invoice_gst_feature.py", "invoice_gst_pdf.py",
                      "invoice_annexure_intake.py", "invoice_gst_cancellation.py",
                      "credit_note_core.py", "credit_note_feature.py",
                      "credit_note_pdf.py", "invoice_gst_ui.js",
                      "invoice_gst_cancellation_ui.js", "credit_note_ui.js"):
            self.assertTrue((ROOT/"dashboard_source"/asset).is_file(),asset)
            self.assertIn("dashboard_source/"+asset, docker)
        for dependency in ("reportlab", "Pillow"):
            self.assertIn(dependency, docker)

    def test_approved_page_sections_and_scripts(self):
        html = HTML.read_text()
        for marker in ('id="ig-invoice-generator"', 'id="ig-credit-notes"',
                       'id="ig-gst-report"', '/invoice_gst_ui.js',
                       '/invoice_gst_cancellation_ui.js', '/credit_note_ui.js'):
            self.assertIn(marker, html)

    def test_document_tabs_are_separate_from_reports(self):
        html = HTML.read_text()
        ds = html.index('<main id="dil-documents" hidden>')
        de = html.index("</main>", ds)
        rs = html.index('<main id="dil-reports" hidden>')
        re = html.index("</main>", rs)
        docs, reports = html[ds:de], html[rs:re]
        self.assertIn('id="dil-documents-button"', html)
        self.assertIn('role="tablist" aria-label="Invoice and credit-note document views"', docs)
        self.assertIn('id="ig-doc-invoice-tab"', docs)
        self.assertIn('id="ig-doc-credit-tab"', docs)
        for needle in ('id="ig-invoice-generator"', 'id="ig-credit-notes"',
                       'id="ig-cancellation"'):
            self.assertIn(needle, docs)
            self.assertNotIn(needle, reports)
        self.assertIn('id="ig-gst-report"', reports)
        self.assertNotIn('id="ig-gst-report"', docs)
        self.assertIn('["home", "reports", "documents", "imports"]', html)

    def test_retired_dashboard_monitoring_does_not_load(self):
        html = HTML.read_text()
        for retired in ('src="/dashboard.js"', 'Supervisor API Monitoring',
                        'id="links"', 'refreshDashboard()'):
            self.assertNotIn(retired, html)

    def test_qa_disabled_errors_have_user_friendly_explanations(self):
        root = ROOT / "dashboard_source"
        for name, code in (
            ("invoice_gst_ui.js", "INVOICE_GST_FEATURE_NOT_ENABLED"),
            ("credit_note_ui.js", "CREDIT_NOTE_FEATURE_DISABLED"),
            ("invoice_gst_cancellation_ui.js", "INVOICE_GST_FEATURE_NOT_ENABLED"),
        ):
            js = (root / name).read_text()
            self.assertIn(code, js)
            self.assertIn("UI review", js)
        app = APP.read_text()
        self.assertNotIn('SBI_INVOICE_GST_FINALIZE_ENABLED', app)
        self.assertNotIn('SBI_CREDIT_NOTE_FINALIZE_ENABLED', app)

    def test_private_8443_origin_patch_is_exact(self):
        source = ENTRY.read_text()
        self.assertIn('qa_port not in ("", "8443")',source)
        self.assertIn('ORIGINS.add(origin + (":8443" if qa_port == "8443" else ""))', source)
        self.assertIn('app.config["TRUSTED_HOSTS"]', source)

if __name__ == "__main__":
    unittest.main()
