"""Targeted private INV-03 exception handling + INV-04 offline contract QA.

All fixtures are synthetic. No real master/vendor files, bank data, DB or AWS.
"""
from __future__ import annotations

import csv
import hashlib
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import stat
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/sbi_invoice_gst_inv03_inv04_private_review.py"
spec = spec_from_file_location("invoice_private_exception_review_qa", SCRIPT)
mod = module_from_spec(spec)
spec.loader.exec_module(mod)


def synthetic_audit():
    return {
        "source_sha256": "a" * 64,
        "canonical_count": 4,
        "canonical_candidates": 4,
        "supplemental_review_rows_excluded": 1,
        "issue_count": 3,
        "issue_counts": {
            "INVOICE_GENERATION_LOCATION_NOT_PROVEN": 2,
            "ALIAS_POINTS_TO_MULTIPLE_SOL": 1,
        },
        "optional_notice_count": 2,
        "optional_notice_counts": {"NO ADDRESS": 1, "NO PIN CODE": 1},
        "optional_notices": [{"row": 2, "status": "NO ADDRESS"},
                             {"row": 2, "status": "NO PIN CODE"}],
        "source_status": "WORKING_REVIEW_NOT_APPROVED_FOR_AUTOMATIC_IMPORT",
        "issues": [
            {"row": 2, "code": "INVOICE_GENERATION_LOCATION_NOT_PROVEN"},
            {"row": 4, "code": "ALIAS_POINTS_TO_MULTIPLE_SOL"},
            {"row": 4, "code": "INVOICE_GENERATION_LOCATION_NOT_PROVEN"},
        ],
        "candidates": [
            {"source_row": 2, "Official Branch Name": "SENSITIVE PRIVATE NAME",
             "SOL ID": "99922", "Address": "SENSITIVE PRIVATE ADDRESS"},
        ],
    }


class INV03ReviewTests(unittest.TestCase):
    def test_private_row_only_report_pending_no_auto_approval(self):
        with TemporaryDirectory() as td:
            target = Path(td)
            report, csvfile, jsonfile = mod.write_private_review(
                synthetic_audit(),
                {"pdf_page_count": 6},
                {"synthetic_gst_16_column_contract": "PASS_OFFLINE_ONLY"},
                target,
            )
            self.assertEqual(report["issue_occurrences"], 3)
            self.assertEqual(report["optional_notice_count"], 2)
            notice_file=Path(td)/report["optional_address_pin_report"]
            self.assertTrue(notice_file.is_file())
            self.assertEqual(stat.S_IMODE(notice_file.stat().st_mode), 0o600)
            with notice_file.open(newline="", encoding="utf-8") as fp:
                notices=list(csv.DictReader(fp))
            self.assertEqual({x["Address/PIN Status"] for x in notices},
                             {"NO ADDRESS","NO PIN CODE"})
            self.assertTrue(all(x["Severity"]=="INFORMATIONAL" for x in notices))
            self.assertEqual(report["distinct_affected_source_rows"], 2)
            self.assertEqual(report["approved_branch_import"], "NOT_AUTHORIZED")
            self.assertEqual(report["production_release"], "BLOCKED")
            self.assertEqual(report["database_writes"], "NONE")
            self.assertEqual(stat.S_IMODE(csvfile.stat().st_mode), 0o600)
            self.assertEqual(stat.S_IMODE(jsonfile.stat().st_mode), 0o600)
            raw = csvfile.read_text(encoding="utf-8")
            self.assertNotIn("SENSITIVE PRIVATE NAME", raw)
            self.assertNotIn("SENSITIVE PRIVATE ADDRESS", raw)
            self.assertNotIn("99922", raw)
            with csvfile.open(newline="", encoding="utf-8") as fp:
                rows = list(csv.DictReader(fp))
            self.assertEqual(len(rows), 3)
            self.assertEqual(rows[1]["Source Row"], "4")
            self.assertEqual(rows[1]["Review Status"], "PENDING_REVIEW")
            self.assertEqual(rows[2]["Review Status"], "PENDING_REVIEW")
            self.assertTrue(all(not r["Reviewer"] for r in rows))
            self.assertTrue(all(not r["Independent Evidence Reference"] for r in rows))

    def test_rerun_cannot_overwrite_existing_review(self):
        with TemporaryDirectory() as td:
            mod.write_private_review(synthetic_audit(), {}, {}, Path(td))
            with self.assertRaises(FileExistsError):
                mod.write_private_review(synthetic_audit(), {}, {}, Path(td))

    def test_reject_world_readable_output_directory(self):
        with TemporaryDirectory() as td:
            path=Path(td)
            path.chmod(0o755)
            with self.assertRaises(mod.PrivateReviewError):
                mod.private_directory(path)

    def test_reject_out_of_range_and_unsafe_issue_codes(self):
        a=synthetic_audit()
        a["issues"][0]={"row": 6, "code": "MISSING"}
        with self.assertRaises(mod.PrivateReviewError):
            mod.row_exception_data(a)
        a=synthetic_audit()
        a["issues"][0]={"row": 2, "code": "=HYPERLINK"}
        with self.assertRaises(mod.PrivateReviewError):
            mod.row_exception_data(a)


class INV04ReferenceTests(unittest.TestCase):
    def test_exact_approved_gst_16_column_offline_contract(self):
        checks = mod.verify_gst_contract()
        self.assertEqual(
            checks["synthetic_gst_16_column_contract"], "PASS_OFFLINE_ONLY"
        )
        self.assertEqual(
            checks["multi_month_gst_policy"], "REVIEW_REQUIRED_NOT_ATTRIBUTED"
        )
        self.assertEqual(checks["actual_exported_gst_xlsx_parity"], "NOT_TESTED")

    def test_pdf_six_page_pinned_reference_only(self):
        from pypdf import PdfWriter
        with TemporaryDirectory() as td:
            path=Path(td)/"approved.pdf"
            writer=PdfWriter()
            for i in range(6):
                writer.add_blank_page(width=595, height=842)
            with path.open("wb") as fp:
                writer.write(fp)
            digest=hashlib.sha256(path.read_bytes()).hexdigest()
            with patch.object(mod, "APPROVED_PDF_SHA", digest):
                result=mod.check_pdf_reference(path)
                self.assertEqual(result["pdf_page_count"], 6)
                self.assertEqual(result["generated_invoice_pixel_parity"],
                                 "NOT_TESTED")
            with self.assertRaises(mod.PrivateReviewError):
                mod.check_pdf_reference(path)

    def test_master_digest_mismatch_fails_closed(self):
        with TemporaryDirectory() as td:
            path=Path(td)/"master.xlsx"
            path.write_bytes(b"not-approved")
            with self.assertRaises(mod.PrivateReviewError):
                mod.pinned_file(path, mod.APPROVED_MASTER_SHA)


if __name__ == "__main__":
    unittest.main()
