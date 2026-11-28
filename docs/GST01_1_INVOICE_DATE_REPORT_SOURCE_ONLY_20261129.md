# GST-01.1 — Invoice-date-month GST register (isolated source proposal)

**Date:** 2026-11-29 IST  
**Status:** DRAFT SOURCE REVIEW — NO DEPLOYMENT / NO FINANCIAL WRITES  
**Parent owner decision:** #242  
**Base:** `release/sbi-bulk-report-readonly-20261121`  
**Scope:** Invoice/GST **read-only** Excel export selector; no reconciliation, source/master, vendor profile, signed document, production security or DB migrations.

## Business rule
Owner permits low-volume SBI shipments to be billed in a later consolidated invoice and wants the **internal monthly GST invoice register selected by the actual invoice date month**, not the constituent AWB/dispatch months. Owner says SBI commercially accepts this arrangement. This is **not** a determination of lawful invoice-issue deadlines, time of supply, tax-period liability or statutory GSTR-1 compliance; accountant review remains an independent gate.

## Report contract
- `GET /api/invoice-gst/gst.xlsx?month=YYYY-MM[&fy=YYYY-YYYY]` month means **invoice date month**. Optional FY must equal the requested invoice month financial year; invalid/mismatched request rejected before DB.
- SQL filters `invoice_date >= first day of requested month` and `invoice_date < first day of following month` (exclusive upper bound). It does **not** search by `service_month_key` or shipment date.
- Keep original 16 columns in their original positions. Column **Month** retains the *source service period* (e.g., `Sept To Oct 2026`); the requested invoice-date report period comes from query/filename/response header, **not** an unapproved overwrite of source Month.
- Each finalized, verified, uncancelled invoice is returned **once in its actual invoice-date month**, full value, regardless of original service-month range. Duplicate invoice numbers in a returned set fail closed.
- Cancelled invoices remain excluded; unverified/draft invoice export denied using existing `gst_row()` validation.
- Preserve old `fy` stored from the first service month. When `fy` differs from the invoice-date requested FY, return HTTP 409 `INVOICE_DATE_FY_POLICY_REVIEW_REQUIRED` rather than silently publishing a misleading `FY` column. Later cross-FY treatment needs an owner/accountant-approved report schema choice.
- Headers `X-GST-Period-Basis: INVOICE_DATE_MONTH` and `X-Service-Period-Preserved: true` describe report semantics without adding columns.
- Multi-month **invoice previews** and original AWB annexures are unchanged. Invoice finalization remains feature-locked; this PR cannot post, issue or reconcile a real invoice.

## Synthetic regression cases
1. September+October AWBs, invoice dated Nov 5: appears once in November, absent September and October, original service-period label retained.
2. February service, invoice dated March 28: March register only, untouched original service-period label.
3. Boundary dates (first/last of a month) included in correct month.
4. Cancelled invoices excluded; duplicate invoice records rejected.
5. Invalid month/contradictory FY rejected without DB access.
6. Invoice-date FY differs from stored service FY: explicit 409 hold.
7. Feature-disabled state refuses request without DB access.
8. Exact 16-column headers, amounts, duplicate SOL text fields, report-period marker.

## QA and release guard
- New `tests/test_gst01_invoice_date_report.py` exercises Flask route with a **strict fake SELECT-only cursor**. No real database/network, no real data, no external tax filing.
- `.github/workflows/sbi-gst01-invoice-date-offline-qa.yml` runs this one synthetic suite and Python syntax compile.
- Existing isolated combined QA `tests/test_invoice_gst_combined.py` updated to expect **invoice-date-month** export for its synthetic PostgreSQL data; its existing workflow, when triggered, uses **ephemeral synthetic invoice_qa PostgreSQL only**, never actual financial DB.
- This work must remain a **draft PR** until code review, accountant statutory compliance acceptance, recipient-master approvals, authenticated external QA, security and explicit owner release authorization.
- Do not enable `SBI_INVOICE_GST_FINALIZE_ENABLED`, deploy AWS, rewrite actual invoices, retroactively change GST filings, or mark any QA as a production acceptance.

```text
GST01_1_IMPLEMENTATION=ISOLATED_SOURCE_BRANCH_ONLY
GST01_1_INVOICE_MONTH_FILTER=INVOICE_DATE
GST01_1_SERVICE_PERIOD_COLUMN=UNCHANGED
GST01_1_CROSS_FY_ISSUANCE=FAIL_CLOSED_REVIEW
GST01_ACCOUNTANT_STATUTORY_SIGNOFF=PENDING
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```
