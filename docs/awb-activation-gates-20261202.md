# AWB Tracking Activation Gate — 2026-12-02

**Status:** BLOCKED until evidence is captured. This branch does not enable tracking or deploy any service.

## Provider contract verified from TrackingAPI_Guide.pdf
Host: `crm.markerp.in` (verify HTTPS support before sending any credentials).
- `API_Token.aspx`: UID + PWD; documented token lifetime 3 hours.
- `API_Tracking.aspx`: Token + AWBNo; XML TrackResult, BookingData, TrackData, DeliveryData, DeliveryProof.
- `API_DRS.aspx`: Token + AWBNo + DRSImgID; XML with base64 JPEG.
- `API_POD.aspx`: Token + AWBNo + PODImgID; XML with base64 JPEG.
- `API_DigitalSignature.aspx`: Token + AWBNo + DigitalSignImgID; XML with base64 JPEG.
No real token or credentials should appear in URLs copied into logs, CI, browser history or GitHub.

## Gate A: Exposed credential remediation
- [ ] Identify and invalidate exposed UID/password and active tokens at provider.
- [ ] Determine whether provider supports safe non-URL authentication; if query credentials are unavoidable, never request them from a browser. Confirm HTTPS and disable access/proxy logs for sensitive query strings.
- [ ] Provision new credentials via approved owner-controlled secret store; avoid command arguments, shell history and plaintext files.
- [ ] Verify old credentials reject and new auth succeeds using redacted, restricted server-side QA.
- [ ] Record only actor, timestamp, secret reference identifier (not secret), and PASS/FAIL.

## Gate B: TLS and authorized employees
- [ ] Existing SSLIP login returns expected public login page over trusted TLS.
- [ ] Provider host presents valid trusted TLS with correct hostname.
- [ ] Two authorized non-admin Firebase QA users can authenticate independently.
- [ ] An anonymous user and an unauthorized employee cannot invoke AWB/POD/DRS routes.
- [ ] Tenant/owner isolation verified both directions over real HTTPS.
- [ ] Sensitive data never cached publicly or leaked in browser/console/access logs.

## Gate C: Real AWB/POD/DRS
- [ ] Obtain approved non-sensitive QA AWB with tracking history.
- [ ] Parse well-formed XML with external entities disabled and bounded response size.
- [ ] Confirm scan history and final status against provider portal.
- [ ] Obtain another approved AWB with nonempty PODImgID and DRSImgID.
- [ ] Fetch both through backend; validate base64, JPEG format, sensible limits, authorization.
- [ ] Missing images, invalid AWB, expired token, API errors, and rate-limits handled.
- [ ] Never use demo AWB values as a live acceptance proof.

## Release
Live AWB remains disabled until Gates A/B/C pass with signed QA evidence.
FINANCIAL_APPLY=LOCKED; PRODUCTION_RELEASE=BLOCKED.
