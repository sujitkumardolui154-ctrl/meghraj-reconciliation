# U5J.28C-B10 — Full AWS private app source-only route acceptance

## Evidence so far

B8 private SBI master reader (00004 missing source location, 00022 available
location) passed on AWS; B9 private read-only session test command reached its
safe footer. The user pasted no B9 summary, so 11 tests/no skips were not
independently confirmed.

## B10 source QA

B10 initial AWS test FAILED during module import, before any route executed:
`IndexError: 2` at `Path(__file__).resolve().parents[2]` because
`/qa-app/app.py` is a flattened Docker bind-mount layout. No B10 tests
were run; the captured output was `Ran 1 test, FAILED (errors=1)`.
The follow-up fix uses guarded source-tree root resolution, accepts only
the sealed /app directory or a read-only /qa-dash mount, and fails closed
if no approved UI assets exist. Two regression tests cover flattened-path
mount resolution and fail-closed missing assets.

The B10 test **imports the actual** `staging/aws_login_v150/app.py` with its
normal `install_sessions` middleware and opt-in private Invoice UI blueprints
and validates route specificity and role checks. The test locally patches
Firebase cookie verification and source reading; no real user/token/secret.

No invoice/credit finalization, payment, DB connection, public port, web
server, real Firebase call, or network request is made.

- Anonymous or invalid session -> 401
- Missing report/creator role, disabled user, UID mismatch -> 403
- Authorized viewer or creator -> source-only candidate; verified=false,
  selectable_for_invoice=false
- Unknown SOL remains eligible for future source review; unmapped location
  stays blank
- Unsupported SOL returns 400 without source read
- Existing `/api/invoice-gst/branches` continues returning 503 with
  `SBI_INVOICE_GST_ENABLED` off; no financial database connection
- A missing source returns 503, never simulated success
- Optional AWS-only real pinned master cases via actual route, still with
  synthetic Firebase identity, no source writes

## AWS read-only acceptance

Use a detached pinned source checkout and isolated Docker run:
- `--network none --read-only --cap-drop ALL --security-opt no-new-privileges`
- Exact hash-pinned full SBI XLSX mounted read-only
- Latest GitHub source for /qa-app, /qa-master, /qa-dash, /qa-rail, /qa-tests
- Python deps from existing image `sbi-private-qa:u5j27-ui-fixed`
- No ports, credentials, Docker daemon socket, local DB socket or storage mounts
- Test command `python -m unittest discover -s /qa-tests -p
  'test_u5j28c_b10_full_app_routes.py' -v`

B10 corrected suite contains 15 tests total (14 synthetic, 1 pinned
master test on AWS only). GitHub CI legitimately skips the private-source
test; AWS run must report all 15 tests and no skips.

B10 synthetic session tests do NOT satisfy real two-owner Firebase E2E;
external approved private HTTPS test remains pending. No live deployment.

**Financial Apply, Invoice Finalization, Credit Note Finalization and
production release remain LOCKED.**
