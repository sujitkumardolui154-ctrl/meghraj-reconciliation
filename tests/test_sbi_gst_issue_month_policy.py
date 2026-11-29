"""U5J.28C GST reporting policy: invoice issue month, not service period.

Pure source/contract checks. Do not connect to AWS or write financial data.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "dashboard_source"))
from invoice_gst_core import HEADERS, InvoiceError, gst_row


def record(invoice_date="2026-10-12", service_month="September 2026",
           service_fy="2026-2027"):
    return {
        "fy": service_fy, "invoice_branch": "Kolkata",
        "invoice_generate_location": "Kolkata",
        "service_month": service_month, "invoice_date": invoice_date,
        "sol_id": "99922", "client_name": "SBI FUND MANAGEMENT LTD - Krishnanagar",
        "gstin": "19AAACS7339D1ZB", "invoice_no": "MXP21569",
        "taxable": "100.00", "cgst": "9.00", "sgst": "9.00", "total": "118.00",
        "status": "FINALIZED", "verification_flags": "",
        "original_branch_name": "SBI FUND KRISHNANAGAR",
    }


class InvoiceIssueMonthContract(unittest.TestCase):
    def test_approved_16_column_order_unchanged(self):
        self.assertEqual(len(HEADERS), 16)
        self.assertEqual(HEADERS[0], "FY")
        self.assertEqual(HEADERS[3], "Month")
        self.assertEqual(HEADERS[4], "Invoice Date")
        self.assertEqual(HEADERS[13], "Total Bill Amount")
        self.assertEqual(HEADERS[15], "Original Extracted Branch Name")

    def test_october_issue_september_service_reports_october(self):
        values = gst_row(record())
        self.assertEqual(len(values), 16)
        self.assertEqual(values[3], "October 2026")
        self.assertEqual(values[4], "2026-10-12")
        self.assertEqual(values[0], "2026-2027")
        self.assertEqual(values[9], "MXP21569")

    def test_financial_year_comes_from_issue_date_not_service_year(self):
        values = gst_row(record(
            invoice_date="2026-04-01", service_month="March 2026",
            service_fy="2025-2026"))
        self.assertEqual(values[3], "April 2026")
        self.assertEqual(values[0], "2026-2027")

    def test_cross_month_service_label_not_used_in_gst_month(self):
        values = gst_row(record(
            invoice_date="2026-11-02", service_month="Sept To Oct 2026"))
        self.assertEqual(values[3], "November 2026")

    def test_draft_excluded_but_issued_conflict_not_hidden(self):
        draft = record()
        draft["status"] = "PREVIEW"
        with self.assertRaisesRegex(InvoiceError, "DRAFT_NOT_EXPORTABLE"):
            gst_row(draft)
        flagged = record()
        flagged["verification_flags"] = "INVOICE_GENERATION_LOCATION_CONFLICT"
        values = gst_row(flagged)
        self.assertEqual(values[14], "Invalid Error")
        self.assertEqual(values[3], "October 2026")
        self.assertEqual(len(values), 16)

    def test_existing_invoice_without_location_reported_invalid(self):
        flagged = record()
        flagged["invoice_generate_location"] = ""
        row = gst_row(flagged)
        self.assertEqual(row[2], "")
        self.assertEqual(row[14], "Invalid Error")
        self.assertEqual(gst_row(record())[14], "")

    def test_transaction_source_conflict_blocks_new_invoice(self):
        from invoice_gst_core import build_invoice
        branch = {
            "verified": True, "branch_key": "synthetic-001",
            "client_name": "SBI FUND MANAGEMENT LTD - Synthetic",
            "invoice_branch": "Kolkata",
            "invoice_generate_location": "Kolkata",
            "original_branch_name": "SBI FUND SYNTHETIC",
            "sol_id": "99922", "gstin": "19AAACS7339D1ZB",
            "client_class": "SBI_FUND", "recipient_title": "Manager",
            "customer_address": "Synthetic test only", "state_code": "19",
        }
        for observed, error in (
            ("Another location", "INVALID_ERROR_INVOICE_GENERATION_LOCATION_CONFLICT"),
            ("", "INVALID_ERROR_INVOICE_GENERATION_LOCATION_UNMAPPED"),
        ):
            with self.assertRaisesRegex(InvoiceError, error):
                build_invoice({"invoice_generate_location": observed}, branch)

    def test_backend_uses_issue_date_range_not_service_month(self):
        source = (ROOT / "dashboard_source/invoice_gst_feature.py").read_text()
        fn = source[source.index('    @blueprint.get("/gst.xlsx")'):]
        self.assertIn("invoice_date >= CAST(%s AS date)", fn)
        self.assertIn("invoice_date < (CAST(%s AS date) + INTERVAL '1 month')", fn)
        self.assertNotIn("WHERE service_month_key=%s", fn)
        self.assertNotIn("MULTI_MONTH_GST_REPORT_PERIOD_POLICY_PENDING", fn)
        self.assertIn("invoice_number_cancellations", fn)
        self.assertIn("FY_INVOICE_ISSUE_MONTH_CONFLICT", fn)

    def test_gst_ui_identifies_invoice_issue_month(self):
        html = (ROOT / "dashboard_source/index.html").read_text()
        start = html.index('id="ig-gst-report"')
        end = html.index("</section>", start)
        area = html[start:end]
        self.assertIn("Invoice issue month (Invoice Date)", area)
        self.assertNotIn("Service month (not invoice issue month)", area)
        self.assertIn('id="ig-gst-report"', area)

    def test_invoice_service_month_still_retained_as_source_evidence(self):
        source = (ROOT / "dashboard_source/invoice_gst_core.py").read_text()
        self.assertIn('"service_month": service_label', source)
        self.assertIn('"service_month_key": first.strftime("%Y-%m")', source)


if __name__ == "__main__":
    unittest.main()
