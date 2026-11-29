# R31 Stage 4 — Original Runtime Backup PASS; Permanent Image Build-Only Gate

Date: 2026-11-29 IST. No deployment has occurred in this branch.

## Previously accepted operator evidence

`R31_STAGE4_ORIGINAL_RUNTIME_BACKUP=CREATED_PRIVATE_ROOT_ONLY`, together with original container, image and network inspect files in a root-only 0700 generation and 0600 files on the existing AWS host. Original image pinned to `sha256:f1b4c1376a4665de8eea49bb8c18283d743622549a3d4206ca445df32bb262f5`. The running app was untouched. Existing runtime comprises one Docker network, Caddy service alias, two existing bind mounts (one read-only), eleven env entries, one tmpfs, restart `unless-stopped`, original app command, non-root UID 10001:10001, and read-only root filesystem.

**The full inspect backup is sensitive and is not a complete executable rollback**. Never paste inspect JSON, private env values, Firebase credentials, mount source paths or root backup contents into ChatGPT/GitHub. Do not call `docker system prune`, remove the original image, or overwrite the original runtime.

## Next boundary — ONE permanent replacement image build, not a deployment

A reviewed source script `r31_stage4_build_permanent_status_image_approved_only.py` prepares a **strict allowlist** build context containing only the source paths explicitly copied by `staging/aws_login_v150/Dockerfile.r31_permanent_admin_db_status_candidate`. It does NOT submit the entire repository, stored PostgreSQL conninfo file, private host data or any root backup to the Docker build daemon. The Dockerfile includes the existing login and Control Tower, the admin-only `r31_admin_database_status_readonly` blueprint, and psycopg3, but not isolated PostgreSQL QA writers or non-authorized financial execution modules.

The script checks the exact clean source SHA, verifies original image still running unchanged, original immutable image still locally available, confirms at least one protected backup generation exists, and checks Dockerfile COPY source list for symlink/path traversal hazards. It **requires interactive authorization** `AUTHORIZE_R31_BUILD_PERMANENT_IMAGE_ONLY` before writing a new image into local Docker storage. The image tag is `sbi-r31-dbstatus-permanent:<source sha 12 chars>`; the operator must capture the actual built `sha256:` image ID displayed on success, not assume it exists until the build reports PASS.

Its Docker build output remains in an operator-protected 0600 log file under the root-only backup root. The script prints only the image ID and safe status fields and never starts a new container or touches existing Caddy, Firebase, PostgreSQL roles/HBA, financial data or service networks.

Image-build authorization is **not** cutover authorization. Do not add `SBI_R31_DB_STATUS_ENABLED` to the currently running container, change its existing mounts, overwrite the private PostgreSQL DSN file, or grant more PostgreSQL business access.

## Why separate image build from release

The existing login is Docker-run-managed rather than Compose-managed. Actual installation of two new PostgreSQL read-only mounts requires *recreating the current container* under a controlled, explicit original-runtime preservation and rollback procedure. The root-only inspect backup does not itself reconstruct all Docker launch settings. To cut over safely, the owner must first approve an exact launch contract preserving prior bind sources/dests, env values, tmpfs, network aliases, restart, health, Caddy routing and Firebase secrets, and a rollback execution order. All sensitive source values stay local to AWS. The build-only activity changes image storage but **cannot affect the running app**.

After a successful build, proceed to the final in-place cutover approval; then Stage 5's real admin/anon/nonadmin HTTPS acceptance. Previous finance and Stage 3 QA passes need no historical rerun.

## Current status

```text
R31_PHASE_B_ROLE_AUTH=PASS_OPERATOR_REPORTED
R31_STAGE3_SECRET_FILE=CREATED_OPERATOR_REPORTED
R31_STAGE4_ORIGINAL_PRIVATE_RUNTIME_INSPECT_BACKUP=PASS_OPERATOR_REPORTED
R31_STAGE4_PERMANENT_CANDIDATE_IMAGE=SOURCE_READY_NOT_BUILT
R31_STAGE4_PERMANENT_INPLACE_CUTOVER=NOT_AUTHORIZED
R31_STAGE5_ADMIN_NONADMIN_HTTPS_E2E=NOT_TESTED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```
