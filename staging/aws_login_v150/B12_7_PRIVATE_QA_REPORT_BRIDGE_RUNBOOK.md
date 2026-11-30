# B12.7 — Private AWS QA reporting bridge (source candidate)

**Status (2026-11-30 IST):** AWS bridge **private report publication PASS as operator reported** (`B12_7_PRIVATE_REPORT_PUBLISHED=YES`, `B12_7_PRIVATE_PUBLISH_EXIT=0`) and **independently verified by connected GitHub fetch**: actual `r31-stage1c` `qa-reports/latest.json` in verified PRIVATE repository, `process_exit_code=0`, catalog discovery PASS, contract review still REQUIRED. Archived immutable private copy before Stage 1D. **Stage 1D is now source-prepared, not executed.** Financial Apply LOCKED, Production Release BLOCKED.

## Critical privacy finding

The current source repository **sujitkumardolui154-ctrl/meghraj-reconciliation is PUBLIC**, so DO NOT upload AWS QA reports to it. Source code and synthetic unit tests may remain here, but **live QA reports must be kept local or written only to a separately owned PRIVATE GitHub repo** with an explicitly approved, narrowly scoped token. Do not use a private "branch" in a public repository; public-branch contents are public. No source or AWS artifact is automatically made private by GitHub Actions.

## Architecture

AWS Lightsail -> exactly allowlisted SHA-pinned *read-only QA script* -> in-memory restricted parser -> local file `~/.local/state/sbi-qa-bridge/latest.json` (directory 0700, file 0600) -> optional explicit authenticated PUT to **verified private** GitHub `qa-reports/latest.json` -> ChatGPT GitHub connector reads the latest private report on a future user request -> update all 34 tasks and provide next eligible action.

Never store full terminal output or raw bank data in GitHub. The collector only persists whitelisted fixed status labels, owner-column YES/NO, RLS flags and validated source-index column names, plus a run ID, stage, source pin, exit code and SHA256 of stage script. All other output is dropped. It never exposes secrets in its own printed error messages.

## Source and commands

File: `staging/aws_login_v150/b12_7_qa_report_bridge.py` (Python 3.11+, stdlib only).
Offline tests: `tests/test_b12_7_qa_report_bridge.py`; workflow: `.github/workflows/b12-7-qa-report-bridge-offline.yml`.

### Step A — synthetic self-test ONLY (initial first step)

On AWS Ubuntu, fetch a reviewed immutable commit of the bridge, then run its local synthetic test. This does **not** access PostgreSQL, Docker, Firebase, or private GitHub and does **not** save a report:

```bash
(
  set -e
  BRIDGE="$(mktemp)"
  trap 'rm -f "$BRIDGE"' EXIT
  URL="https://raw.githubusercontent.com/sujitkumardolui154-ctrl/meghraj-reconciliation/a9d02bd59e59c0d2cf539884ecf4866cfb73c1a7/staging/aws_login_v150/b12_7_qa_report_bridge.py"
  curl -fsSL --connect-timeout 5 --max-time 30 "$URL" -o "$BRIDGE"
  python3 "$BRIDGE" self-test
)
```

Expected: `B12_7_SELF_TEST=PASS`, `B12_7_RAW_OUTPUT_EXCLUSION=PASS`, `B12_7_PUBLISH_DEFAULT=DISABLED`.

### Step B — one-time protected local installation

Only after Step A passes, download the reviewed version to the **user's home directory**, never overwriting the live /home/ubuntu/sbi-aws-app source checkout, Caddyfile, .env or QA images:

```bash
umask 077
mkdir -p "$HOME/.local/bin"
curl -fsSL   "https://raw.githubusercontent.com/sujitkumardolui154-ctrl/meghraj-reconciliation/a9d02bd59e59c0d2cf539884ecf4866cfb73c1a7/staging/aws_login_v150/b12_7_qa_report_bridge.py"   -o "$HOME/.local/bin/sbi-qa-bridge.py"
chmod 700 "$HOME/.local/bin/sbi-qa-bridge.py"
python3 "$HOME/.local/bin/sbi-qa-bridge.py" self-test
```

This installs a QA helper to the operator's home; no daemon, cron, systemd timer or public port is added.

### Step C — local report only (no publishing, after Stage A/B accepted)

```bash
python3 "$HOME/.local/bin/sbi-qa-bridge.py" run --stage r31-stage1c
```

