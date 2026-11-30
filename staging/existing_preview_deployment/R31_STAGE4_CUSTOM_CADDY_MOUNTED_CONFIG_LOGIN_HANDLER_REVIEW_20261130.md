# R31 Stage 4 — Mounted Caddyfile Custom: Login Handler Target Inspection

Date: 30 November 2026 IST. Operator-supplied AWS terminal screenshot, read-only source checks.

## Last live evidence

```text
R31_CADDY_DIAG_SCRIPT_SYNTAX=PASS
R31_ROLLBACK_READINESS_SOURCE=PASS_PINNED_CLEAN
R31_ROLLBACK_READINESS_ORIGINAL_LOGIN=PASS_RUNNING_UNCHANGED
R31_ROLLBACK_READINESS_NEW_IMAGE=PASS_IMMUTABLE_PINNED_NONROOT
R31_ROLLBACK_READINESS_NEW_IMAGE_DIGEST=sha256:a493c8f4372b75b234d19e29c55d4b007d0a601801e9f8396d0e56400b941930
R31_ROLLBACK_READINESS_PRIVATE_BACKUP=PASS_STATIC_ORIGINAL_PROFILE_IDENTICAL
R31_ROLLBACK_READINESS_CURRENT_VS_BACKUP=PASS_NO_STATIC_DRIFT
R31_CADDY_DIAG_LIVE_MOUNTED_FILE=PASS_READONLY
R31_CADDY_DIAG_MOUNTED_CONFIG_CLASS=CUSTOM_OR_UNRECOGNIZED
R31_CADDY_DIAG_STRICT_EXPECTED_UPSTREAM_COUNT=0
R31_CADDY_DIAG_DIRECT_EXPECTED_UPSTREAM_COUNT=0
R31_CADDY_DIAG_EXPECTED_TOKEN_ON_PROXY_LINES=0
R31_CADDY_DIAG_PROXY_DIRECTIVES_COUNT=5
R31_CADDY_DIAG_KNOWN_HISTORICAL_UPSTREAM_LINES=0
R31_CADDY_DIAG_VARIABLE_PROXY_DIRECTIVES=0
R31_CADDY_DIAG_IMPORT_DIRECTIVES=0
R31_CADDY_DIAG_LOGIN_MATCHER_LINES=1
R31_CADDY_DIAG_SITE_TEMPLATE_LINES=1
R31_CADDY_DIAG_CADDYFILE_CONTENT=NOT_DISCLOSED
R31_CADDY_DIAG_UPSTREAM_HOSTS=NOT_DISCLOSED
R31_CADDY_DIAG_CLASSIFICATION=NO_EXPECTED_DIRECT_UPSTREAM_REQUIRES_PRIVATE_REVIEW
R31_CADDY_DIAG_ACTUAL_LOADED_RUNTIME_ROUTE=NOT_VERIFIED
R31_CADDY_DIAG_ALIAS_HANDOFF_OR_ROLLBACK=NOT_TESTED
R31_CADDY_DIAG_CUTOVER_AUTHORIZATION=NOT_GRANTED
R31_CADDY_HANDOFF_NETWORK=PASS_CADDY_AND_LOGIN_SHARE_BRIDGE
R31_CADDY_HANDOFF_ACTIVE_ALIAS=PASS_UNIQUE_PINNED_ORIGINAL
R31_CADDY_HANDOFF_RESERVED_ROLLBACK_NAMES=PASS_UNUSED
R31_CADDY_DIAG_OLD_LOGIN=PASS_RUNNING_UNCHANGED
R31_CADDY_DIAG_NEW_IMAGE=PASS_PINNED_UNLAUNCHED
R31_CADDY_DIAG_DOCKER_CADDY_MUTATIONS=NONE
R31_CADDY_DIAG_POSTGRES_SQL=NONE
R31_CADDY_DIAG_ORIGINAL_CONFIG=NOT_MODIFIED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```

## Grounded interpretation

The **mounted** Caddyfile differs from every known source Caddyfile in the repository. Five proxy directives exist but **none contains the expected direct target** `sbi-login-workspace:8080`. There is one `@login path` matcher, Caddy and the original running login share a Docker bridge, and the original service's alias is unique. This is a real source-to-mounted-file routing difference, **not merely whitespace**.

It is **not yet known** which upstream the `handle @login` route uses, whether the mounted file matches Caddy's **loaded in-memory** configuration, or whether login HTTPS currently uses another valid backend. Neither current site failure nor unauthorized backend access is established from this count-only check.

## Next operation: read-only target classification only

The new `r31_caddy_login_handler_target_readonly.py`:

- Re-verifies the clean pinned Git source, unchanged original live login, protected runtime backup, immutable new candidate, Caddy/login shared private network, unique original service alias and unused reserved names.
- Reads the existing host-mounted Caddyfile privately via the already reviewed bounded, symlink-refusing Caddyfile reader; neither the Caddyfile nor its mount source is disclosed.
- Locates exactly one simple `handle @login { ... }` block (otherwise classifies or fails closed); parses direct `reverse_proxy` targets within it. For recognized direct upstreams, it compares privately against the actual original container's private Docker network aliases/IP and the expected internal port, without printing hostnames/IPs or target values.
- Reports only a fixed result class: points to original container, other/unresolved target, indirect/mixed route, no direct proxy, Caddy localhost, or unsupported syntax.
- Does not edit/reload Caddy, change Docker, run HTTP requests, query PostgreSQL, delete/rename containers, print env/secret values, or authorize cutover.

**Even if the handler refers to the original container**, this does not prove the actual loaded Caddy config, DNS cache or ability to transfer its alias after Docker rename. Any unresolved or unsupported classification continues to block the in-place release; do not reinterpret it as successful HTTPS routing.

## Deployment position

```text
R31_WORKSPACE_SNAPSHOT_MEMORY_RESTORE=PASS_OPERATOR_REPORTED
R31_MINIMAL_STATUS_ONLY_IMAGE=PASS_BUILT_OPERATOR_REPORTED
R31_ORIGINAL_LOGIN_CONTAINER=RUNNING_UNCHANGED
R31_MOUNTED_CADDYFILE=UNRECOGNIZED_CUSTOM
R31_CADDY_UPSTREAM_EXPECTED_DIRECT_MATCH=0
R31_LOGIN_HANDLER_TARGET_CLASSIFICATION=SOURCE_READY_NOT_RUN
R31_CADDY_LOADED_RUNTIME_ROUTE=NOT_VERIFIED
R31_CADDY_ALIAS_HANDOFF=NOT_TESTED
R31_RETAINED_ORIGINAL_LIVE_ROLLBACK=NOT_TESTED
R31_PERMANENT_INPLACE_CUTOVER=NOT_AUTHORIZED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```
