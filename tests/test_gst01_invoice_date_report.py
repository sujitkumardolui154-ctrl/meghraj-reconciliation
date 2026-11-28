"""GST-01.1: entirely synthetic invoice-date GST export regression.

No PostgreSQL connection, external network, source imports, financial writes,
runtime deployment, or real invoices. The feature stays disabled by default.
"""
from io import BytesIO
import os
import sys
from pathlib import Path
import unittest

from flask import Flask
from openpyxl import load_workbook

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dashboard_source"))
from invoice_gst_core import HEADERS
from invoice_gst_feature import create_invoice_gst_blueprint


def sample(invoice_no, invoice_date, service_month="Sept To Oct 2026",
           fy="2026-2027", cancelled=False):
    return {
        "invoice_no": invoice_no, "invoice_date": invoice_date,
        "service_month": service_month, "fy": fy,
        "invoice_branch": "SYNTHETIC BILL OFFICE",
        "invoice_generate_location": "SYNTHETIC QA",
        "original_branch_name": "SYNTHETIC SOURCE",
        "sol_id": "03970", "client_name": "QA VERIFIED BRANCH",
        "gstin": "19AAACS8577K3ZK",
        "taxable": "100.00", "cgst": "9.00",
        "sgst": "9.00", "total": "118.00",
        "status": "FINALIZED", "verification_flags": "",
        "cancelled": cancelled,
    }


class ReadOnlyFakeCursor:
    """Simulate only the two exact, bounded invoice-date SELECTs."""
    def __init__(self, owner):
        self.owner = owner
        self.kind = None
        self.params = None

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def execute(self, sql, params):
        assert sql.lstrip().startswith("SELECT"), "NO_WRITES"
        assert "invoice_date >= CAST(%s AS date)" in sql
        assert "invoice_date < (CAST(%s AS date) + INTERVAL '1 month')" in sql
        assert "service_month_key=%s" not in sql
        assert "invoice_number_cancellations" in sql
        self.kind = "fy_guard" if sql.lstrip().startswith("SELECT 1 FROM") else "export"
        self.params = params
        self.owner.queries.append((self.kind, sql, params))

    def matching(self):
        month = self.params[0][:7]
        return [
            row for row in self.owner.rows
            if row["invoice_date"][:7] == month and row["status"] == "FINALIZED"
            and not row["cancelled"]
        ]

    def fetchone(self):
        assert self.kind == "fy_guard"
        report_fy = self.params[2]
        return (1,) if any(r["fy"] != report_fy for r in self.matching()) else None

    def fetchall(self):
        assert self.kind == "export"
        limit = self.params[2]
        return sorted(self.matching(), key=lambda r: r["invoice_no"])[:limit]


class ReadOnlyFakeConnection:
    def __init__(self, rows, queries):
        self.rows = rows
        self.queries = queries

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def cursor(self):
        return ReadOnlyFakeCursor(self)


