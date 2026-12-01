# U5J.28C-B8 — Private Invoice Generator, full SBI source lookup

## Business rule

All 1,484 canonical SBI master branches remain searchable today and in the
future. Missing historical billing-location data does NOT imply an inactive
branch or that future invoicing is prohibited. Pick up only the actual
SOURCE-provided mapping candidate; leave missing values blank, never guess.

## QA implementation — no financial operations

- Opt-in, GET-only `/api/invoice-gst/source-branch?sol=NNNNN` endpoint
  protected by the existing Firebase session and explicit invoice viewer or
  creator claim. No wildcard, public endpoint or arbitrary queries.
- XLSX is NOT shipped in Docker/GitHub. Owner privately mounts a read-only
  `SBI_SOL_Branch_Master_FINAL.xlsx` file, configured with
  `SBI_PRIVATE_SBI_MASTER_XLSX`. Every request verifies the pinned
  64-byte hex SHA256 and 1,484 canonical / 19 supplemental/ 917 unmapped/
  8 alias findings. A missing or unapproved source returns HTTP 503,
  not fabricated branches.
- Lookup scans the WHOLE source, retains exact zero-padded 5-digit SOL
  identity, returns name + existing billing-location candidate only.
  `verified=false`, `selectable_for_invoice=false` always.
- Existing Invoice Generator UI has an **informational-only fallback**
  for an exact SOL when verified-branch search yields no results or
  is not connected. It displays available location as **UNVERIFIED**
  without adding that candidate to verified branch select. The invoice
  preview/finalize still requires approved `verified_branches` and
  independent recipient/GSTIN/location evidence in `invoice_qa`.
- No automatic import, no full-master active/inactive split, no edits to
  the approved Document tab or GST Report section. Existing Finance Apply,
  Invoice/Credit Note finalization and production release remain locked.

## Pending private acceptance prerequisites

1. Review and approve private read-only XLSX mount, authorized Firebase
   viewer/creator test accounts and private Tailscale-only port.
2. Test exact SOL, missing location, ambiguous aliases, and absent
   future SOL using PRIVATE QA source; use no real financial finalization.
3. Approve transaction-specific branch evidence and restricted
   `invoice_qa` verified-row import separately. Missing mapping
   remains a pending exception, not a payment reconciliation.
4. Complete Reports HTTP 403 issue #249 separately.
5. Restore verified vendor/logo ZIP for Invoice PDF.

**GitHub PR #250 is source-only; AWS live image, route, DB and feature
flags remain unchanged.**
