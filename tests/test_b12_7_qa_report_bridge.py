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
