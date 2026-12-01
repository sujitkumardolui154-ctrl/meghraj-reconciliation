"""No active/inactive partition: source mapping available on demand."""
import importlib.util
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
PATH=ROOT/"staging/invoice-gst/u5j28c_full_master_lookup.py"
spec=importlib.util.spec_from_file_location("u5j28c_lookup",PATH)
mod=importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

def synthetic():
    return {
        "canonical_count":1484,
        "candidates":[
            {"SOL ID":"00004","Official Branch Name":"Example Alpha",
             "source_row":2,"Billing Location (Most Frequent)":"",
             "Billing Location Selection Status":"No billing location found"},
            {"SOL ID":"00022","Official Branch Name":"Example Beta",
             "source_row":3,"Billing Location (Most Frequent)":"Kolkata",
             "Billing Location Selection Status":"Highest frequency selected"},
            {"SOL ID":"00029","Official Branch Name":"Example Gamma",
             "source_row":4,"Billing Location (Most Frequent)":"Howrah",
             "Billing Location Selection Status":"Highest frequency selected"}
        ],
        "issues":[{"row":4,"code":"ALIAS_POINTS_TO_MULTIPLE_SOL"}],
    }

class FullMasterLookupQA(unittest.TestCase):
    def test_unmapped_branch_remains_retrievable_for_future_invoice(self):
        a=mod.lookup_source_mapping(synthetic(),"00004")
        self.assertTrue(a["matched"])
        self.assertFalse(a["verified"])
        self.assertEqual(a["status"],"SOURCE_LOCATION_NOT_MAPPED_YET")
        self.assertIsNone(a["billing_location_candidate"])

    def test_available_mapping_picked_up_without_auto_approval(self):
        a=mod.lookup_source_mapping(synthetic(),"00022")
        self.assertTrue(a["matched"])
        self.assertEqual(a["billing_location_candidate"],"Kolkata")
        self.assertEqual(a["status"],"SOURCE_LOCATION_CANDIDATE_UNVERIFIED")
        self.assertFalse(a["verified"])

    def test_conflicted_mapping_not_autoselected(self):
        a=mod.lookup_source_mapping(synthetic(),"00029")
        self.assertTrue(a["matched"])
        self.assertEqual(a["status"],"SOURCE_CONFLICT_REVIEW_REQUIRED")
        self.assertIsNone(a["billing_location_candidate"])

    def test_future_new_sol_not_blacklisted_as_inactive(self):
        a=mod.lookup_source_mapping(synthetic(),"99999")
        self.assertEqual(a["status"],"SOURCE_SOL_NOT_YET_IN_MASTER")
        self.assertFalse(a["matched"])

    def test_nontext_or_ambiguous_sol_not_normalized(self):
        a=mod.lookup_source_mapping(synthetic(),22)
        self.assertEqual(a["status"],"SOURCE_SOL_FORMAT_REVIEW_REQUIRED")
        b=mod.lookup_source_mapping(synthetic(),"22")
        self.assertEqual(b["status"],"SOURCE_SOL_FORMAT_REVIEW_REQUIRED")

    def test_source_master_must_be_complete(self):
        with self.assertRaisesRegex(ValueError,"FULL_MASTER_REFERENCE_REQUIRED"):
            mod.lookup_source_mapping({"canonical_count":42}, "00022")

    def test_no_mutation_of_full_master(self):
        data=synthetic()
        before=[dict(x) for x in data["candidates"]]
        mod.lookup_source_mapping(data, "00004")
        mod.lookup_source_mapping(data, "00022")
        self.assertEqual(before,data["candidates"])

if __name__=="__main__":
    unittest.main()
