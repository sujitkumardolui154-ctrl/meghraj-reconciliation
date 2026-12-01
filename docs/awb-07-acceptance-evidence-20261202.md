# AWB-07 — Provider Acceptance Gate, 2026-12-02

**Overall: BLOCKED.** This document records QA evidence only; no live tracking or finance activation.

## Verified
- Credential-free HTTPS preflight from GitHub Actions: SBI preview TLS 1.3/login HTTP 200; Mark Express TLS 1.2 (run 46744544810, 2026-12-01 UTC).
- AWS Secrets Manager in ap-south-1 lists `sbi/awb/markerp-api.` with last-modified 2026-12-01T20:56:21 UTC. Secret values are not included in this report.
- Offline AWB contract tests and provider gate tests: 18/18 PASS in a separate local Python test environment using QA source copies. **This is not an attested GitHub CI success.**
- Script refuses live execution unless explicit approval, credential rotation verification, and test AWB are provided.
- POD and DRS must both be fetched and validated; missing documents do not count as PASS.
- Provider response limit is separate from tracking XML response limit (14 MB vs 2 MB); decoded JPEG maximum 10 MB.
- AWS SSM DescribeInstanceInformation in ap-south-1: 0 managed nodes, 0 online. No remote QA command capability established through SSM.

## Blockers
1. **Credential rotation not proved:** password/token were previously exposed in chat and screenshot. The AWS secret metadata does not demonstrate replacement after that exposure. Do not use the exposed values for live authentication.
2. **No approved real test AWB:** the example in the API guide is illustrative, not proof of current live shipment acceptance. An authorized delivered AWB with both POD and DRS is required.
3. **No approved secure live executor:** GH Actions is public-repository CI and should not be given private AWS credentials or API token. AWS SSM currently reports no managed nodes. An authorized private QA host/agent is required.
4. **Employee access:** two non-admin Firebase employee accounts, deny tests (anonymous/unauthorized), owner-to-owner isolation and real HTTPS route acceptance remain unverified for AWB.
5. **GitHub workflow outcome:** branch-only synthetic workflow result not independently confirmed.
6. **Provider URL credential exposure risk:** API guide uses URL parameters for credentials. Confirm the approved transport, proxy and access-log policy before live testing.

## Release policy
LIVE_AWB=BLOCKED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
No live API calls, financial writes, or production deployment were performed during AWB-07.
