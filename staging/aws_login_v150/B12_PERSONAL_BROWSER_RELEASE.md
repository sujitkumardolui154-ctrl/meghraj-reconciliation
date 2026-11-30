# B12.5 — Personal browser module integration (source candidate)

**Requested URL:** https://sbi-preview.13-232-241-221.sslip.io/login  
**User scope:** a single Firebase-confirmed master owner, non-commercial browser use.  
**Traffic:** NOT switched. **AWS deployment:** NOT executed by this source branch.

## Existing application compatibility

The LIVE Caddy config routes login/dashboard/Control Tower/Bulk Report to
`sbi-reports-main-6d320a1d0368:8080` (image
`sbi-reporting-main:6d320a1d0368`, source
`1d3139b32949a9bb83ee2191858a12275220ca3b`). A separate
`sbi-preview:8080` upstream is referenced for legacy Pipeline, although
no literal container named `sbi-preview` was present. **Do not overwrite
the Caddyfile, change Pipeline routing, or restart unrelated containers.**

The original Reports backend implemented `/api/bulk-report/status`,
`/api/bulk-report/generate` and `/api/reporting/v2`. Its source-only
Bulk Report and certified snapshot catalog modules have been copied
unchanged from the recorded live source revision into this candidate,
and registered in the B12 public entrypoint. The underlying report
schema and CSV bundle code in `backend_source` has matching source
hashes at both pinned revisions. Snapshot loader has the same published
`load_snapshot` interface; data remain NOT_CONNECTED without approved
manifest and mounted source.

## B12.5 source integration

- Base candidate: QA image `sbi-private-qa:u5j28c-b11-5-candidate`
  already created in AWS B11.5. This is a *build dependency*, not a
  new permanent container. Its exact presence/version should be checked
  at B12.6. The Dockerfile adds only a small source-code layer,
  without republishing Docker or PostgreSQL ports.
- `b12_personal_browser_entrypoint.py` uses the public Flask application
  directly, never the Tailscale-only `private_entrypoint.py`.
- Public Flask TRUSTED_HOSTS is the exact SSLIP hostname, Origin/CSRF
  allowlist is reset to that one HTTPS origin, Firebase session
  verification uses existing `dashboard_sessions.install_sessions`,
  and non-public routes require `is_master` (exact saved owner UID,
  email, `dil_admin` and `dil_dashboard` claim).
- New Invoice/GST UI, annexure preview, credit-note previews and the
  hash-pinned SBI SOL reference lookup are registered. They still require
  their existing role checks, source XLSX and approved read-only
  invoice database connection. Unverified master candidates remain
  `selectable_for_invoice=false`. If missing, 503 is correct.
- Historical `/api/bulk-report/*` in-memory Excel/ZIP restored;
  `/api/reporting/v2` snapshot catalog remains source-only and fail
  closed without approved independently certified source.
- Source-only payment evidence and SOL-wise reports remain in base QA
  image. Upload is opt-in `B12_PERSONAL_ALLOW_EVIDENCE_UPLOAD=1`
  (off by default); no payment settlement is permitted. Personal
  Control Tower notes/tasks may update only owner-scoped SQLite.
- Restricted POST methods: invoice preview, annexure parsing, credit
  note lookup/preview, reconciliation preflight, Bulk Report generation.
  Other `/api/` writes are denied by method policy.
- Hard locks are set before blueprints load:
  `SBI_INVOICE_GST_FINALIZE_ENABLED=0`;
  `SBI_CREDIT_NOTE_FINALIZE_ENABLED=0`;
  `SBI_INVOICE_GST_CANCELLATION_ENABLED=0`;
  `SBI_INVOICE_GST_DEPLOYMENT_MODE=PERSONAL_READONLY`;
  `SBI_R31_PRIVATE_STAGING_ENABLED=0`.
  Existing financial Apply remains disconnected.
- No private QA role/mTLS route is exposed, no new domain,
  no Tailscale Serve changes, no new PostgreSQL, and no global
  Caddy route changes in B12.5.

## Remaining B12.6 deployment boundary

This is an **integrated code candidate**, not proof that an AWS release
was applied. B12.6 must preserve the existing Reports runtime's mounts,
Firebase credentials, working login and Bulk Report, exact Caddy routes,
rollback image and finances. Any replacement must retain the container
count rather than adding a permanent sidecar; no Docker prune.

Do not blindly run the historical `deploy_bulk_reports_v1.sh`: it
creates a separate blue-green container, which conflicts with the
user's explicit no-additional-permanent-container requirement. Also
do not use the old `staging/aws_lightsail/compose.yaml`: the live Caddy
now has two upstreams and custom matches.

Build syntax for **offline candidate only** (not a deploy):
```sh
docker build \
  -f staging/aws_login_v150/Dockerfile.b12_personal_browser_candidate \
  -t sbi-personal-browser:b12-5-candidate .
```

The B12.5 candidate still cannot be described as the complete
financial reconciliation engine: Reports data provider is unconnected;
invoice customer/vendor verification and PDF finalization are incomplete;
financial ledger allocation/writes remain locked.