This triggers the *exact* pinned R31 Stage 1C read-only catalog check. The wrapper saves a report to `~/.local/state/sbi-qa-bridge/latest.json`, **not to GitHub**. It prints concise result codes rather than requiring long terminal copy-paste. Do not treat `DISCOVERY_PASS` as full schema certification. Other supported stages: `aws-runtime`, `aws-database`, `r31-schema`, `r31-stage1b`, `combined`. **No arbitrary shell commands can be supplied**.

### Step D — enable publishing only after new PRIVATE reporting repo and security approval

1. Create a new PRIVATE GitHub repository with no financial data. For example `sujitkumardolui154-ctrl/sbi-qa-report-private`. Check its GitHub visibility says **Private**. (This tool cannot create that repo automatically.) The code hard-refuses public reporting destinations.
2. Create a fine-grained GitHub token restricted **only to that repo** and Contents Read/Write (plus repository metadata read), with a short expiry and authorized owner. Do not paste this token into ChatGPT, GitHub source, AWS command history or shared logs.
3. Store it in an operator-owned file with mode 0600, for example `$HOME/.config/sbi-qa-bridge/token`. Use a hidden interactive prompt, not a literal value in a shell command:
   ```bash
   umask 077
   install -d -m 700 "$HOME/.config/sbi-qa-bridge"
   read -r -s -p "Private GitHub report token: " TOKEN
   printf '\n'
   printf '%s' "$TOKEN" > "$HOME/.config/sbi-qa-bridge/token"
   unset TOKEN
   chmod 600 "$HOME/.config/sbi-qa-bridge/token"
   ```
4. **Explicit approval required:** Publish an already-sanitized local report only:
   ```bash
   python3 "$HOME/.local/bin/sbi-qa-bridge.py" publish \
     --private-repo sujitkumardolui154-ctrl/sbi-qa-report-private \
     --token-file "$HOME/.config/sbi-qa-bridge/token"
   ```
5. After a private report is visible, enable one-command run + publish (not unattended):
   ```bash
   python3 "$HOME/.local/bin/sbi-qa-bridge.py" run \
     --stage r31-stage1c \
     --private-repo sujitkumardolui154-ctrl/sbi-qa-report-private \
     --token-file "$HOME/.config/sbi-qa-bridge/token"
   ```
6. Confirm your connected ChatGPT GitHub app has permission to the new private repo. Then you can say: **"Read the latest private AWS QA report, update all 34 tasks and prepare the next stage."** The bridge does not itself give ChatGPT AWS access or automatically trigger a chat turn.

## Safety acceptance

- [ ] Repository public/private check confirmed; no real report sent to public repo.
- [ ] Python syntax/isolated unit test pass.
- [x] AWS synthetic `self-test` PASS reported by operator (`B12_7_INITIAL_TEST_EXIT=0`); no real QA collection occurred.
- [x] Operator-reported local `r31-stage1c` report generated with `DISCOVERY_PASS`, exit 0 and publishing disabled; contents not yet independently inspected.
- [x] Private repo verified PRIVATE; connector synthetic read/write PASS; operator-reported authenticated AWS bridge publishing PASS. Token scope/expiration and file mode were not independently re-audited by ChatGPT.
- [ ] Verify GitHub REST rejects a public repo and uploads only to verified private repo.
- [x] Connected GitHub independently fetched actual R31 Stage 1C sanitized private report after operator upload; schema contract still REVIEW_REQUIRED.
- [ ] QA report metadata reviewed against actual AWS evidence; all 34 task statuses updated conservatively.
- [ ] No finance Apply, database migrations, user-role changes, Caddy changes, live replacement or unattended scheduling.

## Evidence — first AWS synthetic bridge self-test (2026-11-30 IST)

Operator terminal report:

```text
B12_7_SELF_TEST=PASS
B12_7_RAW_OUTPUT_EXCLUSION=PASS
B12_7_PUBLISH_DEFAULT=DISABLED
B12_7_FINANCIAL_APPLY=LOCKED
B12_7_PRODUCTION_RELEASE=BLOCKED
B12_7_INITIAL_TEST_EXIT=0
```

**Decision:** Step A `PASS` (synthetic internal safety check); Step B protected local installation `PENDING`; Step C real read-only report collection `PENDING`; Step D private reporting repo and approved publisher `BLOCKED_DESTINATION_NOT_CONFIGURED`. GitHub source repo is PUBLIC and cannot be used to store operational QA logs.

