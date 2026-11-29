"""B5 first-review roster: synthetic verification; no customer source in CI."""
import importlib.util
from pathlib import Path
import sys
import tempfile
import types
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"staging/invoice-gst"))
SRC=ROOT/"staging/invoice-gst/u5j28c_b5_private_review_roster.py"
spec=importlib.util.spec_from_file_location("u5j28c_b5_review", SRC)
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def audit():
    rows=[]
    for i in range(1484):
        flag="OK" if i < 46 else "NO ALTERNATE ALIAS"
        rows.append({"source_row":i+2, "Review Flag":flag,
                     "SOL ID":f"{i+1:05d}",
                     "Official Branch Name":f"Sample Branch {i}",
                     "Address":"Example, Synthetic","Pincode":"700001"})
    return {
        "source_sha256":module.PIN, "canonical_count":1484,
        "source_status":"WORKING_REVIEW_NOT_APPROVED_FOR_AUTOMATIC_IMPORT",
        "review_flag_counts":module.REQUIRED_FLAGS.copy(), "issue_count":8,
        "optional_notice_counts": {"LOCATION_UNMAPPED_REFERENCE_ONLY": 917},
        "issues":[{"row":i+2,"code":"ALIAS_POINTS_TO_MULTIPLE_SOL"} for i in range(4)],
        "candidates": rows,
    }


class RosterQA(unittest.TestCase):
    def test_first_batch_42_excludes_conflict(self):
        self.assertEqual(len(module.selected_review_rows(audit())),42)

    def test_no_auto_approval_columns(self):
        self.assertIn("Review Status",module.HEADERS)
        self.assertNotIn("verified",module.HEADERS)
        with tempfile.TemporaryDirectory() as folder:
            out=Path(folder)/module.OUT_NAME
            self.assertEqual(module.private_roster(audit(),out),42)
            self.assertTrue(out.exists())
            lines=out.read_text().splitlines()
            self.assertEqual(len(lines),43)
            self.assertIn("PENDING_INDEPENDENT_REVIEW",lines[1])
            self.assertEqual(out.stat().st_mode & 0o777, 0o600)
            with self.assertRaises(FileExistsError):
                module.private_roster(audit(),out)

    def test_changed_distribution_fails(self):
        a=audit();a["review_flag_counts"]["OK"]=47
        with self.assertRaisesRegex(ValueError,"REVIEW_FLAG_DISTRIBUTION_CHANGED"):
            module.selected_review_rows(a)

    def test_changed_source_fails(self):
        a=audit();a["source_sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"PINNED_SOURCE_MISMATCH"):
            module.selected_review_rows(a)

    def test_csv_formula_injection_safe(self):
        self.assertEqual(module.safe_cell("=CMD"),"'=CMD")
        self.assertEqual(module.safe_cell("00001"),"00001")

    def test_no_database_writer_in_b5(self):
        src=SRC.read_text()
        for word in ("psycopg","INSERT INTO","UPDATE sbi_","DELETE FROM",
                     "verified=True","verified=TRUE"):
            self.assertNotIn(word,src)


if __name__=="__main__":
    unittest.main()
