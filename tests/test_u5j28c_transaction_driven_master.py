"""U5J.28C-B6: master references optional, active invoice mapping mandatory."""
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
class TransactionDrivenMaster(unittest.TestCase):
    def test_unmapped_master_location_is_reference_only(self):
        source=(ROOT/"staging/invoice-gst/master_workbook_gate.py").read_text()
        self.assertIn('optional_notices.append((n, "LOCATION_UNMAPPED_REFERENCE_ONLY"))',source)
        self.assertNotIn('issues.append((n, "INVOICE_GENERATION_LOCATION_NOT_PROVEN"))',source)
        self.assertIn('issues.append((n, "ALIAS_POINTS_TO_MULTIPLE_SOL"))',source)
        self.assertIn('"automatic_database_write": False',source)
    def test_export_issued_only_with_error_column(self):
        source=(ROOT/"dashboard_source/invoice_gst_core.py").read_text()
        self.assertIn('"Invalid Error" if invalid_error else ""',source)
        api=(ROOT/"dashboard_source/invoice_gst_feature.py").read_text()
        method=api[api.index('    @blueprint.get("/gst.xlsx")'):]
        self.assertIn("AND status='FINALIZED'",method)
        self.assertIn("invoice_date >= CAST(%s AS date)",method)
        self.assertIn("X-GST-Invalid-Error-Rows",method)
        self.assertNotIn("FROM sbi_invoice_gst.verified_branches",method)
    def test_new_invoice_requires_proven_location(self):
        source=(ROOT/"dashboard_source/invoice_gst_core.py").read_text()
        self.assertIn('branch.get("verified") is not True',source)
        self.assertIn('INVALID_ERROR_INVOICE_GENERATION_LOCATION_CONFLICT',source)
        self.assertIn('INVALID_ERROR_INVOICE_GENERATION_LOCATION_UNMAPPED',source)
if __name__=="__main__":
    unittest.main()