**Next action:** Install the pinned, previously tested bridge into the operator's home directory (only if the file does not already exist, to avoid unreviewed overwrites), run `self-test` and `run --stage r31-stage1c` without publication. Do not paste private JSON content into ChatGPT. The bridge will print only concise status and store `latest.json` under protected local state.

## Evidence — B12.7 protected local installation and Stage 1C collection (2026-11-30 IST)

Operator terminal output:

```text
B12_7_SELF_TEST=PASS
B12_7_RAW_OUTPUT_EXCLUSION=PASS
B12_7_PUBLISH_DEFAULT=DISABLED
B12_7_STAGE=r31-stage1c
B12_7_PROCESS_EXIT=0
B12_7_EXECUTION_STATUS=DISCOVERY_PASS
B12_7_LOCAL_REPORT_SAVED=YES
B12_7_PRIVATE_REPORT_PUBLISHED=NO
B12_7_LOCAL_COLLECTION_EXIT=0
```

**Decision:** B12.7 local install + protected local JSON collection PASS as operator evidence. The bridge intentionally hides raw database metadata output; the output presented in chat does **not** reveal actual `OWNER_SCOPE_COLUMN`, `RLS_METADATA` or `SOURCE_SHA_INDEX_KEY` values. Therefore R31 Stage 1 **remains REVIEW**, not schema-certification PASS.

**Live private destination discovery (read-only APIs):** linked GitHub account has only the public source repo, so no private report repo was found. AWS has a pre-existing private-backup S3 bucket in ap-south-1 with all four Public Access Block settings true, AES256 default encryption and versioning enabled. No bucket objects or data were read; no writes or policy modifications were performed. **Do not repurpose a backup bucket for QA reports without explicit backup/storage-owner approval and prefix-scoped IAM.** Private GitHub remains the currently implemented publisher option; an S3 publisher would require separate code, restricted IAM and owner approval.

**Next gate B12.7-D:** approve a dedicated private reporting repository reachable through the connected GitHub app, OR approve a separate private S3 destination with validated object-prefix restrictions. Until then, keep the report local and do not publish operational QA JSON to public GitHub.

## Private destination confirmed — B12.7-D connector acceptance (2026-11-30 IST)

Connected GitHub app verified `sujitkumardolui154-ctrl/sbi-qa-report-private` is a **private**, non-archived GitHub repository with admin/push/pull access. Created a **synthetic-only** `qa-reports/synthetic-connectivity-check.json` on `main` and successfully fetched it again through the connected GitHub app. Commit `c621ecf046d8d014a3ff2a49e3fe8016fb46b753`. This demonstrates private GitHub connector read/write capability, **not** an AWS-to-GitHub upload or reconciliation QA certification.

**Next gate:** authorize AWS outbound reporting to this *specific* private repository using a short-lived **fine-grained GitHub personal access token**, Contents Read/Write limited to that repository; Metadata Read only as required. Store token under operator home with permissions 0600, never in ChatGPT or public source repo. Use the already installed bridge's `publish --private-repo ... --token-file ...` only after explicit operator action. This first transmission will publish the existing sanitized local `r31-stage1c` report, not raw terminal output. After upload, independently verify `qa-reports/latest.json` via the connected GitHub app before changing task #9.

**Safety:** synthetic connectivity file is not `qa-reports/latest.json` and cannot be misidentified as a real QA report. No AWS token, activation secret, live financial record or terminal output was committed.

## B12.7-D real private AWS-to-GitHub report acceptance (2026-11-30 IST)

**Operator:** `B12_7_PRIVATE_REPORT_PUBLISHED=YES`; `B12_7_PRIVATE_PUBLISH_EXIT=0`. **Independent GitHub connector:** fetched actual `qa-reports/latest.json` on private repository `sujitkumardolui154-ctrl/sbi-qa-report-private`, run `1b6d3f4259ca693d72e8b5b2`, stage `r31-stage1c`, timestamp `2026-11-30T18:16:24+00:00`, source commit `8f146e14df0ef8670d9ddee3cba941b4a5f2097f`, process exit 0, `DISCOVERY_PASS`, `complete_stage_certification=NOT_GRANTED`. The sanitized report did not contain any fields outside the bridge schema.

