# R31 Stage 4 — Existing Caddy Login Route Targets Other/Unresolved Backend

**Date:** 30 November 2026 IST. Operator provided latest AWS Ubuntu source-pinned read-only test output.

## Grounded operator result

```text
R31_CADDY_TARGET_SCRIPT_SYNTAX=PASS
R31_ROLLBACK_READINESS_SOURCE=PASS_PINNED_CLEAN
R31_ROLLBACK_READINESS_ORIGINAL_LOGIN=PASS_RUNNING_UNCHANGED
R31_ROLLBACK_READINESS_NEW_IMAGE=PASS_IMMUTABLE_PINNED_NONROOT
R31_ROLLBACK_READINESS_NEW_IMAGE_DIGEST=sha256:a493c8f4372b75b234d19e29c55d4b007d0a601801e9f8396d0e56400b941930
R31_ROLLBACK_READINESS_PRIVATE_BACKUP=PASS_STATIC_ORIGINAL_PROFILE_IDENTICAL
R31_ROLLBACK_READINESS_CURRENT_VS_BACKUP=PASS_NO_STATIC_DRIFT
R31_CADDY_HANDOFF_NETWORK=PASS_CADDY_AND_LOGIN_SHARE_BRIDGE
R31_CADDY_HANDOFF_ACTIVE_ALIAS=PASS_UNIQUE_PINNED_ORIGINAL
R31_CADDY_HANDOFF_RESERVED_ROLLBACK_NAMES=PASS_UNUSED
R31_CADDY_TARGET_LOGIN_HANDLER=PASS_ONE_BLOCK
R31_CADDY_TARGET_LOGIN_PROXY_DIRECT_COUNT=1
R31_CADDY_TARGET_LOGIN_PROXY_INDIRECT_COUNT=0
R31_CADDY_TARGET_ORIGINAL_LOGIN_REFERENCES=0
R31_CADDY_TARGET_UNRESOLVED_OR_OTHER_REFERENCES=1
R31_CADDY_TARGET_ROUTE_CLASS=LOGIN_HANDLER_TARGET_OTHER_OR_UNRESOLVED
R31_CADDY_TARGET_UPSTREAM_DETAILS=NOT_DISCLOSED
R31_CADDY_TARGET_LOADED_RUNTIME_CONFIGURATION=NOT_VERIFIED
R31_CADDY_TARGET_DNS_HANDOFF=NOT_TESTED
R31_CADDY_TARGET_INPLACE_CUTOVER=BLOCKED
R31_CADDY_TARGET_ORIGINAL_LOGIN=PASS_RUNNING_UNCHANGED
R31_CADDY_TARGET_NEW_IMAGE=PASS_PINNED_UNLAUNCHED
R31_CADDY_TARGET_DOCKER_MODIFICATIONS=NONE
R31_CADDY_TARGET_CADDYFILE_MODIFICATIONS=NONE
R31_CADDY_TARGET_DATABASE_QUERIES=NONE
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```

## Significance

The live **mounted** Caddyfile has one simple `handle @login` with exactly one direct `reverse_proxy` target and no indirect proxy in that block. The target does **not** match the original `sbi-login-workspace` Docker container's one-network aliases/name/IP. It could be a running alternative container on Caddy's network, a stale alias, an IP/hostname outside the shared network, or a target unsupported by the prior parser. The output does **not** say which.

This evidence **does not prove** that HTTPS login currently uses that mounted file. Caddy's running in-memory configuration may differ; no runtime Caddy config or external HTTPS session was checked. The original SBI app is running, but replacing that container might **not affect the actual configured login backend**. Thus the previously prepared retained-original Docker name handoff plan must **not** be executed, and **no Caddyfile or Docker changes** are authorized.

## Next narrow, read-only changed-scope classification

Use `staging/existing_preview_deployment/r31_caddy_upstream_docker_identity_readonly.py` from a clean SHA-pinned worktree. It privately:
- Validates immutable original login, candidate image and protected original runtime backup, plus existing Caddy network/alias uniqueness and reserved rollback names;
- Reads the already verified host-mounted Caddyfile and parses the **single simple login handler** to obtain one direct upstream endpoint, without displaying it;
- Enumerates only **running containers on the Docker networks to which the existing Caddy container is actually attached**, with bounded network/member counts. This includes Caddy's original shared login network and any additional Caddy-attached private network; it does not scan unrelated networks;
- Checks whether the target matches the pinned original login, Caddy itself, one other running container (including the known legacy preview), multiple containers across Caddy's networks, or none; reports the matching network **scope** as original shared, additional Caddy-attached, or no match, never the actual network name or endpoint.

A PASS from this classification means **only** that the underlying Docker identity relationship has been determined. It does not prove live loaded Caddy routing, HTTP status, Firebase session behavior or ability to perform a stop/rename/DNS transfer. An unmatched hostname may be valid outside the shared Docker network; do not infer intrusion or breakage.

No process restart, Docker rename, Caddy reload, TLS modification, new published port, PostgreSQL query, credential disclosure, financial apply or permanent deployment is part of this next inspection.

## Remaining release state

```text
R31_SQLITE_BACKUP_MEMORY_RESTORE=PASS_OPERATOR_REPORTED
R31_MINIMAL_STATUS_IMAGE=PASS_BUILT_NOT_LAUNCHED
R31_ORIGINAL_LOGIN=RUNNING_UNCHANGED
R31_CONFIGURED_CADDY_LOGIN_TARGET=OTHER_OR_UNRESOLVED
R31_CADDY_DOCKER_ENDPOINT_IDENTITY=READONLY_CLASSIFICATION_PENDING
R31_CADDY_LOADED_CONFIG=NOT_VERIFIED
R31_CADDY_LIVE_DNS_ALIAS_HANDOFF=NOT_TESTED
R31_RETAINED_ORIGINAL_RESTORE=NOT_LIVE_TESTED
R31_PERMANENT_INPLACE_CUTOVER=NOT_AUTHORIZED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```
