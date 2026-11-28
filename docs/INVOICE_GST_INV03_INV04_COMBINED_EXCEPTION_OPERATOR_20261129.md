# INV-03 row-level exceptions + INV-04 PDF/GST reference gate
Date: 2026-11-29. Workstream: SBI Invoice Creation & GST Report ONLY.

## Evidence reused before development
PR #235 exact head `a85cc51bee18ecd6375815f6ca51d1d183b7807d` previously has six completed green GitHub workflows: Invoice/GST combined isolated run #46144973883, combined readiness targeted #46144973940, selective module QA #46144973895, AWS preview safety #46144973905, Railway safety #46144973944 and synthetic migration safety #46144974014. Those exact-SHA results are NOT live staging approval. This new source-only operator review requires only focused new tests.

## Real private operator audit already reported (not retested in public CI)
Approved workbook `SBI_SOL_Branch_Master_FINAL.xlsx` SHA256 `ba90aa8320a3283debe059be9cd6dd3083795782b13874d9823329f2185de3e0`:
- Canonical rows: 1484; candidates: 1484; supplementary review rows excluded: 19.
- Issue occurrences: 932 = invoice-generation location not proven 917 + missing address 2 + invalid pincode text 5 + multi-SOL alias 8. An issue occurrence is not a distinct branch.
- Workbook remains `WORKING_REVIEW_NOT_APPROVED_FOR_AUTOMATIC_IMPORT`. No candidate is independently approved by this audit.
Approved six-page reference PDF SHA256 `631bfbcb15c4db3edca61f953bbe3f2e865dac370ff0f437cf443afacb111495`, design reference only. Original private vendor ZIP currently unavailable. Do NOT substitute a preview/logo or manufacture vendor legal details.

## New reviewed source-only operator command
On authorized AWS isolated QA, in a new git worktree with this PR head, install isolated `pypdf>=5,<7` alongside already installed `openpyxl>=3.1,<4`. Run:

```bash
"$HOME/sbi-invoice-gst-qa-review/.venv-invoice-qa/bin/python" \
  scripts/sbi_invoice_gst_inv03_inv04_private_review.py \
  --source-xlsx "$HOME/sbi-invoice-private-qa/SBI_SOL_Branch_Master_FINAL.xlsx" \
  --approved-pdf "$HOME/sbi-invoice-private-qa/Meghraj_Express_MXP18430_Corrected_Full_Header_Invoice.pdf" \
  --private-output-dir "$HOME/sbi-invoice-private-qa"
```

Exact input SHA256s are pinned inside the script; no option overrides them. Output requires an already existing owner-only (0700) private folder. Writes two **new** files with 0600 permissions and refuses to overwrite existing review evidence:
- `inv03_inv04_<sha12>_exception_rows.csv`: `Clean Branch Master` worksheet row number + issue code, with `PENDING_REVIEW` and blank reviewer/evidence/correction/date fields. **No branch names, customer addresses, SOL values or aliases in the exception CSV.** Use the original workbook to inspect each referenced source row privately.
- `inv03_inv04_<sha12>_aggregate.json`: private aggregate counts, strict source status, approved PDF digest + six-page PDF structural check, synthetic 16-column GST contract and tax arithmetic checks, explicit pending gates; no source customer rows.

### What INV-04 this actually tests
- The private original PDF is exact owner-approved bytes AND has the expected six pages, using pypdf.
- The live source invoice core's fixed 16-column header contract, duplicated SOL positions, 9% CGST/SGST and rounded totals are checked on a **synthetic** invoice; multi-month reporting remains `MULTI_MONTH_REVIEW_REQUIRED`. This does **not** create/finalize the invoice, generate an XLSX, or compare real DB PDF output to the reference.

### What remains BLOCKED
- All 932 master issue occurrences require independent row-level review, especially 917 missing invoice generation locations; the script cannot approve or infer any missing recipient, legal address, billing location or SOL.
- Independent validated vendor/logo ZIP and private vendor database profile; real PDF renderer parity cannot pass without this and an authorized signed-in isolated `invoice_qa` staging environment.
- Actual XLSX exported from a verified isolated invoice vs source, tax attribution/multi-month GST policy, and creator/viewer/CSRF/tenant HTTP acceptance. Separate database/reconciliation/deployment workstreams own their dependencies.
- Production invoice finalization, settlement/payment allocation and GST filing remain locked.

## Safety and QA
Public GitHub contains only script, synthetic unit tests, workflow and this procedure; **never** upload the downloaded private workbook, real PDF, generated review CSV or report to public GitHub. No new PostgreSQL tables, migrations, Firebase credentials, AWS deployment, external network calls or financial writes. New test workflow is targeted and offline; its PASS does not authorize live operations. Financial Apply LOCKED; Production Release BLOCKED.