**Evidence archiving:** `qa-reports/archive/2026-11-30-r31-stage1c-1b6d3f4259ca693d72e8b5b2.json` was copied to the private repository before future uploads overwrite `latest.json` (GitHub commit `08fd0cca050b3387eaa7baa194a866e6dab293e1`).

**Security/schema observation:** the actual report demonstrates owner-isolation schema compatibility gaps; detailed evidence and approved-contract intake are stored in private review file `qa-reports/reviews/r31-stage1c-contract-review-20261130.md`. Core board #9 stays REVIEW, #12 becomes REVIEW, #11 and #15 remain BLOCKED. **Do not apply DDL/RLS changes, broaden access or perform financial Apply.**

**Next safe stage:** R31 Stage 1D schema-security catalog collection, including role grants, financial summary view security options, RLS policy counts, FK dependency counts and possible mapping-table-name count. It does not read financial rows, print view definitions or test live tenant access. Source `b12_7_r31_stage1d_readonly_security_catalog.sh` pinned at `920336aaefdc5727b8f801e63d114129dc0c66a3`; B12.7 collector source has been extended to allow `r31-stage1d`, with completeness checks and safe value parser. New collector and test candidates require explicit syntax/synthetic validation before running; no agent or AWS service changes.

## R31 Stage 1D accepted / Stage 1E source-prepared (2026-12-01 IST)

The private GitHub `qa-reports/latest.json` was fetched through the connected app and verified as a new `r31-stage1d` report (run `0bd53fa436be657b0e2fb45b` at `2026-11-30T18:30:33+00:00`, 2026-12-01 00:00:33 IST). It reports `process_exit_code=0`, `DISCOVERY_PASS`, schema certification `NOT_GRANTED`. Before future overwrites, the report was archived in private GitHub at `qa-reports/archive/2026-12-01-r31-stage1d-0bd53fa436be657b0e2fb45b.json`, and security interpretation was stored in private `qa-reports/reviews/r31-stage1d-view-security-review-20261201.md`.

The report-reader role has SELECT on only the named financial summary views; no direct SELECT/INSERT/UPDATE/DELETE on the three inspected base tables. Both views have security-invoker false and security-barrier false; RLS policy count is zero on those tables, and no mapping-table name candidates were found by the limited regex. These observations do not prove or disprove effective application-layer owner isolation or view query filtering. `R31_STAGE1_SCHEMA_CONTRACT=REVIEW_REQUIRED`.

**New Stage 1E source:** `b12_7_r31_stage1e_view_dependency_readonly.sh` (pinned at commit `a6c90846ee57af0713a13e1d2d77694f7d84609c`) inspects only metadata counts for source-relation dependencies, function dependencies, view-owner superuser/BYPASSRLS flags, and report-reader schema usage. B12.7 bridge now allowlists `r31-stage1e` with strict completeness checks; offline regression tests also added. This source-prepared stage has **not** been executed on AWS. Run `python3 -m py_compile`, `bash -n`, synthetic self-test and offline unit tests before one approved read-only collection. Continue using the private GitHub upload with the already configured owner-only token file; no token values in command or ChatGPT.

**After Stage 1E:** independent DBA/security approved review of actual view query and owner-scoping contract in a private location, not migration or production release. No widening grants, RLS activation or report view replacement from this source-only inspection.

## R31 Stage 1E fetched manually / Stage 1F private security review (2026-12-01 IST)

On explicit operator request, fetched `qa-reports/latest.json` through the connected PRIVATE GitHub app: `r31-stage1e`, `run_id=c3e4983f0dac27486f975b58`, process exit 0, `DISCOVERY_PASS`, contract `NOT_GRANTED`. Archived private report `qa-reports/archive/2026-12-01-r31-stage1e-c3e4983f0dac27486f975b58.json`. Privileged financial-view owner flags and dependency findings are reviewed at `qa-reports/reviews/r31-stage1e-view-ownership-review-20261201.md`; **do not copy these security details into PUBLIC source repository**.

Stage 1F is a **manual DBA/security contract review** of actual financial view definitions and direct-view tenant access before any remediation. Read-only catalog collection alone cannot certify view filtering or tenant ownership. Stage 1F does not authorize installing or executing SQL migration, modifying roles, setting RLS, or running financial Apply.

