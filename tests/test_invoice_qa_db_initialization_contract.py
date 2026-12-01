"""Offline U5J.28B safety contract: no live PostgreSQL execution."""
from pathlib import Path
import unittest

DIR=Path(__file__).resolve().parents[1] / "staging/invoice-gst"

class TestQASetup(unittest.TestCase):
    def test_all_original_migrations_exist(self):
        for name in ("001_isolated_invoice_schema.sql",
                     "002_vendor_header_fields.sql",
                     "003_verified_sol_uniqueness.sql",
                     "004_invoice_cancellation_ledger.sql",
                     "005_credit_note_registry.sql"):
            content=(DIR/name).read_text()
            self.assertIn("sbi_invoice_gst",content)
            self.assertNotIn("sbi_reconciliation_main",content)
            self.assertNotIn("sbi_reconciliation_staging",content)

    def test_check_is_default_create_is_explicit(self):
        s=(DIR/"u5j28_initialize_invoice_qa.sh").read_text()
        self.assertIn('MODE="--check"',s)
        self.assertIn('ALLOW_CONNECTIONS=false',s)
        self.assertIn("REVOKE CONNECT, TEMPORARY ON DATABASE invoice_qa FROM PUBLIC",s)
        self.assertIn("QA_DATABASE_ALREADY_EXISTS_NO_CHANGES",s)
        self.assertIn("--single-transaction",s)
        self.assertIn("FINANCIAL_APPLY=LOCKED",s)
        self.assertNotIn("SBI_INVOICE_GST_ENABLED=1",s)
