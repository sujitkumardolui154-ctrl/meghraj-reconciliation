# U5J.28C-B6 — Owner-approved transaction-driven SBI branch rule (29 Nov 2026)

The master is the **complete 1,484 SBI branch directory**, not an invoice
transaction list. A blank historic billing location does not establish an error
for ANY branch, whether or not it was invoiced previously. An unmapped
branch may receive an invoice in the future.

## Revised rules

1. Keep all 1,484 branch/SOL reference rows together in ONE master.
   **Do not partition them into active/inactive or used/unused branches**,
   do not delete a branch without past invoices, and do not restrict future
   invoicing to a historical transaction subset. Reclassify the 917
   currently unmapped locations as informational
   `LOCATION_UNMAPPED_REFERENCE_ONLY` notices (still not automatically
   verified). Eight alias-conflict findings across five rows remain.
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
   **Invoice Date**. The old B5 fixed batch of 42 "OK" rows is OPTIONAL,
   not a prerequisite or approved cohort. **On each invoice request**,
   look up the SOL against the ENTIRE master and pick up only whatever
   mapping fields actually exist. Never infer blank values, never label the
   remaining branches inactive, and never reject future invoices solely
   because that SOL has no historical transactions.
6. A historical "Billing Location (Most Frequent)" value is a *source
   candidate*, not independently verified proof of the legally correct
   invoice issuing location. The invoice workflow must independently
   verify required customer, legal and GST details before finalization.

## Scope & limitations

Code correction is confined to GitHub **QA source**. The live AWS image is
unchanged. The source reader for existing historical invoices and any process
that populates persisted `verification_flags` requires separate independent
QA/approval; without it, a conflict not already flagged cannot be detected.
Do not import all bank branches as verified invoice customers or import only
past-transaction SOLs as if they were the entire bank master. No change to
approved Invoice & Credit Note tab or GST Report location.

**Locks:** invoice/credit finalization LOCKED, Financial Apply LOCKED,
production release BLOCKED, database writes NONE.