**Automatic monitor remains intentionally DISABLED** as the user requested; the GitHub bridge is on-demand. Never reenable monitoring without a new user request.

## R31 Stage 1F — read-only lexical view-scope preflight (source ready, not executed)

**After Stage 1E:** a new dedicated source-only stage was prepared:
- `b12_7_r31_stage1f_view_scope_hints_readonly.sh`, immutable source pin `dce7ba0fe683c0a8738652cefe69589654242ad9`.
- The B12.7 reporting bridge now explicitly allowlists `r31-stage1f` and accepts ONLY booleans `WHERE`, `OWNER`, `TENANT`, `SOL_BRANCH`, `FIREBASE`, `SESSION` for the **two named financial summary views**. Raw view definitions never leave PostgreSQL in the stage source and cannot be published via the bridge parser.
- Strict stage completeness: both views' hints, `MANUAL_REVIEW_REQUIRED` security contract, `R31_STAGE1F_VIEW_DEFINITIONS_DISCLOSED=NO`; exit 0 required for discovery PASS. A report status `DISCOVERY_PASS` **does not mean row filtering or security certification passed**.
- Synthetic parser tests added to `tests/test_b12_7_qa_report_bridge.py`, including secret exclusion, missing evidence and exit failure handling. **Actual offline unit execution has not yet been verified**; source structure was reviewed via connected GitHub. The isolated assistant runtime could not resolve GitHub raw hostname; the operator's AWS terminal command includes Python compilation, `bash -n`, self-test and isolated unit-test execution *before* any collection.
- A private manual acceptance checklist was created: `sbi-qa-report-private/qa-reports/reviews/r31-stage1f-manual-security-acceptance-checklist.md`. It does not contain financial rows, SQL source, IAM keys or employee identities.

**Security distinction:** PostgreSQL `pg_get_viewdef` is inspected only **inside** a `BEGIN TRANSACTION READ ONLY` query for static token-presence hints. Tokens may occur in aliases and constants, and controls in nested views may not appear in the outer view; the result is advisory only. A named DBA and security reviewer must privately inspect complete view definitions, role grants, approved Firebase/SOL ownership mapping, and actual cross-owner negative tests. Stage 1F will not certify or repair view permissions on its own.

**Automatic hourly monitor:** remains DISABLED as expressly requested. Financial Apply LOCKED, production release BLOCKED; no schema migration, IAM changes, privilege widening, Caddy/Docker modifications or financial DML.

## Stage 1F actual private report reviewed (2026-12-01 IST)

An explicit one-time QA check fetched the real PRIVATE GitHub `qa-reports/latest.json`, stage `r31-stage1f`, run `22333961c80e303a55ec437e`, timestamp `2026-11-30T18:42:38+00:00`, source commit `dce7ba0fe683c0a8738652cefe69589654242ad9`, process exit 0 and `DISCOVERY_PASS`. `R31_STAGE1F_SECURITY_CONTRACT=MANUAL_REVIEW_REQUIRED`, `R31_STAGE1F_TENANT_ISOLATION=NOT_CERTIFIED`, `R31_STAGE1F_AUTHENTICATED_READER_LOGIN=NOT_TESTED`, `R31_STAGE1F_VIEW_DEFINITIONS_DISCLOSED=NO`.

Private archival/report: `qa-reports/archive/2026-12-01-r31-stage1f-22333961c80e303a55ec437e.json`. Detailed private review: `qa-reports/reviews/r31-stage1f-lexical-hints-review-20261201.md`. The source's actual `BEGIN TRANSACTION READ ONLY` and lexical-only output are verified from the pinned script. No SQL source, financial records or secrets copied to the public repo.

**Stage 1G next:** named DBA/security effective view-filtering acceptance, approved Firebase/SOL owner contract, positive and negative two-user tests with synthetic nonproduction records. Do not treat keyword presence/absence as proof, nor deploy changes as part of QA.

**Task board:** 9 REVIEW, 17 PENDING, 8 BLOCKED; each row still says Production **No**. Financial Apply LOCKED, production release BLOCKED. **Automatic monitoring remains disabled** at user's request.

## R31 Stage 1G — source-only report authorization boundary audit prepared (2026-12-01 IST)

**Purpose:** Avoid interpreting the positive Stage 1F lexical hints as security certification; check how source-level Firebase report role authorization connects to report forwarding, then prepare the named DBA/owner contract. This is NOT a live user-access test.

