# U5J.27 UI regression — owner correction on 29 Nov 2026

## Approved reference
The user-provided `SBI_Invoice_CreditNote_UI_Review_v2.html` (inspected in connected Project/Library sources) defines two document generator tabs: **Generate / Find Invoice** and **Generate / Find Credit Note**. The user explicitly overrides the prototype's old "Reports & Documents" placement: both document forms must be in a **new top-level "Invoice & Credit Note" tab**, NOT inside Reports. `GST Report` stays in the Reports tab. The existing approved source form inputs/field IDs, award/annexure selection, correction review and credit note workflows are preserved. This update adapts the approved visual framing (light document canvas, tab bar), not a claim of pixel-exact prototype reproduction.

## Root causes and changes
- PR #245 copied the Invoice v2 markup into the older Reports panel because that is where it existed in the approved feature source. This change relocates the same markup to `#dil-documents` and adds two accessible nested document tabs, correcting main tab visibility across Dashboard, Reports, Database Update and Documents.
- `dashboard.js` automatically appended `Supervisor API Monitoring` to `document.body`; the old monitor script and its obsolete home dashboard API-control rows are no longer loaded. Do not delete backend security telemetry or monitoring records.
- Invoice/GST backend is deliberately feature-flagged OFF in UI-only staging. `INVOICE_GST_FEATURE_NOT_ENABLED` and `CREDIT_NOTE_FEATURE_DISABLED` now display honest, human-readable review-only messages. **Do not set flags to 1** or provide a database DSN solely to remove a UI message. The existing feature controllers continue to reject database actions.
- Finalized invoice/credit-note and cancellation controls remain locked; Firebase auth, separate Tailscale path/port, CSRF and existing report entitlement rules are untouched.

## QA and release
Run only changed UI navigation tests, JavaScript syntax and a separate image build; reuse existing PR #227/245 unchanged invoice logic and private network QA. Test actual browser login and tab behavior after deploying a *new* QA container on a different loopback port. Only switch `:8443` after explicit operator review and with rollback to current port. Financial Apply LOCKED; production release BLOCKED.

No edits to AWS, Tailscale, Caddy, Firebase claims, PostgreSQL schema or source data occur in this commit.
