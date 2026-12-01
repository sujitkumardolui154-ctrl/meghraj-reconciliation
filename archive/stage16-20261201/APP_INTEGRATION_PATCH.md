# Stage 16.44 — Application patch provenance

**Source target:** `/tmp/sbi-stage16-integration/app.py` extracted from existing `sbi-b12-personal-candidate:stage7-fixed` image. Output `/tmp/sbi-stage16-integration/app_stage16.py`.

The conversation-driven patch locates a unique exact source line `install_sessions(app)` and inserts the following Python at the same indentation level *after* that call:

```python
# Stage 16: disabled-by-default isolated owner route.
from os import environ as _stage16_environ
if _stage16_environ.get("SBI_STAGE16_ISOLATED_ROUTE_ENABLED") == "qa-readonly-v1":
    from sbi_stage16_38_route import create_stage16_blueprint
    from sbi_stage16_44_connector import restricted_connection
    app.config["STAGE16_ISOLATED_ROUTE_ENABLED"] = True
    app.register_blueprint(create_stage16_blueprint(restricted_connection))
```

The `app_stage16.py` source depends on the exact AWS image `/app/app.py`, which is **not available in this archival GitHub write**; this record does not claim a complete or byte-identical copy of that AWS source. Do not replace the existing application entrypoint using this snippet without source checkout/diff review.

Final Stage 16.46 candidate Docker image: `sbi-stage16-integrated:qa-v1` (operator-reported short image ID `fadbc7dbf883`). No LIVE container changes.

The initial source connector stub threw `RuntimeError("OWNER_BINDING_NOT_PROVISIONED")`; the follow-up Stage 16.45 candidate connector is preserved separately. Neither supplied actual Firebase credentials or deployed a live route.

**Status:** archived patch design only; real E2E/rollback pending; financial apply and production release BLOCKED.