**Reviewed public-source scope:** `dashboard_source/sbi_report_access.py` and `dashboard_source/production_gateway.py` at immutable source pin `9ab7c008302acc14ed982445e6e080450d9b1e4b`. The report helper is a coarse Firebase UID + report claim guard; it does not itself take a branch or SOL scope argument. The reviewed forwarding function calls a backend with a service token. The actual backend may impose additional controls, and AWS deployed source identity has NOT been verified, so the current evidence does NOT prove cross-employee data exposure.

**New files:** `staging/aws_login_v150/b12_7_r31_stage1g_report_boundary_source_audit.sh` immutable commit `5ea0b3e2c3b3af63c027bb916fd196c3c17171a9`, and B12.7 bridge stage `r31-stage1g`. The audit fetches only pinned public Python source and reads it with Python AST, never calls Firebase, PostgreSQL, Docker, Caddy or the running app. The bridge publishes only fixed metadata, classifies successful collection as `DISCOVERY_PASS`, and **always** reports full security certification `NOT_GRANTED`.

**Offline tests:** `tests/test_b12_7_qa_report_bridge.py` includes Stage 1G source-evidence safety tests. GitHub file presence and structure were verified, but syntax/unit execution could not be performed from the isolated assistant runtime because GitHub raw hostname DNS was unavailable. The operator's one-command AWS process runs Bash syntax, Python compile, bridge self-test and offline unit tests before the stage. On any failure, STOP and do not publish.

**Private acceptance design:** `qa-reports/reviews/r31-stage1g-effective-access-contract-20261201.md` in `sbi-qa-report-private`; requires approved Firebase user-to-branch/SOL mapping, current deployed source parity, named DBA/security review, and two distinct nonadmin users with authorized synthetic nonproduction positive/negative tests. No shell output containing view SQL, financial records, credentials, session cookies or bank data is permitted.

**Status:** SOURCE_PREPARED_ONLY. Taskboard statuses unchanged. Financial Apply LOCKED, Production Release BLOCKED; automatic monitoring DISABLED.

## R31 Stage 1G private QA accepted as source discovery only (2026-12-01 IST)

Latest privately archived report `qa-reports/archive/2026-12-01-r31-stage1g-4a45d160c3ab5d49b8ae05b6.json` was fetched via connected GitHub and independently verified: stage `r31-stage1g`, run `4a45d160c3ab5d49b8ae05b6`, timestamp `2026-11-30T18:50:48+00:00`, pinned source `5ea0b3e2c3b3af63c027bb916fd196c3c17171a9`, exit 0, `DISCOVERY_PASS`, `complete_stage_certification=NOT_GRANTED`. The source-only report indicated viewer claim checks but no explicit scope argument or end-user UID forwarding in the inspected helper/gateway. It expressly reports deployed source parity NOT_TESTED and effective tenant isolation UNVERIFIED. This is not a verified live vulnerability or employee access test.

Detailed private interpretation: `qa-reports/reviews/r31-stage1g-report-boundary-review-20261201.md`. The 34-task register remains 9 REVIEW, 17 PENDING, 8 BLOCKED; all 34 say production No.

**R31 Stage 1H next:** read-only identification of actual running reports gateway image/source SHA and backend identity propagation contract; only compare pinned source to verified runtime. No financial rows, user session tokens, Docker environment dumps, schema changes or live HTTP security probes as part of inventory. Separate DBA/security authorization and nonproduction test users required for true tenant isolation acceptance.

**Monitoring:** explicitly DISABLED. `FINANCIAL_APPLY=LOCKED`; `PRODUCTION_RELEASE=BLOCKED`.

## B12.6 historical QA reuse review applied (2026-12-01 IST)

At the user's request, audited eight named classes of historical QA source evidence with actual GitHub Actions job receipts and exact Git blob parity for selected finance, invoice/credit-note, Payment Evidence and report/auth source/test modules. Private evidence matrix: `qa-reports/reviews/b12-6-historical-qa-reuse-audit-20261201.md` (private `sbi-qa-report-private`). **Source-level CI proof is reusable only for exact unchanged source/test scope; it does NOT independently certify the running B12 container, actual SBI bank/source row parity, Firebase/SOL ownership or final release.**

