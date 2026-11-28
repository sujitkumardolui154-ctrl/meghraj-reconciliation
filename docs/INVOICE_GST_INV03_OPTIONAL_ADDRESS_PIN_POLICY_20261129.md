# INV-03 address/PIN optional review policy — owner instruction 29 Nov 2026

**Scope:** Invoice/GST master-source review, exception queue and read-only QA; not a production tax invoice schema release.

## Owner's requested classification

- A missing branch-master Address is **NO ADDRESS**.
- A missing or unverified/non-six-digit branch-master Pincode is **NO PIN CODE**.
- Neither finding is a blocker for *master identity review*, and neither requires fabricated address/PIN or correction evidence.
- Original master workbook must remain byte-for-byte unchanged; no update to private database or invoice records.
- A branch's SOL, proper client name, approved GSTIN, branch identity and Invoice Generate Location remain independent checks. No change to the 917 location-not-proven occurrences or eight alias conflicts.

The previous 932 issue occurrences included 2 missing addresses and 5 PIN-format notices. After reclassification:
- **925 blocking review occurrences**: 917 unverified invoice-generation locations and 8 alias/SOL conflicts
- **7 informational records**: NO ADDRESS (2) and NO PIN CODE (5)
Issue counts are occurrences, not guaranteed unique branches. The source master is still **WORKING REVIEW — NOT FINAL**.

## Implemented code behavior

- `staging/invoice-gst/master_workbook_gate.py`: Address and Pincode columns no longer required for master-review parsing. Missing/invalid values produce `optional_notices` and `optional_notice_counts`, not review `issues`. Candidate row statuses explicitly say NO ADDRESS / NO PIN CODE; raw source values are never invented or overwritten.
- `scripts/sbi_invoice_gst_inv03_inv04_private_review.py`: new `inv03_inv04_policy_v2_<sha>_exception_rows.csv` has only remaining blocking review occurrences; separate `..._optional_address_pin.csv` contains source row references and NO ADDRESS / NO PIN CODE with severity INFORMATIONAL. Revised aggregate JSON totals are included. New filenames prevent overwriting historical 932-case CSV/JSON.
- Prior GitHub Invoice/GST QA on old commit is reused when applicable; code changes have their own targeted tests.

## Important invoice compliance boundary

The *branch-master Address/Pincode* reviewed here are not identical to the registered recipient address that may be legally required on a tax invoice. India's CGST Rule 46(d) generally calls for a registered recipient's name, address and GSTIN on a tax invoice. The bank-specific Rule 54 invoice-address exemption concerns invoices **issued by a banking company** for its banking services, not automatically invoices **issued to SBI by Meghraj Express**.

Therefore **this PR does not remove the registered recipient address from legally finalized tax invoices**, does not change the owner-approved PDF layout or vendor legal header, and does not allow unapproved addressless finalization. If a different recipient address is required for tax compliance, it must come from an approved source independent of the optional branch-master postal fields. Pincode is not a dedicated field in the existing 16-column GST export.

## Operator command (after reviewed SHA checkout)

Use the exact source XLSX and approved PDF already SHA-verified in the private AWS folder; `pypdf` and `openpyxl` must be installed in the isolated QA venv. Run the private review again **from this PR's new script version**; unlike the original review, it creates new `policy_v2` filenames so existing records remain intact.

Do not import the `NO ADDRESS` or `NO PIN CODE` labels into a true address/PIN field. They are *review metadata only*. Do not make external HTTP, database writes, financial allocations, invoice finalizations, or GST filing part of this step.

**Database Management, Reconciliation Engine, Deployment workstreams remain separate. Financial Apply LOCKED. Production Release BLOCKED.**
