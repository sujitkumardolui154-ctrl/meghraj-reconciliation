# B12.7 — Private AWS QA reporting bridge (source candidate)

**Status (2026-11-30 IST):** Operator reported AWS **synthetic self-test PASS** and **protected local bridge collection PASS**: `B12_7_STAGE=r31-stage1c`, `B12_7_PROCESS_EXIT=0`, `B12_7_EXECUTION_STATUS=DISCOVERY_PASS`, `B12_7_LOCAL_REPORT_SAVED=YES`, `B12_7_PRIVATE_REPORT_PUBLISHED=NO`, `B12_7_LOCAL_COLLECTION_EXIT=0`. This is operator-reported execution; the complete sanitized local report is **not accessible to ChatGPT yet**. Private-repository setup, publication and exact schema-contract review remain outstanding. Financial Apply LOCKED, Production Release BLOCKED.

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
- [ ] Private repo owner and scoped token approved; token 0600 and not logged.
- [ ] Verify GitHub REST rejects a public repo and uploads only to verified private repo.
- [ ] Verify ChatGPT connector can read the actual private report after user request.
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

## Limits

This is a **source candidate**, not a deployed AWS automation. It has no background monitoring: someone must execute an allowed run, and ChatGPT only reads connected GitHub reports when requested or with separately approved scheduling. GitHub may not automatically surface newly created private repos to the existing ChatGPT connector until access is granted. Synthetic PASS never authorizes financial transactions. 
