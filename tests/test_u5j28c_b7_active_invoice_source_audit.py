"""U5J.28C-B7 synthetic-only invoice-SOL source scanner regression tests."""
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"staging/invoice-gst"))
from u5j28c_b7_active_invoice_source_audit import (
    check_invoice_headers, review_source_rows, write_private_review,
    SOURCE_LAYOUTS, OUT_NAME, SourceReviewError,
)


def fake_header(width):
    head=["reserved"]*width
    for n, text in (
        (2, "Invoice Branch"), (3, "Invoice Generate Location"),
        (5, "Invoice Date"), (6, "Branch Code"), (7, "Client Name"),
    ):
        head[n]=text
    layout=SOURCE_LAYOUTS[width]
    for key,label in (
        ("invoice_no","Invoice No"),("taxable","Taxable Amount"),
        ("cgst","CGST"),("sgst","SGST"),("total","Total Bill Amount"),
    ):
        head[layout[key]]=label
    if width==35:
        head[8]="Branch Code"
    return head


def fake_row(width, sol="00022", name="BANKURA", location="BANKURA",
             number="MXP0001"):
    out=[None]*width
    out[2]="Kolkata"
    out[3]=location
    out[5]="2026-10-12"
    out[6]=sol
    out[7]=name
    out[SOURCE_LAYOUTS[width]["invoice_no"]]=number
    return out


MASTER={
    "00022":{"source_row":9, "Official Branch Name":"BANKURA"},
    "00001":{"source_row":2, "Official Branch Name":"KOLKATA BRANCH"},
}


class ReadOnlyActiveInvoiceQA(unittest.TestCase):
    def test_approved_original_34_and_35_only(self):
        for width in (34,35):
            self.assertEqual(check_invoice_headers(fake_header(width)),
                             SOURCE_LAYOUTS[width])
        with self.assertRaises(SourceReviewError):
            check_invoice_headers(fake_header(34)[:-1])

    def test_no_invoice_no_active_master_branch(self):
        rows=[(2, fake_row(34,number=""))]
        a=review_source_rows(fake_header(34),rows,MASTER,set())
        self.assertEqual(a["distinct_exact_master_sols_with_invoices"],0)

    def test_actual_invoice_mapped_only_exact_sol(self):
        rows=[
            (2,fake_row(34,sol="00022",number="MXP1001")),
            (3,fake_row(34,sol="00001",name="KOLKATA BRANCH",number="MXP1002")),
            (4,fake_row(34,sol="0022",number="MXP1003")),
        ]
        a=review_source_rows(fake_header(34), rows, MASTER,set())
        self.assertEqual(a["distinct_exact_master_sols_with_invoices"],2)
        self.assertEqual(a["reasons"]["NO_EXACT_MASTER_SOL_MATCH"],1)
        self.assertEqual(a["rows"][2]["status"],"Invalid Error")

    def test_missing_issue_location_flagged(self):
        a=review_source_rows(fake_header(34),
            [(2,fake_row(34,location="",number="MXP1001"))],MASTER,set())
        self.assertEqual(a["rows"][0]["status"],"Invalid Error")
        self.assertEqual(a["reasons"]["INVOICE_GENERATION_LOCATION_UNMAPPED"],1)

    def test_numeric_sol_requires_review_no_guessing(self):
        a=review_source_rows(fake_header(34),
            [(2,fake_row(34,sol=22,number="MXP1001"))],MASTER,set())
        self.assertEqual(a["distinct_exact_master_sols_with_invoices"],0)
        self.assertIn("SOL_NOT_TEXT_SOURCE_REVIEW",a["rows"][0]["errors"])

    def test_duplicates_and_alias_conflict_are_flagged(self):
        a=review_source_rows(fake_header(34),[
            (2,fake_row(34,number="MXP1001")),
            (3,fake_row(34,number="MXP1001")),
        ], MASTER,{9})
        self.assertEqual(a["duplicate_invoice_groups"],1)
        self.assertEqual(a["reasons"]["DUPLICATE_INVOICE_NUMBER"],2)
        self.assertEqual(a["reasons"]["MASTER_ALIAS_CONFLICT_REVIEW"],2)

    def test_no_automatic_approval_and_source_review_csv_owner_only(self):
        a=review_source_rows(fake_header(34),[
            (2,fake_row(34,number="MXP1001")),
        ],MASTER,set())
        self.assertEqual(a["rows"][0]["status"],"PENDING_INDEPENDENT_REVIEW")
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/OUT_NAME
            write_private_review(str(path),a["rows"])
            self.assertEqual(path.stat().st_mode & 0o777,0o600)
            self.assertEqual(len(path.read_text().splitlines()),2)
            with self.assertRaises(SourceReviewError):
                write_private_review(str(path),a["rows"])


if __name__=="__main__":
    unittest.main()
