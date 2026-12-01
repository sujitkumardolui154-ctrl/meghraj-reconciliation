# B12.5 — Invoice & Credit Note read-only UI, Bulk Invoice Export release gates

## CURRENT APPROVAL
- UI navigation and local draft entry can be displayed for review.
- Export/lookup/save/finalization remain disabled until independent QA and explicit release approval in a separate working session.
- No database reads, writes, invoice-number issuance or financial allocations are implemented by this UI-only deployment.
- Existing Reports and Database Update, original Control Tower, Firebase login, Caddy and Financial Apply lock must remain unaffected.

## BULK INVOICE EXPORT CONTRACT
- Filters: exact verified invoice numbers (multiple), invoice generation/issue date range, month with explicit issue-month or billing-service-month basis.
- Only saved, finalized invoices from an authorized, approved read-only source are eligible; fail closed for missing, invalid, unauthorized, duplicate or conflicting records.
- PDF: each invoice's **approved Meghraj Express tax invoice PDF format** with complete original AWB annexure. Offer one combined PDF or a ZIP of individual PDFs. Page order and pagination must preserve invoice/annexure pairing.
- XLSX: one workbook, **one worksheet per invoice** in selected/sorted order, headed by the same approved invoice identity/header/tax and terms layout, followed by that invoice's complete AWB annexure.
- Worksheet 1 = first invoice; worksheet 2 = second; etc. Worksheet tab name must be the exact invoice number when valid (Excel 31-char limit, forbidden []:*?/\\ and duplicate names); where invalid, fail closed for template review rather than silently rename. This is invoice numbering, not credit-note numbering.
- Preserve approved invoice logo, sender/legal footer, recipient/SOL/GSTIN, invoice number/date, From–To bill period, service-month display, SAC/taxable/CGST/SGST/grand total and signature formatting, and complete annexure with all rows.
- PDF and Excel must reconcile against the same immutable finalized invoice data and annexure hash; no recalculation drift, fabricated records or row omissions.
- Reject unmatched or conflicting invoices, invalid date ranges, impossible service months, missing annexures, unapproved template revisions, inaccessible sources, and sheet-name collisions.
- Generate no files from preview-only user-entered invoice numbers; preview only displays planned worksheet order.

## RELEASE GATES — ALL PENDING
1. Identify and pin the explicitly approved invoice-and-annexure PDF template with source identity and SHA256, plus independently signed off Excel style equivalence. Synthetic INV04 QA samples are not production approvals.
2. Obtain approved read-only invoice and annexure retrieval, immutable version IDs and access-control checks; no financial writes.
3. QA filtering by exact invoice numbers, invoice issue dates and clearly specified service months; protect cross-year periods and duplicate invoices.
4. Independently check single and bulk PDFs (layout fidelity, correct page order, original invoice and annexure pairing).
5. Independently check XLSX every-invoice worksheet name, indexed position, layout parity, amount/tax parity, annexure completeness and Excel sheet constraints.
6. Check permission isolation, redaction, response headers, download authorization, audit requirements, negative tests, empty results, rollback and no changed existing Reports.
7. Approve separate feature-specific export gate; only then wire buttons to verified endpoints. Do not implicitly unlock any invoice/credit-note finalization, GST filing, cancellation or Financial Apply.

## UI state
- Invoice/Credit Note input fields: editable locally for layout exploration; action buttons disabled.
- Bulk Invoice Export: filters and worksheet *allocation preview* usable locally; PDF, XLSX and combined exports disabled.
- Current public release: preview only, Financial Apply LOCKED, no DB writes.