Verified differential: U5J.28C 17/19 selected files SHA-identical to B12 source, but `dashboard_source/invoice_gst_ui.js` and `staging/aws_login_v150/app.py` changed and require targeted current QA. Source-only R26.9 and R4/R7 CI evidence also matches selected current finance and Payment Evidence modules.

**Task board update:** 12 pending tasks (13,20,21,22,24–31) were advanced to **REVIEW** for verified partial QA evidence; their actual closure tests are not complete. Tasks 4,6,7,16,34 remain PENDING; 8 prior BLOCKED unchanged. **Status counts: REVIEW=21, PENDING=5, BLOCKED=8, PASS=0, QA_REUSED=0; total 34.** Do not conflate moving PENDING → REVIEW with a clear-to-production decision.

**Next single required step:** R31 Stage 1H read-only AWS source/image/runtime identity proof, then targeted drift-only tests for changed UI/app and effective two-owner authorization once separately approved. Preserve `FINANCIAL_APPLY=LOCKED`, `PRODUCTION_RELEASE=BLOCKED`, `AUTOMATIC_MONITOR=DISABLED`.

## R31 Stage 1H — live Docker provenance read-only check prepared (2026-12-01 IST)

**Purpose:** verify the historical Reports/Caddy runtime identity on the actual AWS Docker daemon before reusing historical QA. Do not mistake a nearby Git checkout, image tag or a source-only QA image for currently deployed code.

**Stage source:** `b12_7_r31_stage1h_runtime_provenance_readonly.sh` pinned at immutable source commit `360b6c66754422924a68f77c409490c81004e61b`. B12.7 report-bridge allows `r31-stage1h` with strict fixed-signal parser, and fails incomplete metadata. Source captures Docker inspect JSON in process memory, **only printing fixed enums** for Reports/Caddy running state, historical image ID/source label matching, presence of the B11.5 QA base, shared Docker network, public container port, filesystem read-only and privilege flags, and expected non-root user. It **does not** read data/credentials, print raw labels or environment, execute in container, alter Docker, Caddy or AWS, or query PostgreSQL. Docker may be accessed by user's existing privileges or noninteractive `sudo -n` fallback, as authorized in earlier preflights.

**Real limitation:** `DISCOVERY_PASS` only means metadata were collected and both expected services appeared running. It is not source-parity certification, not proof that B12 candidate is deployed, not proof of tenant isolation, and not proof of application-level Firebase UID/SOL forwarding. Those gates remain `NOT_CERTIFIED` / `NOT_TESTED` until a private named reviewer confirms actual runtime code and access behavior.

