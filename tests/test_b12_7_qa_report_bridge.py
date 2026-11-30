"""B12.7 bridge offline tests: no AWS, credentials, network or financial data."""
import importlib.util
from pathlib import Path
from unittest import TestCase, main, mock

BRIDGE = Path(__file__).resolve().parents[1] / "staging/aws_login_v150/b12_7_qa_report_bridge.py"
spec = importlib.util.spec_from_file_location("b12_7_bridge", BRIDGE)
bridge = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(bridge)

class ReadOnlyBridgeTests(TestCase):
    def test_scrubs_raw_secrets_and_customer_values(self):
        output = "\n".join([
            "PGPASSWORD=example-private-value",
            "AWS_SECRET_ACCESS_KEY=example-private-value",
            "BANK_ACCOUNT_NUMBER=123456789012",
            "CUSTOMER_NAME=Sensitive Customer",
            "R31_STAGE1C_CATALOG_CHECK=COLLECTED",
            "OWNER_SCOPE_COLUMN=payments.tenant_id=NO",
            "SOURCE_SHA_INDEX_KEY=1:source_system",
        ])
        report = bridge.create_report("r31-stage1c", 0, output, "a"*64)
        body = bridge.json.dumps(report)
        for forbidden in ("PGPASSWORD", "AWS_SECRET", "BANK_ACCOUNT", "CUSTOMER_NAME", "Sensitive Customer", "123456789012"):
            self.assertNotIn(forbidden, body)
        self.assertEqual(report["safe_evidence"]["owner_columns"]["payments.tenant_id"], "NO")
        self.assertEqual(report["execution_status"], "DISCOVERY_PASS")
        self.assertEqual(report["complete_stage_certification"], "NOT_GRANTED")

    def test_missing_expected_signal_cannot_pass(self):
        report = bridge.create_report("r31-stage1c", 0, "R31_STAGE1C_SCHEMA_CONTRACT=REVIEW_REQUIRED", "a"*64)
        self.assertEqual(report["execution_status"], "REVIEW")

    def test_failed_script_cannot_pass(self):
        report = bridge.create_report("r31-stage1c", 3, "R31_STAGE1C_CATALOG_CHECK=COLLECTED", "a"*64)
        self.assertEqual(report["execution_status"], "FAILED")

    def test_stage1g_source_authorization_boundary_allowlist(self):
        raw = "\n".join([
            "R31_STAGE1G_PINNED_SOURCE_REVIEW=COLLECTED",
            "R31_STAGE1G_EXPLICIT_VIEWER_CLAIMS=YES",
            "R31_STAGE1G_HELPER_SCOPE_ARG=NO",
            "R31_STAGE1G_GATEWAY_BACKEND_FORWARD=YES",
            "R31_STAGE1G_EXPLICIT_USER_UID_FORWARD=NO",
            "R31_STAGE1G_EFFECTIVE_TENANT_ISOLATION=UNVERIFIED",
            "R31_STAGE1G_DEPLOYED_SOURCE_PARITY=NOT_TESTED",
            "R31_STAGE1G_SECURITY_CONTRACT=REVIEW_REQUIRED",
            "PRODUCTION_VIEW_SQL=DO_NOT_LEAK",
            "REAL_CUSTOMER=DO_NOT_LEAK"
        ])
        report = bridge.create_report("r31-stage1g", 0, raw, "a" * 64)
        self.assertEqual(report["execution_status"], "DISCOVERY_PASS")
        self.assertEqual(report["complete_stage_certification"], "NOT_GRANTED")
        self.assertEqual(report["safe_evidence"]["signals"]["R31_STAGE1G_HELPER_SCOPE_ARG"], "NO")
        self.assertNotIn("DO_NOT_LEAK", bridge.json.dumps(report))
        self.assertFalse(report["historical_qa_reuse_certified"])
        self.assertEqual(report["financial_apply"], "LOCKED")

    def test_stage1g_incomplete_source_audit_is_review(self):
        report = bridge.create_report("r31-stage1g", 0, "R31_STAGE1G_PINNED_SOURCE_REVIEW=COLLECTED", "a" * 64)
        self.assertEqual(report["execution_status"], "REVIEW")
        failed = bridge.create_report("r31-stage1g", 3, "R31_STAGE1G_PINNED_SOURCE_REVIEW=COLLECTED", "a" * 64)
        self.assertEqual(failed["execution_status"], "FAILED")

    def test_stage1f_safe_lexical_view_hints(self):
        output = "\n".join([
            "CURRENT_DATABASE=sbi_reconciliation_main",
            "PG_MAJOR=16",
            "VIEW_SCOPE_HINTS=invoice_financial_summary:WHERE=false:OWNER=false:TENANT=false:SOL_BRANCH=true:FIREBASE=false:SESSION=false",
            "VIEW_SCOPE_HINTS=payment_financial_summary:WHERE=true:OWNER=true:TENANT=false:SOL_BRANCH=true:FIREBASE=false:SESSION=true",
            "R31_STAGE1F_LEXICAL_HINTS=COLLECTED",
            "R31_STAGE1F_SECURITY_CONTRACT=MANUAL_REVIEW_REQUIRED",
            "R31_STAGE1F_VIEW_DEFINITIONS_DISCLOSED=NO",
            "PRIVATE_VIEW_SQL=DO_NOT_LEAK",
            "AWS_SECRET_ACCESS_KEY=DO_NOT_LEAK",
        ])
        report=bridge.create_report("r31-stage1f",0,output,"a"*64)
        self.assertEqual(report["execution_status"],"DISCOVERY_PASS")
        self.assertEqual(len(report["safe_evidence"]["view_scope_hints"]),2)
        self.assertFalse(report["safe_evidence"]["view_scope_hints"]["invoice_financial_summary"]["owner_token"])
        self.assertTrue(report["safe_evidence"]["view_scope_hints"]["payment_financial_summary"]["session_token"])
        self.assertNotIn("DO_NOT_LEAK",bridge.json.dumps(report))
        self.assertNotIn("PRIVATE_VIEW_SQL",bridge.json.dumps(report))
        self.assertEqual(report["complete_stage_certification"],"NOT_GRANTED")

    def test_stage1f_incomplete_or_unapproved_safety_signal(self):
        output="R31_STAGE1F_LEXICAL_HINTS=COLLECTED"
        self.assertEqual(bridge.create_report("r31-stage1f",0,output,"a"*64)["execution_status"],"REVIEW")
        valid = "\n".join([
            "VIEW_SCOPE_HINTS=invoice_financial_summary:WHERE=true:OWNER=false:TENANT=false:SOL_BRANCH=false:FIREBASE=false:SESSION=false",
            "VIEW_SCOPE_HINTS=payment_financial_summary:WHERE=true:OWNER=false:TENANT=false:SOL_BRANCH=false:FIREBASE=false:SESSION=false",
            "R31_STAGE1F_LEXICAL_HINTS=COLLECTED",
            "R31_STAGE1F_SECURITY_CONTRACT=MANUAL_REVIEW_REQUIRED",
            "R31_STAGE1F_VIEW_DEFINITIONS_DISCLOSED=YES",
        ])
        self.assertEqual(bridge.create_report("r31-stage1f",0,valid,"a"*64)["execution_status"],"REVIEW")
        self.assertEqual(bridge.create_report("r31-stage1f",5,valid,"a"*64)["execution_status"],"FAILED")

    def test_stage1e_view_security_dependency_allowlist(self):
        rows = [
            "CURRENT_DATABASE=sbi_reconciliation_main",
            "PG_MAJOR=16",
            "VIEW_OWNER_FLAGS=invoice_financial_summary:SUPERUSER=false:BYPASSRLS=false:READER_IS_OWNER=false",
            "VIEW_OWNER_FLAGS=payment_financial_summary:SUPERUSER=false:BYPASSRLS=false:READER_IS_OWNER=false",
            "VIEW_RELATION_COUNTS=invoice_financial_summary:KNOWN=2:OTHER=4",
            "VIEW_RELATION_COUNTS=payment_financial_summary:KNOWN=1:OTHER=3",
            "VIEW_FUNCTION_DEP_COUNT=invoice_financial_summary:0",
            "VIEW_FUNCTION_DEP_COUNT=payment_financial_summary:1",
            "READER_SCHEMA_USAGE=true",
            "R31_STAGE1E_DEPENDENCY_METADATA=COLLECTED",
            "VIEW_SQL=DO_NOT_PUBLISH",
            "AWS_SECRET_ACCESS_KEY=DO_NOT_PUBLISH",
        ]
        report=bridge.create_report("r31-stage1e", 0, "\n".join(rows), "0"*64)
        self.assertEqual(report["execution_status"], "DISCOVERY_PASS")
        self.assertEqual(report["safe_evidence"]["view_relation_counts"]["payment_financial_summary"]["other"], 3)
        self.assertFalse(report["safe_evidence"]["view_owner_flags"]["invoice_financial_summary"]["reader_is_owner"])
        self.assertEqual(report["safe_evidence"]["signals"]["READER_SCHEMA_USAGE"], "true")
        self.assertNotIn("DO_NOT_PUBLISH", bridge.json.dumps(report))
        self.assertEqual(report["complete_stage_certification"], "NOT_GRANTED")

    def test_stage1e_missing_object_metadata_is_review(self):
        report=bridge.create_report("r31-stage1e", 0, "R31_STAGE1E_DEPENDENCY_METADATA=COLLECTED", "0"*64)
        self.assertEqual(report["execution_status"], "REVIEW")

    def test_stage1d_catalog_metadata_allowlist(self):
        rows = [
            "R31_STAGE1D_DEPENDENCY_METADATA=COLLECTED",
            "OWNER_PRIVATE_NAME=DO_NOT_LEAK",
            "PGPASSWORD=DO_NOT_LEAK",
            "RELATION_GRANTS=import_batches:SELECT=true:INSERT=false:UPDATE=false:DELETE=false",
            "RELATION_GRANTS=payment_source_rows:SELECT=true:INSERT=false:UPDATE=false:DELETE=false",
            "RELATION_GRANTS=payments:SELECT=true:INSERT=false:UPDATE=false:DELETE=false",
            "RELATION_GRANTS=invoice_financial_summary:SELECT=true:INSERT=false:UPDATE=false:DELETE=false",
            "RELATION_GRANTS=payment_financial_summary:SELECT=true:INSERT=false:UPDATE=false:DELETE=false",
            "VIEW_OPTIONS=invoice_financial_summary:INVOKER=false:BARRIER=false",
            "VIEW_OPTIONS=payment_financial_summary:INVOKER=false:BARRIER=false",
            "POLICY_COUNT=import_batches:0",
            "POLICY_COUNT=payment_source_rows:0",
            "POLICY_COUNT=payments:0",
            "SOURCE_FK_COUNT=2",
            "TARGET_FK_COUNT=5",
            "OWNER_MAPPING_NAME_CANDIDATES_COUNT=0",
        ]
        report=bridge.create_report("r31-stage1d",0,"\n".join(rows),"f"*64)
        self.assertEqual(report["execution_status"],"DISCOVERY_PASS")
        self.assertEqual(report["safe_evidence"]["policy_counts"]["payments"],0)
        self.assertFalse(report["safe_evidence"]["access_grants"]["payments"]["insert"])
        self.assertNotIn("DO_NOT_LEAK",bridge.json.dumps(report))
        self.assertEqual(report["complete_stage_certification"],"NOT_GRANTED")

    def test_stage1d_missing_catalog_entries_is_review_not_pass(self):
        report=bridge.create_report("r31-stage1d",0,"R31_STAGE1D_DEPENDENCY_METADATA=COLLECTED","f"*64)
        self.assertEqual(report["execution_status"],"REVIEW")

    def test_index_unknown_expression_not_transmitted(self):
        safe = bridge.extract_safe("SOURCE_SHA_INDEX_KEY=1:lower(private_customer_name)")
        self.assertEqual(safe["source_sha_index_keys"], [])

    def test_public_github_destination_denied_without_put(self):
        report = bridge.create_report("r31-stage1c", 0, "R31_STAGE1C_CATALOG_CHECK=COLLECTED", "a"*64)
        with mock.patch.object(bridge, "token_from_file", return_value="test-only"), \
             mock.patch.object(bridge, "api_request", return_value={
                 "private": False, "visibility": "public",
                 "full_name": "owner/public-project", "archived": False
             }) as api:
            with self.assertRaisesRegex(RuntimeError, "REPORT_DESTINATION_NOT_PRIVATE"):
                bridge.publish_private("owner/public-project", "/not-used", report)
            self.assertEqual(api.call_count, 1)
            self.assertEqual(api.call_args.args[0], "GET")

    def test_private_github_destination_requires_explicit_token(self):
        with self.assertRaisesRegex(RuntimeError, "INVALID_PRIVATE_REPOSITORY"):
            bridge.publish_private("not_a_valid_repo", "/not-used", {})

if __name__ == "__main__":
    main()
