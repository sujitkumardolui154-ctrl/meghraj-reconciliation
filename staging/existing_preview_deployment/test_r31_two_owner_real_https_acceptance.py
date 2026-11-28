"""Small offline contract tests for the ONLY remaining mandatory live HTTPS A/B QA.

These tests never call Firebase, AWS, HTTPS, PostgreSQL or finance APIs.
"""
from __future__ import annotations
import importlib.util
from pathlib import Path
import unittest

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("r31_https_e2e",
    HERE/"r31_two_owner_real_https_acceptance.py")
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

def valid(marker):
    return {
        "report":"R31_INPLACE_TENANT_RLS_SYNTHETIC_QA_ONLY",
        "fixture_state":"QA_SYNTHETIC_SINGLE_OWNER_ONLY",
        "synthetic_owner_fixture_markers":[marker],
        "invoice_generation_enabled":False,
        "gst_generation_enabled":False,
        "reconciliation_execution_enabled":False,
        "financial_execution_enabled":False,
        "production_financial_writes":False,
    }

class MandatoryE2ETests(unittest.TestCase):
    def test_exact_existing_hostname_and_qa_path(self):
        self.assertEqual(m.ORIGIN,"https://sbi-preview.13-232-241-221.sslip.io")
        self.assertEqual(m.ROUTE,"/api/r31-private-qa/tenant-rls-source-r3114")

    def test_single_synthetic_qa_marker_for_each_owner(self):
        self.assertEqual(m.validate_marker(valid("QA-A")),"QA-A")
        self.assertEqual(m.validate_marker(valid("QA-B")),"QA-B")

    def test_empty_result_cannot_pass_tenant_isolation(self):
        a=valid("QA-A")
        a["synthetic_owner_fixture_markers"]=[]
        a["fixture_state"]="EMPTY_CANNOT_PROVE_ISOLATION"
        with self.assertRaises(m.Blocked):
            m.validate_marker(a)

    def test_wrong_or_multiple_qa_marker_fails(self):
        for marker in ("001505","QA-C",None,1):
            with self.subTest(marker=marker):
                with self.assertRaises(m.Blocked):
                    m.validate_marker(valid(marker))
        both=valid("QA-A")
        both["synthetic_owner_fixture_markers"]=["QA-A","QA-B"]
        with self.assertRaises(m.Blocked):
            m.validate_marker(both)

    def test_financial_execution_field_fails_if_enabled_or_missing(self):
        for field in (
            "invoice_generation_enabled","gst_generation_enabled",
            "reconciliation_execution_enabled","financial_execution_enabled",
            "production_financial_writes"
        ):
            a=valid("QA-A")
            a[field]=True
            with self.subTest(field=field):
                with self.assertRaises(m.Blocked):
                    m.validate_marker(a)
            del a[field]
            with self.assertRaises(m.Blocked):
                m.validate_marker(a)

    def test_no_extra_response_fields_or_bank_rows(self):
        for key in ("owner_uid","amount","sol_id","email","account_no"):
            a=valid("QA-A")
            a[key]="private-value"
            with self.subTest(field=key):
                with self.assertRaises(m.Blocked):
                    m.validate_marker(a)

    def test_not_same_marker_for_both_accounts(self):
        a,b=m.validate_marker(valid("QA-A")),m.validate_marker(valid("QA-B"))
        self.assertEqual({a,b},m.MARKERS)
        self.assertNotEqual(a,b)

if __name__=="__main__":
    unittest.main()
