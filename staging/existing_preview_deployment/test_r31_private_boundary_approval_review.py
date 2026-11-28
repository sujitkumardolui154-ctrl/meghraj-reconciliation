"""R31 trust-boundary approval package source-only tests, no runtime calls."""
from __future__ import annotations
from copy import deepcopy
from pathlib import Path
import importlib.util
import json
import unittest

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location(
    "r31_boundary_guard",
    HERE/"verify_r31_private_boundary_approval_review.py",
)
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

class ApprovalReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.obj=json.loads(m.REG.read_text("utf-8"))
        cls.pkg=m.PKG.read_text("utf-8")
        cls.route=m.ADAPTER.read_text("utf-8")

    def test_unapproved_record_is_valid_review_package_only(self):
        self.assertTrue(m.pending_review(self.obj,self.pkg,self.route))
        self.assertTrue(m.validate_register_core(self.obj,self.pkg))
        self.assertEqual(self.obj["financial_apply"],"LOCKED")
        self.assertEqual(self.obj["production_release"],"BLOCKED")

    def test_no_approval_can_be_inferred_by_flipping_flags(self):
        for section,key,changed in (
            (None,"financial_apply","UNLOCKED"),
            (None,"production_release","APPROVED"),
            (None,"approvals_are_not_inferred_from_source_or_ci",False),
            ("architecture","approved","B_PRIVATE_SAME_HOST_RLS_BROKER"),
            ("architecture","decision_status","APPROVED"),
            ("architecture","broker_source_implemented",True),
            ("runtime_state","broker_deployed",True),
            ("runtime_state","existing_login_connected_to_qa_db",True),
            ("runtime_state","synthetic_fixtures_authorized",True),
            ("runtime_state","real_https_tenant_rls_tested",True),
        ):
            obj=deepcopy(self.obj)
            if section is None:
                obj[key]=changed
            else:
                obj[section][key]=changed
            with self.subTest(section=section,key=key):
                self.assertFalse(m.pending_review(obj,self.pkg,self.route))

    def test_any_gate_cannot_be_silently_marked_approved(self):
        for key in m.EXPECTED_GATES:
            obj=deepcopy(self.obj)
            obj["gates"][key]="APPROVED"
            with self.subTest(key=key):
                self.assertFalse(m.pending_review(obj,self.pkg,self.route))

    def test_target_and_host_are_pinned(self):
        obj=deepcopy(self.obj)
        obj["existing_login_url"]="https://new-broker.example.invalid/login"
        self.assertFalse(m.pending_review(obj,self.pkg,self.route))

    def test_package_must_explicitly_deny_authorization(self):
        pkg=self.pkg.replace(
            "**This document requests approval; it does not grant any of it.**","")
        self.assertFalse(m.pending_review(self.obj,pkg,self.route))

    def test_direct_db_candidate_is_not_mislabeled_as_broker(self):
        without=self.route.replace("_binding_for_uid(user.uid)","retired_direct_lookup")
        self.assertFalse(m.pending_review(self.obj,self.pkg,without))
        self.assertIn("read_tenant_source_only(user,limit=3)",self.route)

    def test_financial_locks_and_same_origin_always_required(self):
        for field,value in (("domain_purchase_authorized",True),
                            ("platform_change_authorized",True)):
            obj=deepcopy(self.obj)
            obj[field]=value
            with self.subTest(field=field):
                self.assertFalse(m.pending_review(obj,self.pkg,self.route))

if __name__=="__main__":
    unittest.main()
