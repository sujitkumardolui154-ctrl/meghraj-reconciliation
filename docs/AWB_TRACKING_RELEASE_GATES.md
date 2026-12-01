# AWB Tracking — Mark Express API, private release gates

## Source
User-supplied `TrackingAPI_Guide.pdf` describes token acquisition, tracking XML, DRS/POD and delivery-signature JPGs. Use **HTTPS** only; the guide omits a URL scheme and the provider's HTTPS compatibility is not yet independently verified.

## UI and code status
- Added **AWB Tracking** top-level tab: AWB lookup, booking, scan timeline, delivery summary, last branch and proof buttons.
- Source-only, secure read-only Flask gateway in `dashboard_source/awb_tracking_readonly.py`.
- Feature disabled by default. Dedicated canary blueprint registration checks **awb_tracking_viewer** claim, `dil_dashboard`, active Firebase session and valid CSRF on POST.
- Browser is never given provider UID, password, API token or proof image IDs.
- No invoice changes, payment reconciliation, database writes or financial apply.
- The existing SSLIP live app is not connected to this new backend until the security/runtime checks below pass.

## Secrets — do not paste credentials into ChatGPT, shell command, source, logs or GitHub
- The user-provided screenshot visibly contains an API UID, password and current token. Treat as exposed and **rotate/revoke** them at the provider before live integration.
- Provider login must be a restricted tracking-only API account if supported.
- Install fresh credentials through the approved owner-managed secret mechanism as read-only files: `/run/secrets/marker_awb_uid` and `/run/secrets/marker_awb_password`.
- Secret file permissions must not permit world reads. No public host mounts or environment-variable secret values.
- Only after approval: opt-in `SBI_AWB_TRACKING_ENABLED=1` and provision distinct `awb_tracking_viewer` Firebase claims.

## Provider integration acceptance
1. Confirm provider hostname and **trusted TLS/HTTPS** for `API_Token.aspx`, `API_Tracking.aspx`, `API_DRS.aspx`, `API_POD.aspx`, `API_DigitalSignature.aspx`. Never downgrade to HTTP.
2. Use newly rotated credentials, check the documented 3-hour token lifecycle. Cache only in server process memory, refresh before expiry.
3. Verify actual approved AWB XML, date/status accuracy, branch and scan details; do not infer delivery from DRS alone.
4. DRS/POD/signature only if tracking XML supplies valid proof IDs; perform authorized server-side retrieval and confirm JPEG magic.
5. Verify denied cases: anonymous 401/403, claim missing 403, Origin/CSRF 403, forged AWBs 400, provider errors sanitized, data size caps and rate limits.
6. Verify owner access controls, no cross-owner unintended access, audit policy, disabled state on restart and timeout behavior.
7. Verify trusted SSLIP routing for exact three read-only API routes, then approve target canary image, secret lifecycle and rollback.
8. Only after signed private QA: connect the single AWB read-only route group to the existing SSLIP application. Keep financial Apply, invoice finalize/cancel and GST write paths locked.

## Source checks
- `python -m unittest discover -s tests -p test_awb_tracking_readonly.py -v` with isolated test dependencies.
- `bash scripts/sbi_private_terminal_runner.sh awb-ui-preview` installs the **UI only** with automatic rollback and private evidence.
- CI: `AWB Tracking Synthetic QA` workflow contains independent mocked security tests and JavaScript syntax validation.

**Status:** UI source ready; live API connectivity, credential rotation, real AWB end-to-end QA and production authorization remain pending.
