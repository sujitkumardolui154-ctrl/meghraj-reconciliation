# AWB-09 — Private Live Acceptance Handoff

Date: 2026-12-02 (IST)
Status: **STOP — LIVE_AWB BLOCKED**

## Evidence retrieved
- Existing approved test AWB is retained in the private conversation; **do not commit shipment IDs to this public repository**.
- GitHub default branch has AWB XML parser, test harness and TLS preflight, but no verifiable, deployed AWB endpoint from repository code search. Main README explicitly states this repository is staging source, not the complete running financial backend.
- Credential-free GitHub Actions HTTPS preflight passed for SBI preview (TLS 1.3/login HTTP 200) and crm.markerp.in (TLS 1.2), run 46744544810.
- AWS Lightsail instance `sbi-reconciliation-stage` in ap-south-1 was observed running.
- AWS SSM inventory was previously 0 managed nodes. Do not claim remote command execution works.
- AWS Secrets Manager secret `sbi/awb/markerp-api.` exists (note the trailing period); latest observed modification 2026-12-01T20:56:21Z. Resource policy read shows no separate secret resource policy. This does **not** certify its IAM permissions or credential rotation.
- API guide uses UID/PWD and Token in query parameters. TLS protects transit, but provider/proxy logging of request URLs must be reviewed.

## Hard prerequisites
1. API administrator verifies a fresh password/token issued after the exposed-chat incident, confirms old credentials/token invalid, and updates AWS secret directly without sharing values.
2. Review secret IAM permissions: only approved private backend read role may call GetSecretValue. No GitHub Actions public CI, client JS, browser, logs, or invoice exports may read credentials.
3. Authorize a private QA execution path on Lightsail (or an explicitly approved isolated QA host) that does not require publishing SSH keys or API credentials.
4. On approved private executor: inject QA AWB through private runtime configuration, run `scripts/awb_provider_readonly_qa.py` with verified preconditions and **redacted result logs only**. This script is an acceptance harness, not an employee-facing tracking service.
5. Require positive results for token authentication, tracking XML, POD JPEG, DRS JPEG, and explicit negative results for expired token and wrong/unauthorized shipment.
6. Verify two distinct non-admin employee sessions over the existing HTTPS application; reject anonymous and cross-tenant requests. Existing Firebase authentication baseline does not prove AWB route authorization.
7. Obtain explicit sign-off before enabling live AWB tracking. Do not change financial apply/reconciliation/production rollout gates.

## No-action safety statement
- This handoff performs **no live authentication** with secrets and **no real AWB/POD/DRS API calls**.
- There is no proof that a private E2E run succeeded.
- `LIVE_AWB=BLOCKED`
- `FINANCIAL_APPLY=LOCKED`
- `PRODUCTION_RELEASE=BLOCKED`
