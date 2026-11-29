# U5J.28C-B9 — Authenticated full-master source lookup acceptance

B8 private AWS source/master lookup is PASS:
- Pinned source commit: 8ec00672e27d6b1aaa93ef27b3e9fe060bdfb69c
- `SOURCE_LOOKUP_00004=PASS`, `SOURCE_LOOKUP_00022=PASS`
- `FULL_MASTER_LOOKUP=PASS`, `MISSING_MAPPING_AUTO_FILL=DISABLED`
- No `invoice_qa` import, writes or production cutover

## B9 scope (source QA)

A dedicated offline Flask test app installs **the same**
`dashboard_sessions.install_sessions` middleware used by the approved AWS
login app, and registers the exact private SBI source lookup blueprint.
It uses only synthetic Firebase session responses and users via temporary
in-process mocks: no credentials, real Firebase calls, public routes, browser
sessions or production data are accessed by the mock tests.

Case matrix:
- Anonymous/invalid Firebase session -> 401, no SBI master read
- Dashboard-only / disabled / mismatched owner UID -> 403, no data
- Report-viewer claim or invoice-creator claim -> 200 source candidate only
- Exact 5-digit SOL required; malformed SOL -> 400 before file read
- Configured source unavailable -> 503, never substitute fake records
- Candidate has `verified=false` and `selectable_for_invoice=false`;
  missing location stays empty; no financial execution
- On AWS ONLY, with pinned actual XLSX file mounted read-only, optionally
  execute two successful lookup cases behind synthetic verified-session
  middleware; do not log source names or addresses to console.

**This is not equivalent to acceptance with two different real approved
Firebase users.** No test token or secret is required/pasted into chat.

## AWS B9 readonly test procedure

Keep existing live Tailscale site unchanged. Use the existing isolated
`sbi-private-qa:u5j27-ui-fixed` image (Python, Flask, Firebase SDK,
openpyxl installed). Mount GitHub branch source and existing source
`SBI_SOL_Branch_Master_FINAL.xlsx` read-only, no network and no
database connections. Set only:
- `SBI_B9_APP_DIR=/qa-app`
- `SBI_B9_MASTER_DIR=/qa-master`
- `SBI_B9_DASH_DIR=/qa-dash`
- `SBI_PRIVATE_SBI_MASTER_XLSX=/qa-data/SBI_SOL_Branch_Master_FINAL.xlsx`

Run `python -m unittest discover -s /qa-tests -p
'test_u5j28c_b9_private_session_acceptance.py' -v`. All expected cases
must pass, and the master-mount case must not be skipped. No real
authentication, publication or financial writes.

## Remaining release gates

- Independently approved real Firebase owner identities and private HTTPS
  acceptance; do not confuse synthetic with real end-to-end acceptance.
- Approved recipient/address/GSTIN and invoice issuing-location evidence
  for actual invoice transactions; 1,484-branch master stays intact.
- Reports HTTP 403 backend restoration remains tracked at #249.
- Vendor private ZIP/original logo source remains missing.
- Invoice and credit-note finalization, Financial Apply, production release
  remain LOCKED. No DB writes or AWS website/image change is authorized.
