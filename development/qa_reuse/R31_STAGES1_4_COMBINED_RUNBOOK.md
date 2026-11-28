# R31 — Stages 1–4 combined acceptance (one safe read-only gate)

**Date:** 29 November 2026 IST. **Target:** existing AWS Lightsail app at https://sbi-preview.13-232-241-221.sslip.io/login. No temporary application, new hosting or domain purchase.

**Combined status/preflight, NOT automatic deployment approval.** Stages 2–4 need real source security, actual integration and independent authorization; passing an offline source test does not grant approval.

## Earlier QA already completed — REUSE, DO NOT REPEAT

- Stage 1 owner evidence source reader: GitHub CI run 46182879442 PASS, source only. AWS operator-reported 14 of 14 targeted cases passed across corrected runs, not in one single 14-case run.
- Stage 2 login and rollback metadata: operator-reported eight of eight targeted mock tests PASS. Existing live login did not have a configured private SQLite payment-evidence directory; source not ready for permanent API.
- Central PostgreSQL source-discovery GitHub run 46183823712 PASS, metadata mocks only. A separate operator-reported host PG16 main catalog check found both selectable financial summary objects and the restricted read-only report login. This is NOT employee-level RLS proof.
- Prior two non-admin Firebase HTTPS sign-ins, private QA database RLS catalog, mock single-route 11/11 cases and existing Lightsail Caddy/image baseline: reuse in their recorded scopes.
- Previous synthetic mTLS, PKI/DNS design, and historical rollback-design suites will NOT be rerun.

See r31_stages1_4_evidence.json for eight prior evidence entries. The new workflow runs only newly added combined-gate regression tests.

## Four stages, one decision

| Stage | Validation | Current state |
| --- | --- | --- |
| 1 — Central summary schema | One existing vetted pg_catalog-only SQL query on PG16 local socket. Reports two summary schemas and column types; NO financial row reads. | SQL prepared; actual AWS output is still needed |
| 2 — Data-source authorization | Approved source/employee-record mapping, restricted read-only identity model, safe tenant enforcement. | BLOCKED: employee authorization contract not independently approved |
| 3 — Permanent backend integration | Existing app central PG connector, source trust boundary, no QA-only adapter repoint. | BLOCKED: real central-PG permanent API not implemented |
| 4 — Security & rollback | Independent public URL/access, secrets, credential delivery, container boundaries, rollback and change sign-off. | BLOCKED: production runtime approval not granted |

An apparent employee key name or branch/SOL value never grants employee access. Reporting SELECT privileges and isolated QA RLS are not proof of tenant isolation for main financial summaries.

## Single operator-run combined command (AWS only, READ-ONLY)

Complete the NEW targeted GitHub CI first. The operator must already have approval to use the exact existing local postgres read-only catalog connection. No credentials are requested or printed. The prior SHA-pinned stage-1 metadata SQL file remains unchanged and is checked by Git blob hash before use.

~~~bash
set -euo pipefail
# Set BASE to your known existing checkout of this repository on AWS.
BASE=/home/ubuntu/sbi-r31-central-summary/source
TARGET=/home/ubuntu/sbi-r31-stages1-4/source
BRANCH=feature/sbi-r31-stages1-4-combined-readonly-20261129
SHA=<FINAL_SUCCESSFUL_GITHUB_CI_SHA>

git -C "$BASE" rev-parse --is-inside-work-tree >/dev/null
test ! -e "$TARGET"
git -C "$BASE" fetch --no-tags origin "refs/heads/$BRANCH"
test "$(git -C "$BASE" rev-parse FETCH_HEAD)" = "$SHA"
mkdir -p /home/ubuntu/sbi-r31-stages1-4
git -C "$BASE" worktree add --detach "$TARGET" "$SHA"

# First: source-only check; no database request. Exit 2 means safely BLOCKED.
python3 -B -u "$TARGET/development/qa_reuse/r31_stages1_4_combined.py" \
    --source-sha "$SHA" --mode source-only || test "$?" -eq 2

# Second: ONLY if existing local PG16 catalog access is already authorized.
# Executes one vetted read-only SQL catalog query, no financial data rows.
python3 -B -u "$TARGET/development/qa_reuse/r31_stages1_4_combined.py" \
    --source-sha "$SHA" --mode aws-readonly-schema || test "$?" -eq 2
~~~

The combined script prints only aggregate object/column counts and fixed status codes, not schema names, personal IDs, private paths, bank data or secrets. An authorized DBA can review the exact source SQL metadata output locally to determine the real future adapter contract.

**Expected:** Stage 1 becomes PASS_CATALOG_METADATA_ONLY if the actual SQL runs successfully; Stages 2–4 remain BLOCKED; financial Apply stays LOCKED; production release stays BLOCKED. A nonzero overall approval status is deliberate, not a reason to bypass controls.

If AWS is unavailable, perform only the offline source-only check and do not describe Stage 1 SQL as executed.

## Targeted engineering sequence after the metadata result

1. Review actual columns to determine a separately approved employee-to-financial-record binding. If no protected binding exists, restrict the common summaries to specifically authorized admins or create separately reviewed tenant-bound read-only views.
2. Select the real permanent source: existing owner-filtered SQLite ledger (currently no verified mount) **or** central PostgreSQL financial summaries with reviewed tenant mapping. Do not create an empty ledger to bypass source readiness.
3. Implement the approved permanent read-only business API against that real authorized source, preserving Firebase identity and tenant scope, no unapproved credentials in public login, and no QA adapter repointed to finance main.
4. Obtain network/credentials/rollback sign-off, authorize the actual permanent release, then perform targeted real HTTPS employee A/B positive/negative tests and independently verify unchanged financial locks and rollback.

The older external mTLS plan is not automatically waived; independent security scope approval is needed if using an alternate employee-access architecture.

**Invariants:** no old QA suite replay, no DDL/DML, no Docker/Caddy/DNS/role changes, no financial writes, no deployment, no release authorization. Finance Apply LOCKED. Production BLOCKED.
