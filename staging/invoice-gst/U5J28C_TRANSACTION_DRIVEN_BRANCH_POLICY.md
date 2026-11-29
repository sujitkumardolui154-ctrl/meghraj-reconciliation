# U5J.28C-B6 — Owner-approved transaction-driven SBI branch rule (29 Nov 2026)

The master is the **complete 1,484 SBI branch directory**, not an invoice
transaction list. A blank historic billing location does not establish an error
if the branch was never invoiced by Meghraj Express.

## Revised rules

1. Keep all branch/SOL reference rows. Do not require billing location for
   unused master entries. Reclassify the 917 no-location findings as the
   informational notice `LOCATION_UNMAPPED_REFERENCE_ONLY` (still not
   automatically verified). The remaining 8 master-level issue findings are
   alias conflicts spanning 5 rows.
2. Only for an ACTUAL invoice or transaction, validate official branch name,
   correct SOL, customer identity/GSTIN, legal recipient address and the
   invoice-generation location against independently authorized evidence.
   Missing or contradictory location = **Invalid Error**; do not guess,
   auto-populate or finalize an invalid new invoice.
3. An **already-issued invoice** with a verified outstanding mapping error
   must not disappear from the invoice-issue-month GST review export. Mark
   column 15 **Error / Verification Flags** as exactly `Invalid Error` and
   retain all other original 16-column fields; export is for review, NOT filing
   until cleared. The backend emits `X-GST-Invalid-Error-Rows`; UI warns.
4. **No invoice/no transaction = no GST row.** A blocked attempt with no
   finalized invoice cannot be invented as an issued invoice. A separately
   reviewed exception-source adapter is needed to report pre-issuance errors.
5. Preserve original source service period separately. GST Month/FY follow
   **Invoice Date**. The old B5 fixed batch of 42 "OK" rows is OPTIONAL; focus
   verified data review on **branches that actually generated invoices**.

## Scope & limitations

Code correction is confined to GitHub **QA source**. The live AWS image is
unchanged. The source reader for existing historical invoices and any process
that populates persisted `verification_flags` requires separate independent
QA/approval; without it, a conflict not already flagged cannot be detected.
Do not import all bank branches as verified invoice customers. No change to
approved Invoice & Credit Note tab or GST Report location.

**Locks:** invoice/credit finalization LOCKED, Financial Apply LOCKED,
production release BLOCKED, database writes NONE.
