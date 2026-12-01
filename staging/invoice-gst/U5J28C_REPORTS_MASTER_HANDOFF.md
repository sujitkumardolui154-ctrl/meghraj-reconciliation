# U5J.28C-B / R1 — Private master intake + Reports HTTP 403 source remediation

## Current AWS evidence (29 Nov 2026)

- `invoice_qa`: 9/9 expected objects; 6/6 vendor header columns, 5/5 immutability triggers, verified SOL index PASS. **No source rows imported.**
- All three AWS SBI master files match historical pinned digest. Workbook status **WORKING REVIEW — NOT FINAL**; no mass import.
- Vendor ZIP with original logo not present in AWS. Approved PDF hash verified separately.
- Private Reports web UI displays **Report unavailable (HTTP 403)**. `staging/aws_login_v150/app.py` provides the cards but only an API catchall with 403; production gateway / read-only export routes are **not** connected.

## Code changes (QA source only)

- Add opt-in `SBI_PRIVATE_REPORTS_QA_ENABLED=1` to register explicit GET-only
  `/api/reports` and `/api/reports/{unpaid,ok,error-value,balance-review}.csv` endpoints.
  Actual report data **cannot** be read before a separately approved, owner-scoped
  provider is connected; the current app supplies none, so fully authorized
  users receive **503 REPORT_DATA_SOURCE_NOT_CONNECTED**, not a misleading 403.
  Users missing verified Firebase `sbi_report_viewer` receive **403**.
  No role bypass; Firebase session validation remains outside the blueprint.
- Adjust Reports UI message to distinguish missing permission and missing
  approved backend; never enable export buttons without valid v1.4.2 metadata.
- Restore the historically reviewed source-master gate in the QA source tree,
  with small `u5j28c_master_source_readonly.py` preflight using original pinned
  SHA. Returns safe aggregate counts only; does not export customer names or rows.
- Preserve the GST issue-date correction from PR #248 and separate Invoice &
  Credit Note top-level UI.

## AWS operator: read-only master verification only

After fetching THIS branch to a detached worktree, from Ubuntu shell:
```bash
QA="/home/ubuntu/sbi-invoice-private-qa/.venv-u5j28/bin/python"
SRC="/home/ubuntu/sbi-invoice-u5j28c/staging/invoice-gst"
"$QA" "$SRC/u5j28c_master_source_readonly.py" "/home/ubuntu/SBI_SOL_Branch_Master_FINAL.xlsx"
```

If the QA venv does not contain openpyxl, stop; do not globally pip-install.
The vendor private ZIP must be independently recovered and verified before import.

## Outstanding blockers

1. Independently approve individual branch customer/SOL/address/generation
   location/GSTIN evidence; no automatic verified status.
2. Recover pinned vendor assets incl. original logo (do not synthesize
   bank/Tax IDs from PDF or claim a cropped logo as the original).
3. Approve source of legacy v1.4.2 report data, exact approved 53 headers,
   source freshness, company/owner access boundaries, and CSV export policy;
   then connect a **separate read-only** provider. Login and Failure Report
   stay unavailable until their audit-log definitions and access are approved.
4. Signed-in two-user QA + rollback + isolated access verification before
   changing private Tailscale route. No live route changed by this PR.

**Locks:** Financial Apply=LOCKED; invoice/credit note finalization=LOCKED;
production release=BLOCKED. No database changes or production deploy.

## B5 — First 42-row private review roster

The six flags in the source workbook are `915 / 447 / 68 / 46 / 6 / 2`.
Four of the 46 `OK` rows overlap with alias conflicts, leaving **42**
nonconflicted `OK` source records for **human review only**. They are
**not** verified data or approved invoice-generation addresses.

To create a private 0600 CSV on AWS, never committed to GitHub:
```bash
umask 077
mkdir -p /home/ubuntu/sbi-invoice-private-qa/reviewer-evidence
chmod 0700 /home/ubuntu/sbi-invoice-private-qa/reviewer-evidence
# Operator runs the pinned, offline, non-root Docker image with:
# /qa = read-only GitHub staging/invoice-gst directory
# /qa-data/master.xlsx = read-only matching SBI master workbook
# /review = writable private folder only
python /qa/u5j28c_b5_private_review_roster.py \
  --source-xlsx /qa-data/master.xlsx \
  --private-output /review/SBI_U5J28C_B5_PENDING_INDEPENDENT_REVIEW.csv
```
No database access, network, master overwrite, financial apply or auto status
changes. The reviewed rows must separately supply proper client name, invoice
branch, invoice generation location, recipient title/address, GSTIN/client class,
reviewer/evidence/approval. A blank approval cell is not an authorization.
Preserve leading-zero SOL IDs as TEXT in Excel. The 447 `NO ALTERNATE ALIAS`
rows are second-priority review, not necessarily invalid.