**Synthetic validation:** GitHub Actions [run 46491695187](https://github.com/sujitkumardolui154-ctrl/meghraj-reconciliation/actions/runs/46491695187), commit `d971595b487fade328996e2d9f8341d6e92f6355`, concluded SUCCESS; bridge privacy tests and fake-Docker runtime safety test passed. **No Stage 1H real AWS report yet.** Private checklist `qa-reports/reviews/r31-stage1h-runtime-provenance-review-20261201.md` in the private QA repo.

**Production locks:** Financial Apply LOCKED; production release BLOCKED; migration NOT_AUTHORIZED; automatic QA monitor DISABLED. Update all 34 tasks only after real evidence review. Current status: 21 REVIEW, 5 PENDING, 8 BLOCKED. Every task's production eligibility remains No.

## R31 Stage 1H AWS PASS, Stage 1I source comparison, Stage 1J prepared (2026-12-01 IST)

Stage 1H **real AWS** sanitized private QA report `r31-stage1h`, `e95005f467cd85ff58cb4220` (2026-11-30T19:11:09 UTC), process exit 0, metadata discovery PASS, full certification NOT_GRANTED. Private archive `qa-reports/archive/2026-12-01-r31-stage1h-e95005f467cd85ff58cb4220.json`. Historical Reports image ID/source label matched, Reports/Caddy running, QA base FOUND, nonprivileged/nonroot, shared network YES, public port NO, **ReadonlyRootfs NO**. This does NOT certify actually loaded application bytes or tenant isolation.

Stage 1I **completed GitHub-only source review:** exact previous label revision `1d3139b32949a9bb83ee2191858a12275220ca3b` against B12 current source: `staging/aws_login_v150/app.py` changed; `readonly_reports_gateway.py`, `bulk_reports.py`, `dashboard_source/production_gateway.py`, `sbi_report_access.py`, `dashboard_sessions.py`, `backend_source/report_api.py` unchanged. The historical AWS `app.py` is a different report architecture from the separately reviewed `production_gateway.py` in Stage 1G; do **not** assume Stage 1G gateway forwarding happens in AWS production until actual route checked. Private detailed review: `qa-reports/reviews/r31-stage1h-actual-runtime-and-stage1i-source-comparison-20261201.md`.

**Stage 1J next runtime action:** pinned read-only `b12_7_r31_stage1j_entrypoint_readonly.sh` at commit `6e4bb4035ec916206114cdfa52c2ac61d2d42f96`. It inspects **only** Docker container/image entrypoint command metadata, printing fixed classes, never command arguments, credentials, labels, mounts or raw config. Bridge stage `r31-stage1j` allowlisted; all required fields needed to claim metadata `DISCOVERY_PASS`, still `complete_stage_certification=NOT_GRANTED`. Synthetic Docker classifier and private-report unit tests passed in GitHub Actions [run 46492908724](https://github.com/sujitkumardolui154-ctrl/meghraj-reconciliation/actions/runs/46492908724), source commit `e81bbc3a14b3d0f9dc1b3366dd4113423b4706e5`; actual AWS Stage 1J **not run yet**.

**Private Stage 1J review checklist:** `qa-reports/reviews/r31-stage1j-docker-entrypoint-acceptance-20261201.md` in private QA repo. No Docker exec/cp, Caddy/route changes, financial SQL operations, Firebase claim updates or release.

**Taskboard unchanged:** REVIEW 21 / PENDING 5 / BLOCKED 8 / PASS 0 / QA_REUSED 0. Financial Apply LOCKED; Production Release BLOCKED; automatic QA monitor DISABLED.

## B12.6 consolidated 21-REVIEW Batch A host, Caddy and rollback proof (2026-12-01 IST)

Operator screenshot proves `HOSTNAME=ip-172-26-4-45`, `DOCKER_DAEMON=ip-172-26-4-45`, Reports/Caddy running, one Reports mount and three Caddy mounts, Reports image identical to historical R31 Stage 1H. Independent AWS Lightsail `GetInstance` confirmed the `sbi-reconciliation-stage` private IP `172.26.4.45`. Technical host/daemon identity check passed; named operator/security custody approval and route/rollback proof remain outstanding. Private case evidence `qa-reports/reviews/b12-6-batch-a-host-docker-evidence-20261201.md`.

**Next single Batch A action:** SHA-pinned read-only source `staging/aws_login_v150/b12_6_batch_a_route_rollback_readonly.sh` at `d3397dc7aa1793336bd6793944eabe3d9cb19ff4`. Reads Docker `info`/`inspect` metadata in memory, summarizes exact Reports/Caddy mounts **by count only** (RO vs RW), checks immutable historical rollback and B11.5 base image existence, and optionally reads only the specifically bound `/etc/caddy/Caddyfile` (or `/etc/caddy` directory's `Caddyfile`) into process memory. Prints **only fixed YES/NO/UNVERIFIED token-presence indicators** for known SSLIP host, original Reports upstream and legacy Pipeline upstream. No Caddyfile contents, env values, mount paths, credentials, financial records, SQL, docker exec/cp, proxy reload or container mutation. Even all YES tokens **do not certify actual Caddy matcher semantics, deployed handler/source bytes or browser path behavior**.

**Synthetic safety test:** [GitHub Actions run 46495552502](https://github.com/sujitkumardolui154-ctrl/meghraj-reconciliation/actions/runs/46495552502) concluded SUCCESS, including fake Docker mounts/Caddy config and deliberate sensitive-string suppression. This is not live AWS QA. Run this script on the previously verified existing Lightsail Ubuntu terminal only, then independently review printed safe labels. Do not move any whole task to PASS before its required named contract approvals.

**Taskboard after screenshot:** 21 REVIEW, 5 PENDING, 8 BLOCKED, no whole task PASS/QA_REUSED. Automatic monitor DISABLED. Financial Apply LOCKED, production release BLOCKED.

## Limits

This is a **source candidate**, not a deployed AWS automation. It has no background monitoring: someone must execute an allowed run, and ChatGPT only reads connected GitHub reports when requested or with separately approved scheduling. GitHub may not automatically surface newly created private repos to the existing ChatGPT connector until access is granted. Synthetic PASS never authorizes financial transactions. 
