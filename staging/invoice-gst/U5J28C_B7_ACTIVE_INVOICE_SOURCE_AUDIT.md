# U5J.28C-B7 — Determine SBI branches with ACTUAL Meghraj invoice transactions

## Input/source boundaries

This program reads two explicit private local XLSX paths:

- **SBI master**: historical approved-file SHA256 exactly
  `ba90aa8320a3283debe059be9cd6dd3083795782b13874d9823329f2185de3e0`,
  1,484 canonical references, **never automatically approved**.
- **Actual invoice source**: owner-chosen original `Invoice Details.` XLSX.
  The original R24 layout is **34 columns A:AH**, with F Invoice Date,
  G SOL, H Client Name, J Invoice No, K:N amounts, D Invoice Generate Location.
  A 35-column source with the explicitly approved extra Branch Code in I
  shifts invoice number to K and totals to L:O. All tested headers must
  match exactly. The **53-column model sheet is not accepted** by this
  intake and must not be silently interpreted by position.

Historical R25 evidence counted **14,007 original invoice rows and 13,873
cleaned invoice rows**, but these are *prior audit findings only*, **not**
a guarantee that the file selected on AWS is that version.

## Logic

- Count an active branch **only if it appears in an actual invoice-number
  row**, with an EXACT five-character text SOL already in the master.
- Missing or numeric SOLs, duplicate invoice numbers and missing invoice
  generation location are classified as review exceptions (`Invalid Error`
  preview); never auto-pad or fix historical source.
- Source client-name mismatch and alias collision are separate review flags,
  not silent auto-rewrites. A present generation location is not legal proof:
  it must be independently reviewed before issuance/finalization.
- The entire 917 no-location SBI reference population is **not a blocker**;
  unused branches do not create GST rows.
- This tool does **not** generate final invoices or GST reports, and does
  not prove source financial completeness, invoice tax, legal recipient
  address or ownership. Private output retains row/invoice identifiers
  only on approved owner-controlled AWS storage; terminal output is
  aggregate counts plus source SHA, no customer rows.

## Private-only execution example

Use a verified existing nonpublic Docker image with openpyxl. Mount:
- `/qa`: this branch's `staging/invoice-gst` source, **read-only**
- `/qa-data/master.xlsx`: the pinned SBI master, **read-only**
- `/qa-data/invoices.xlsx`: the operator-selected original invoice source,
  **read-only** (do not select financial output or reconciled writer)
- `/review`: a private `0700` directory, writable only when exporting CSV

Then run:
```
python /qa/u5j28c_b7_active_invoice_source_audit.py \
  --master-xlsx /qa-data/master.xlsx \
  --invoice-xlsx /qa-data/invoices.xlsx \
  --private-review-output /review/SBI_U5J28C_B7_ACTIVE_INVOICE_MAPPING_REVIEW.csv
```

Without `--private-review-output`, only aggregate output is produced and
the container can remain read-only. Source workbook is hashed and may
require owner authorization before any subsequent import.

## Additional gates

- Pin/approve the selected original invoice source SHA, not merely its name.
- Independently verify selected active SOL/name/invoice-generation location/
  GSTIN and recipient address. Map all actual invoices in scope, not all
  bank branches.
- Build separate read-only historical original-invoice adapter to populate
  the 16-column GST issued-date report with source-backed errors. The current
  isolated `invoice_qa` has zero invoices; scanning source does not insert.
- Report HTTP 403 tracked in Issue #249; historical source, access and
  permissions still not connected.
- Vendor/logo approved ZIP still missing from AWS.

**No source workbook modification. No PostgreSQL connection. No bank data in
GitHub, CI logs or stdout. Financial Apply LOCKED, invoice/credit finalization
LOCKED, production release BLOCKED.**
