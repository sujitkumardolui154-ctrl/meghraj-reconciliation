# R31 Stage 4 — Original Runtime Profile PASS (Operator Evidence)

**2026-11-29 IST — User-provided AWS terminal evidence**

```text
R31_STAGE4_PROFILE_SOURCE=PASS_PINNED_CLEAN
R31_STAGE4_PROFILE_LOGIN_CONTAINER=PASS_UNIQUE_PINNED_ORIGINAL
R31_STAGE4_PROFILE_NONROOT_READONLY_NO_HOST_PORTS=PASS
R31_STAGE4_PROFILE_NETWORK_COUNT=1
R31_STAGE4_PROFILE_OLD_MOUNTS=2
R31_STAGE4_PROFILE_OLD_MOUNT_TYPES=BIND_2_VOLUME_0_TMPFS_0
R31_STAGE4_PROFILE_OLD_MOUNTS_READ_ONLY=1
R31_STAGE4_PROFILE_OLD_ENV_COUNT=11
R31_STAGE4_PROFILE_DOCKER_COMPOSE_MANAGED=NO
R31_STAGE4_PROFILE_CADDY_UPSTREAM_ALIAS=PRESENT
R31_STAGE4_PROFILE_ORIGINAL_RESTART_POLICY=unless-stopped
R31_STAGE4_PROFILE_ORIGINAL_TMPFS_COUNT=1
R31_STAGE4_PROFILE_ORIGINAL_ENTRYPOINT=IMAGE_DEFAULT
R31_STAGE4_PROFILE_ORIGINAL_COMMAND=PRESENT
R31_STAGE4_PROFILE_ENV_VALUES_MOUNT_SOURCES=NOT_DISCLOSED
R31_STAGE4_PROFILE_PRIVATE_RUNTIME_BACKUP=REQUIRED_BEFORE_CUTOVER
R31_STAGE4_PROFILE_DOCKER_MODIFICATIONS=NONE
R31_STAGE4_PROFILE_DATABASE_QUERIES=NONE
R31_STAGE4_PROFILE_STATUS=READONLY_ACCEPTED_FOR_RELEASE_DESIGN
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```

## Accepted scope and effect

The original AWS login's Docker runtime was inspected using the read-only, SHA-pinned Stage 4 script and remained intact. The original image ID passed, one network retained the Caddy service alias, the container runs as a non-root user with read-only rootfs/no host ports, and source exposed **two existing bind mounts (one read-only), 11 environment settings, restart policy unless-stopped, one tmpfs and an explicit command**. Docker Compose is **not** managing this container. The script did not modify Docker, Caddy, PostgreSQL or secret files.

This proves configuration *shape*, NOT that its actual environment, bind sources/destinations and network endpoints have been captured for a safely reversible replacement. The remaining new trust boundary (host socket + private DSN file) is not installed in the running login.

## Next mandatory operator-authorized activity

Create a sensitive root-only original runtime backup on the SAME AWS host, via guarded `r31_stage4_backup_original_runtime_approved_only.py`. It uses only the immutable original container, original image and sole existing Docker network `inspect` metadata. The script verifies all previously accepted characteristics, rechecks original container identity after an explicit interactive authorization, and privately backs up three full inspect JSON documents in a 0700 root-only directory with 0600 files. It **does not print or upload inspect JSON, environment values, secrets, private network endpoints or bind sources**. It neither starts/stops/recreates any Docker container, nor queries the database.

This host filesystem WRITE requires separate change approval and backup custody by the authorized owner/DBA. Prompt string: `AUTHORIZE_R31_PRIVATE_ORIGINAL_RUNTIME_BACKUP_ONLY`. The backup will **not** automatically produce a rollback command; the existing original image must be retained, original runtime launch details need an independent owner signoff, and the new immutable image/mounts must be reviewed before cutover. Do not paste `docker inspect`, backup file contents, or raw environment files into ChatGPT or GitHub.

## No changes to locks

```text
R31_STAGE4_ORIGINAL_PROFILE=PASS_OPERATOR_REPORTED
R31_STAGE4_PRIVATE_RUNTIME_BACKUP=SOURCE_PREPARED_NOT_EXECUTED
R31_STAGE4_ORIGINAL_IMAGE_STILL_ACTIVE=OPERATOR_VERIFIED
R31_STAGE4_PERMANENT_IN_PLACE_RELEASE=NOT_AUTHORIZED
R31_STAGE5_ADMIN_HTTPS_ACCEPTANCE=NOT_TESTED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```
