# R31 Stage 4 — Nine-File Source Change Review and Minimal Original-UI Candidate

Date: 2026-11-29 IST. Scope: **AWS Firebase login container only**, not U5J private-multisite application. No Docker, DB, Caddy or live runtime changes in this source revision.

## Exact immutable inputs

- **Currently running AWS login image**: `sha256:f1b4c1376a4665de8eea49bb8c18283d743622549a3d4206ca445df32bb262f5`, whose Docker label was reported by the operator as source commit `0d60f11f4ababea3b4d39f784dcb4949ac050ead`.
- **Earlier proposed R31 candidate**: `sha256:6964528787a1ff669464e7e4a9d35f219238390dbee1d33d3cc5913e9a257555`, source commit `5668d2f652c5e7ecc143604c44814f7122a852bf`. The local private Docker build log corroborated that candidate digest and tag, but **did not attest runtime image contents**.
- Operator's R31 source parity tool: original Dockerfile **18 copied sources**, earlier candidate **26**, **zero removals**, **eight additions**, **nine modifications** including four UI assets. Result was `R31_STAGE4_PARITY_RELEASE_DECISION=BLOCKED_PENDING_SOURCE_CHANGE_REVIEW`.
- Existing original runtime: **one Docker network**, Caddy service alias, **two bind mounts** (one read-only), **11 runtime environment entries**, one tmpfs, `unless-stopped`, UID `10001:10001`, read-only rootfs and no published host ports. The full original container/image/network Docker inspect is backed up privately on the host in root-only 0700/0600 files; **the backup is not an executable rollback**.

## Exact nine original files modified by earlier candidate

GitHub source and blob comparison between the two exact commits identified:

| Original copied source file | Observed change | Release consequence |
|---|---|---|
| `staging/aws_login_v150/requirements.txt` | Added `openpyxl` | Dependency change outside metadata-status scope |
| `dashboard_source/index.html` | Added Payment Received reports, SOL grouping, payment evidence and Database Update nested tabs; original element IDs remained | Visible UI navigation changed; not an unchanged-original UI |
| `dashboard_source/dashboard_theme.css` | Added payment/database UI styling | Visible UI style changed |
| `staging/aws_login_v150/app.py` | Registers payment-evidence, payment-received and reconciliation-readiness routes plus several R31 flag-gated blueprints including Database Status | Broader public login routing surface than requested |
| `staging/aws_login_v150/tower_readonly.py` | Injects GitHub Workstream board into engineering Control Tower, changes browser refresh 90s to 10 minutes | Reorganizes original engineering-monitoring UI |
| `staging/aws_login_v150/project_workspace.py` | Adds `sort_order` SQLite column/index with `ALTER TABLE`, owner task-bucket reordering API and order-sensitive behavior | Persistent host SQLite schema migration and task workflow change |
| `staging/aws_login_v150/workspace_ui.html` | Replaces original task filter/cards with P0/P1/P2 lanes, reorder and completed archive | Existing user interface behavior differs |
| `staging/aws_login_v150/tower_theme.css` | Adds GitHub board/task lane styles and **`#obstructions > article:nth-child(2), #tasks{display:none!important}`** | Suppresses rendering of original Control Tower DOM sections |
| `staging/railway_public/pipeline_data.py` | GitHub data cache `TTL_SECONDS` changed from 300 to 600 | Monitoring freshness changes |

Unchanged among earlier candidate's original packaged files: `dashboard_sessions.py`, `dashboard_login_pages.py`, `login.html`, `login.css`, `login.js`, `dashboard.js`, `account.js`, `dil_floating_assistant.js`, `pipeline.html`. The other nine are the modified files above.

The eight added files in the earlier candidate were `payment_evidence_upload.py`, `payment_received_ledger.py`, `payment_received_reports.py`, `reconciliation_readiness.py`, `reconciliation_review_adapter.py`, `r31_currency.py`, `r31_admin_database_status_readonly.py`, `github_workstream_board.html`. These additions and changed files are not automatically approved for a metadata-only Database Status release.

