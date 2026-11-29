"""U5J.27 owner-approved Document Generator v2 separate-tab QA."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT/"staging/aws_login_v150/app.py").read_text()
DOCKER = (ROOT/"staging/private_multisite/Dockerfile.private_multisite_review").read_text()
ENTRY = (ROOT/"staging/private_multisite/private_entrypoint.py").read_text()
HOME = (ROOT/"dashboard_source/index.html").read_text()
DOC = (ROOT/"dashboard_source/document_generator_v2_qa.html").read_text()

class DocumentGeneratorV2Tests(unittest.TestCase):
    def test_document_is_top_level_not_reports(self):
        self.assertIn('id="dil-document-link"', HOME)
        self.assertIn('href="/document-generator"', HOME)
        self.assertNotIn('id="ig-invoice-generator"', HOME)
        self.assertNotIn('id="ig-credit-notes"', HOME)
        self.assertNotIn('id="ig-cancellation"', HOME)
        self.assertIn('id="ig-gst-report"', HOME)
    def test_document_approved_nested_design(self):
        for marker in ('data-tab="invoice"','data-tab="credit"',
                       'id="inv-branch-search"','id="inv-from"','id="inv-to"',
                       'id="invoice-rows"','id="cn-rows"',
                       'id="cn-no"','id="cn-date"'):
            self.assertIn(marker,DOC)
        self.assertIn('APPROVED DESIGN v2',DOC)
        self.assertIn('Demonstration data is fictional',DOC)
        self.assertNotIn('INVOICE_GST_FEATURE_NOT_ENABLED',DOC)
        self.assertNotIn('/api/invoice-gst',DOC)
    def test_gst_reports_disabled_until_db(self):
        self.assertIn('id="ig-gst-download" type="button" disabled',HOME)
        self.assertIn('GST report design available',HOME)
        self.assertNotIn('/invoice_gst_ui.js" defer', HOME)
        self.assertNotIn('/credit_note_ui.js" defer', HOME)
    def test_auth_gated_private_preview(self):
        self.assertIn('@app.get("/document-generator")', APP)
        self.assertIn('SBI_PRIVATE_INVOICE_UI_ENABLED',APP)
        self.assertIn('user, "uid"', APP)
        self.assertIn('identity.get("uid")',APP)
        self.assertIn('get("dil_dashboard") is not True',APP)
        self.assertIn('document_generator_v2_qa.html',DOCKER)
    def test_existing_backend_routes_preserved_locked(self):
        for mod in ('create_invoice_gst_blueprint',
                    'create_invoice_cancellation_blueprint',
                    'create_credit_note_blueprint'):
            self.assertIn('app.register_blueprint('+mod,APP)
        self.assertNotIn('SBI_INVOICE_GST_FINALIZE_ENABLED',APP)
        self.assertNotIn('SBI_CREDIT_NOTE_FINALIZE_ENABLED',APP)
        self.assertNotIn('SBI_INVOICE_GST_DATABASE_URL',APP)
    def test_private_8443_origin_preserved(self):
        self.assertIn('qa_port not in ("", "8443")',ENTRY)
        self.assertIn('ORIGINS.add(origin + (":8443" if qa_port == "8443" else ""))',ENTRY)

if __name__=="__main__":
    unittest.main()
