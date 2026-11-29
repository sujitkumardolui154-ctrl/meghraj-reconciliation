# R31 Stage 4 — Corrected Minimal Original-UI Docker Image: Build-Only Operator Gate

Date: 2026-11-29 IST. **Source-only preparation; no AWS runtime modifications or new image executed by this commit.**

## Already verified; do not repeat

- Original running AWS login image `sha256:f1b4c1376a4665de8eea49bb8c18283d743622549a3d4206ca445df32bb262f5`, exact original source `0d60f11f4ababea3b4d39f784dcb4949ac050ead`, one network, Caddy upstream alias, two original binds, eleven environment settings, one tmpfs, restart unless-stopped, nonroot `10001:10001`, immutable read-only rootfs, no host ports.
- Restricted PostgreSQL SCRAM role authenticated on local Unix socket; host-only DSN secret staged with owner UID10001 and mode0600, root-only parents, no app mounts yet.
- The exact original container/image/network Docker inspect JSON is privately saved root-only under `/var/backups/sbi-r31-dbstatus-runtime`; backup **does not itself prove executable rollback**. The existing original immutable image must remain available.
- Former broad candidate image `sha256:6964528787a1ff669464e7e4a9d35f219238390dbee1d33d3cc5913e9a257555` build was locally corroborated; however its source differs from original UI (9 existing files changed, 8 added, 4 UI files changed). **Do not deploy or retag this old broad candidate.**
- Corrected status-only source rooted at the original AWS commit; GitHub Actions exact original UI parity source test PASS on `84b0926a8d285d53f4d10a63eee8f381213358a8`.

## Only authorized next action

The script `staging/existing_preview_deployment/r31_minimal_original_ui_build_image_approved_only.py` is a new, dedicated **build-only** host operator tool. It requires a clean pinned SHA worktree, repeats *only the changed-scope exact original-UI source parity test*, verifies the unchanged original login image and runtime, and confirms the previous root-only inspect backup exists. It assembles a throwaway, exact **19 source file allowlist build context** (original 18 unchanged sources plus one reviewed metadata blueprint), never exposing host secrets or the repository's `.git` to Docker build.

The image tag is `sbi-r31-dbstatus-minimal:<new build source SHA first 12 chars>`, distinct from both the original running image and the old broad candidate. It fails closed if the tag already exists (no overwrite/retag). It needs explicit typed authorization:

```text
AUTHORIZE_R31_MINIMAL_ORIGINAL_UI_IMAGE_BUILD_ONLY
```

The build log is written privately to a root-only 0600 file under the existing `/var/backups/sbi-r31-dbstatus-runtime/` directory; never paste its contents into GitHub or ChatGPT. Docker image assembly may temporarily use the Docker build engine and storage/network to download public packages, but **no long-running production container is created/replaced**, no Caddy rule or Firebase environment changed, no database connection attempted, and no finance writes.

A successful report must include `R31_MINIMAL_CANDIDATE_IMAGE_BUILD=PASS` and a new sha256 image ID; operator should retain the ID. The source/image label matching is not cryptographic image attestation.

## Separate remaining gates

1. Review candidate image after build and ensure original AWS login source/UI remains preserved; build only is not functional live browser acceptance.
2. Privately prepare exact original Docker `run` settings from backed-up secrets, binds, named network alias, one tmpfs, restart and resource/security controls; approve and validate executable rollback. Do not put raw Docker inspect/env/secret into chat.
3. Explicitly authorize one permanent **in-place** existing AWS login cutover, retaining the current Caddy `/control-tower/*` route and adding only these read-only mounts:
   - `/var/run/postgresql:/var/run/postgresql:ro`.
   - `/var/lib/sbi-r31-dbstatus/secrets/r31-dbstatus.conninfo:/run/secrets/r31-dbstatus.conninfo:ro`.
   Plus two nonsecret env settings `SBI_R31_DB_STATUS_ENABLED=admin-readonly-metadata-v1` and `SBI_R31_DB_STATUS_DSN_FILE=/run/secrets/r31-dbstatus.conninfo`.
4. Authenticate **two real Firebase principals (administrator vs nonadmin)** and anonymous HTTPS; confirm original Login/Control Tower/dashboard parity and status-only metadata; fail closed or rollback otherwise.

Do not merge U5J separate private invoice/credit/GST application or unlock finance reconciliation. Historical QA tests remain accepted.

```text
R31_ORIGINAL_AWS_LOGIN=UNCHANGED
R31_MINIMAL_SOURCE_PARITY=PASS_PREVIOUS_GITHUB_CI
R31_MINIMAL_BUILD_SCRIPT=PREPARED_NOT_EXECUTED
R31_MINIMAL_CANDIDATE_IMAGE=NOT_YET_BUILT
R31_PERMANENT_INPLACE_CUTOVER=NOT_AUTHORIZED
R31_EXECUTABLE_ROLLBACK=NOT_VALIDATED
R31_ADMIN_HTTPS_E2E=NOT_TESTED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```