**Decision: DO NOT deploy existing candidate** `sha256:696452...5555` for the status-only in-place change. Its source diverges from the immutable currently running AWS UI and includes an unrequested persistent local SQLite migration and visually hidden original sections.

## Corrected minimal *source-only* candidate (this branch)

This branch starts from **exact original live AWS source commit `0d60f11f4ababea3b4d39f784dcb4949ac050ead`**, not the broader 5668 candidate. It deliberately preserves all original source files and copies, including the original dashboard, Login, Control Tower, workspace/task UI and pipeline monitoring.

**Only changes required for the future Database Status page**:

1. `staging/aws_login_v150/app.py`: one added guarded blueprint-registration block (default OFF unless exact `SBI_R31_DB_STATUS_ENABLED=admin-readonly-metadata-v1`), and fail-closed concurrent staging/RLS flag rejection. All other original app statements unchanged.
2. `staging/aws_login_v150/r31_admin_database_status_readonly.py`: exact byte-identical approved metadata-only catalog module from earlier reviewed source, Git blob SHA `9fa41bd90aad752cdb425b275da5ab3da0325dea`. Requires actual enabled Firebase `dil_dashboard=true`, `dil_admin=true`, and `disabled=false`, fixed private secret file `/run/secrets/r31-dbstatus.conninfo`, read-only Unix PostgreSQL socket, dedicated zero-financial-grant role; error fails closed.
3. `staging/aws_login_v150/Dockerfile.r31_dbstatus_exact_original_ui_candidate`: byte-for-byte original Dockerfile body with only (a) psycopg3 installation, (b) single new status module `COPY`, and (c) empty root-owned `/run/secrets` mountpoint, plus explanatory comments. **Original 18 COPY sources retained**; no `openpyxl` or extra payment/reconciliation GitHub workstream module added.
4. A **new focused source-only test and workflow** prove original packaged UI files are unchanged, original `app.py` retains exact content after subtracting the single guarded hook, Dockerfile keeps exact original contents after subtracting the three permitted additions, and status module matches vetted blob SHA. They neither build a Docker image nor touch AWS.

**No old U5J Invoice/Credit Note UI is copied into this AWS image.** The approved U5J private top-level document tabs and GST Report placement remain a *separate* app; this project decision only protects the original AWS login and its R31 metadata page.

## Still outstanding before any permanent in-place cutover

- Execute the **new minimal-source parity check** and changed-scope verification; the source artifacts here are *prepared*, not necessarily CI-passed.
- Build a new, distinct immutable **minimal status-only image** under independent operator approval; **do not retag/overwrite/delete the prior candidate or original live image**. Review image dependency and source identity.
- Preserve the original runtime's two existing mounts, 11 environment entries, one tmpfs, network alias, restart policy, Firebase credential mount and original command; privately construct and validate an executable rollback, not just the existing Docker inspect backup. Keep raw config off GitHub and ChatGPT.
- Operator-authorize only two additional read-only mounts (host PostgreSQL socket and private `r31-dbstatus.conninfo`) and two nonsecret status flags. Docker container recreation is a separately authorized live cutover. No new public domain, no Docker host ports, no finance SQL grants.
- Stage 5 HTTPS administrator vs nonadmin vs anonymous acceptance; original existing login/dashboard/Control Tower UI parity; only then consider status-only release successful.

```text
R31_ORIGINAL_AWS_LOGIN_IMAGE=UNCHANGED_OPERATOR_REPORTED
R31_EARLIER_CANDIDATE_UI_PARITY=BLOCKED
R31_MINIMAL_ORIGINAL_UI_CANDIDATE=SOURCE_ONLY_PREPARED
R31_MINIMAL_IMAGE=NOT_BUILT
R31_EXECUTABLE_ROLLBACK=NOT_TESTED
R31_PERMANENT_INPLACE_CUTOVER=NOT_AUTHORIZED
R31_DBSTATUS_APP_PG_CONNECTION=NOT_TESTED
R31_STAGE5_ADMIN_HTTPS_ACCEPTANCE=NOT_TESTED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```
