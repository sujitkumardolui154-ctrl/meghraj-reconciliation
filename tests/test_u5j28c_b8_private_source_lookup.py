"""B8: Firebase-gated, source-only master lookup integration and UI guard."""
from pathlib import Path
import importlib.util
import sys
import unittest
from unittest.mock import patch
from flask import Flask

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"staging/aws_login_v150"))
sys.path.insert(0,str(ROOT/"staging/invoice-gst"))
from private_sbi_master_qa import (
    SourceMasterUnavailable, MASTER_PIN, configured_source,
    create_private_sbi_master_lookup_blueprint,
)


def example(sol):
    if sol == "00004":
        return {
            "status":"SOURCE_LOCATION_NOT_MAPPED_YET",
            "matched":True,"verified":False,
            "sol_id":sol,"official_name_candidate":"Synthetic Branch",
            "billing_location_candidate":None,
        }
    if sol == "00022":
        return {
            "status":"SOURCE_LOCATION_CANDIDATE_UNVERIFIED",
            "matched":True,"verified":False,
            "sol_id":sol,"official_name_candidate":"Synthetic Branch B",
            "billing_location_candidate":"Synthetic Billing Office",
        }
    return {
        "status":"SOURCE_SOL_NOT_YET_IN_MASTER",
        "matched":False,"verified":False,
        "billing_location_candidate":None,
    }


class PrivateSourceLookup(unittest.TestCase):
    def setUp(self):
        self.allowed=False
        self.lookups=[]
        self.app=Flask(__name__)
        def get_lookup(sol):
            self.lookups.append(sol)
            return example(sol)
        self.app.register_blueprint(
            create_private_sbi_master_lookup_blueprint(
                can_read=lambda:self.allowed,can_create=lambda:False,
                source_lookup=get_lookup,
            )
        )
        self.client=self.app.test_client()

    def test_no_permission_discloses_no_source(self):
        response=self.client.get("/api/invoice-gst/source-branch?sol=00022")
        self.assertEqual(response.status_code,403)
        self.assertEqual(self.lookups,[])
        self.assertEqual(response.json["error"],"INVOICE_BRANCH_LOOKUP_PERMISSION_REQUIRED")

    def test_only_exact_text_sol_accepted(self):
        self.allowed=True
        for value in ("22","0000022","00022%0A","abcd2",""):
            result=self.client.get("/api/invoice-gst/source-branch?sol="+value)
            self.assertEqual(result.status_code,400)
        self.assertEqual(self.lookups,[])

    def test_missing_mapping_remains_present_for_future_invoices(self):
        self.allowed=True
        response=self.client.get("/api/invoice-gst/source-branch?sol=00004")
        self.assertEqual(response.status_code,200)
        self.assertTrue(response.json["matched"])
        self.assertFalse(response.json["selectable_for_invoice"])
        self.assertFalse(response.json["verified"])
        self.assertIsNone(response.json["billing_location_candidate"])

    def test_available_candidate_not_auto_verified(self):
        self.allowed=True
        response=self.client.get("/api/invoice-gst/source-branch?sol=00022")
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json["billing_location_candidate"],
                         "Synthetic Billing Office")
        self.assertFalse(response.json["verified"])
        self.assertFalse(response.json["selectable_for_invoice"])
        self.assertFalse(response.json["financial_execution_enabled"])

    def test_unknown_future_sol_not_marked_inactive(self):
        self.allowed=True
        response=self.client.get("/api/invoice-gst/source-branch?sol=99999")
        self.assertEqual(response.status_code,200)
        self.assertFalse(response.json["matched"])
        self.assertEqual(response.json["status"],"SOURCE_SOL_NOT_YET_IN_MASTER")

    def test_data_provider_missing_fails_closed(self):
        self.allowed=True
        with patch.dict("os.environ", {"SBI_PRIVATE_SBI_MASTER_XLSX":""}):
            with self.assertRaisesRegex(SourceMasterUnavailable,
                                        "PRIVATE_SBI_MASTER_NOT_CONNECTED"):
                configured_source()
        with self.app.test_request_context():
            no_source=create_private_sbi_master_lookup_blueprint(
                can_read=lambda:True,can_create=lambda:False,
                source_lookup=lambda _: (_ for _ in ()).throw(
                    SourceMasterUnavailable("PRIVATE_SBI_MASTER_NOT_CONNECTED")
                )
            )
            self.assertIn("private_sbi_master_qa",no_source.name)

    def test_private_app_optin_and_no_financial_write(self):
        app=(ROOT/"staging/aws_login_v150/app.py").read_text()
        self.assertIn('SBI_PRIVATE_SBI_MASTER_LOOKUP_ENABLED',app)
        self.assertIn('SBI_PRIVATE_INVOICE_UI_ENABLED',app)
        self.assertIn('create_private_sbi_master_lookup_blueprint',app)
        api=(ROOT/"staging/aws_login_v150/private_sbi_master_qa.py").read_text()
        self.assertNotIn("INSERT INTO",api)
        self.assertNotIn("UPDATE sbi_",api)
        self.assertNotIn("psycopg",api)
        self.assertNotIn("firestore",api)
        self.assertIn(MASTER_PIN,api)
        ui=(ROOT/"dashboard_source/invoice_gst_ui.js").read_text()
        self.assertIn('source-branch?sol=',ui)
        self.assertIn(r'if(!/^\\d{5}$/.test(query))', ui)
        self.assertNotIn(r'if(!/^\\\\d{5}$/.test(query))', ui)
        self.assertIn('Not invoice-verified',ui)
        self.assertNotIn("new Option(candidate",ui)
        self.assertNotIn("branch.value=candidate",ui)
        self.assertNotIn("branch.value = candidate",ui)
        docker=(ROOT/"staging/private_multisite/Dockerfile.private_multisite_review").read_text()
        self.assertIn("private_sbi_master_qa.py",docker)
        self.assertIn("master_workbook_gate.py",docker)

if __name__=="__main__":
    unittest.main()
