"""B12.5: method-level policy for the personal, read-only SSLIP candidate.

A Firebase session and an exact owner authorization are enforced separately
by the WSGI entrypoint. This policy restricts state-changing routes, not
network access, and is deliberately independent of Flask for offline tests.
"""

from __future__ import annotations

import re

READ_ONLY_METHODS = frozenset({"GET", "HEAD"})
PUBLIC_METHODS = {
    "/healthz": frozenset({"GET", "HEAD"}),
    "/login": frozenset({"GET", "HEAD"}),
    "/login.js": frozenset({"GET", "HEAD"}),
    "/login.css": frozenset({"GET", "HEAD"}),
    "/auth/config": frozenset({"GET", "HEAD"}),
    "/auth/csrf": frozenset({"GET", "HEAD"}),
    "/auth/session": frozenset({"POST"}),
}

# Each item is in-memory processing only. Feature-level CSRF and role checks
# still apply. A creator claim is NOT a financial finalization authorization.
SAFE_API_POSTS = frozenset({
    "/api/invoice-gst/annexure/parse",
    "/api/invoice-gst/preview",
    "/api/credit-notes/lookup",
    "/api/credit-notes/preview",
    "/api/payment-reconciliation/preflight",
    "/api/bulk-report/generate",  # Historical AWS source-only XLSX -> ZIP, no DB writes.
})

PERSONAL_WORKSPACE_POSTS = frozenset({
    "/control-tower/api/workspace",
    "/control-tower/api/workspace/reorder",
})
WORKSPACE_ITEM = re.compile(r"/control-tower/api/workspace/[A-Za-z0-9_-]{1,80}\Z")

# More restricted than feature flags: explicit irreversible operations never
# become available on this personal-browser entrypoint.
FINANCIAL_WRITE_PATHS = frozenset({
    "/api/invoice-gst/finalize",
    "/api/invoice-gst/cancellations",
    "/api/credit-notes/finalize",
})


def personal_request_permitted(
    path: str, method: str, *, evidence_upload: bool = False
) -> bool:
    """Fail closed for unknown state changes; read permissions are owner-scoped."""
    if not isinstance(path, str) or not path.startswith("/"):
        return False
    if not isinstance(method, str) or method not in {
        "GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"
    }:
        return False

    if path in PUBLIC_METHODS:
        return method in PUBLIC_METHODS[path]

    if method in READ_ONLY_METHODS:
        return True

    if path in FINANCIAL_WRITE_PATHS:
        return False

    if path == "/auth/logout":
        return method == "POST"

    if path.startswith("/api/"):
        if method != "POST":
            return False
        if path in SAFE_API_POSTS:
            return True
        if path == "/api/payment-evidence/upload":
            # Source evidence is saved to private owner-scoped storage, never
            # financial ledger. Default off on internet-facing candidate.
            return evidence_upload
        return False

    if method == "POST" and path in PERSONAL_WORKSPACE_POSTS:
        return True
    if method in {"PATCH", "DELETE"} and WORKSPACE_ITEM.fullmatch(path):
        return True
    return False