class InvoiceDateMonthReportTests(unittest.TestCase):
    def setUp(self):
        self.old_flag = os.environ.get("SBI_INVOICE_GST_ENABLED")
        os.environ["SBI_INVOICE_GST_ENABLED"] = "1"
        self.rows = []
        self.queries = []
        app = Flask(__name__)
        app.config["TESTING"] = True
        app.register_blueprint(create_invoice_gst_blueprint(
            can_read=lambda: True,
            can_create=lambda: False,
            csrf_valid=lambda: False,
            connection_factory=lambda: ReadOnlyFakeConnection(
                self.rows, self.queries),
        ))
        self.client = app.test_client()

    def tearDown(self):
        if self.old_flag is None:
            os.environ.pop("SBI_INVOICE_GST_ENABLED", None)
        else:
            os.environ["SBI_INVOICE_GST_ENABLED"] = self.old_flag

    def fetch(self, month, **kwargs):
        from urllib.parse import urlencode
        qs = urlencode(dict(month=month, **kwargs))
        return self.client.get("/api/invoice-gst/gst.xlsx?" + qs)

    def sheet(self, response):
        self.assertEqual(response.status_code, 200,
                         response.get_json() if response.is_json else "")
        self.assertEqual(response.headers["X-GST-Period-Basis"],
                         "INVOICE_DATE_MONTH")
        self.assertEqual(response.headers["X-GST-Contract-Columns"], "16")
        self.assertEqual(response.headers["X-Service-Period-Preserved"], "true")
        sheet = load_workbook(BytesIO(response.data), data_only=True).active
        self.assertEqual(tuple(c.value for c in sheet[1]), HEADERS)
        return sheet

    def test_multimonth_invoice_only_once_in_actual_issue_month(self):
        self.rows[:] = [sample("MXP90070", "2026-11-05"),
                        sample("MXP90071", "2026-11-30",
                               service_month="November 2026")]
        self.assertEqual(self.sheet(self.fetch("2026-09")).max_row, 1)
        self.assertEqual(self.sheet(self.fetch("2026-10")).max_row, 1)
        sheet = self.sheet(self.fetch("2026-11"))
        self.assertEqual(sheet.max_row, 3)
        self.assertEqual([sheet["J2"].value, sheet["J3"].value],
                         ["MXP90070", "MXP90071"])
        self.assertEqual(sheet["D2"].value, "Sept To Oct 2026")
        self.assertEqual(sheet["E2"].value, "2026-11-05")
        self.assertEqual(sheet["K2"].value, 100)
        self.assertEqual(sheet["N2"].value, 118)
        self.assertEqual(sheet["A2"].value, "2026-2027")
        self.assertTrue(all(q[0] in ("export", "fy_guard")
                            for q in self.queries))

    def test_issue_month_not_service_month_same_fy(self):
        self.rows[:] = [sample("MXP90072", "2026-03-28",
                               service_month="February 2026",
                               fy="2025-2026")]
        self.assertEqual(self.sheet(self.fetch("2026-02")).max_row, 1)
        sheet = self.sheet(self.fetch("2026-03"))
        self.assertEqual(sheet["J2"].value, "MXP90072")
        self.assertEqual(sheet["D2"].value, "February 2026")

    def test_cancelled_invoices_are_not_exported(self):
        self.rows[:] = [sample("MXP90070", "2026-11-05", cancelled=True)]
        self.assertEqual(self.sheet(self.fetch("2026-11")).max_row, 1)

    def test_cross_fy_invoice_date_mismatch_fails_closed(self):
        # A March-service invoice issued in April must not silently inherit
        # the wrong service FY into the invoice-date GST report.
        self.rows[:] = [sample("MXP90072", "2027-04-01",
                               service_month="March 2027",
                               fy="2026-2027")]
        out = self.fetch("2027-04")
        self.assertEqual(out.status_code, 409)
        self.assertEqual(out.get_json()["error"],
                         "INVOICE_DATE_FY_POLICY_REVIEW_REQUIRED")

    def test_conflicting_requested_invoice_fy_denied(self):
        out = self.fetch("2026-11", fy="2025-2026")
        self.assertEqual(out.status_code, 422)
        self.assertEqual(out.get_json()["error"],
                         "FY_INVOICE_MONTH_CONFLICT")
        self.assertEqual(self.queries, [])

    def test_invalid_month_denied_before_database(self):
        out = self.fetch("2026-13")
        self.assertEqual(out.status_code, 400)
        self.assertEqual(out.get_json()["error"], "INVALID_INVOICE_MONTH")
        self.assertEqual(self.queries, [])

    def test_duplicate_invoice_record_fails_closed(self):
        one = sample("MXP90070", "2026-11-05")
        self.rows[:] = [one, dict(one)]
        out = self.fetch("2026-11")
        self.assertEqual(out.status_code, 409)
        self.assertEqual(out.get_json()["error"],
                         "DUPLICATE_INVOICE_IN_GST_REPORT")

    def test_no_database_calls_when_feature_disabled(self):
        os.environ["SBI_INVOICE_GST_ENABLED"] = "0"
        out = self.fetch("2026-11")
        self.assertEqual(out.status_code, 503)
        self.assertEqual(out.get_json()["error"],
                         "INVOICE_GST_FEATURE_NOT_ENABLED")
        self.assertEqual(self.queries, [])


if __name__ == "__main__":
    unittest.main()
