"""Stage 16.32 nonproduction candidate — archived from conversation.

Fail-closed verified Firebase identity -> RLS owner check.
Not integrated into a live app, not a released authentication design.
"""
from firebase_admin import auth
from flask import request
from dashboard_sessions import firebase_app, SESSION_COOKIE

class OwnerBindingError(RuntimeError):
    pass

def verified_owner_uid():
    cookie = request.cookies.get(SESSION_COOKIE)
    if not cookie:
        raise OwnerBindingError("SESSION_REQUIRED")
    identity = auth.verify_session_cookie(
        cookie, check_revoked=True, app=firebase_app()
    )
    uid = identity.get("uid")
    if not isinstance(uid, str) or not uid:
        raise OwnerBindingError("INVALID_IDENTITY")
    user = auth.get_user(uid, app=firebase_app())
    if user.disabled or (
        user.custom_claims or {}
    ).get("dil_dashboard") is not True:
        raise OwnerBindingError("OWNER_NOT_AUTHORIZED")
    return uid

def verify_readonly_rls_connection(conn):
    uid = verified_owner_uid()
    with conn.transaction():
        with conn.cursor() as cur:
            cur.execute("SET TRANSACTION READ ONLY")
            cur.execute("""
                SELECT
                    session_user = current_user,
                    sbi_auth.current_owner_uid(),
                    current_setting('transaction_read_only'),
                    row_security_active('sbi.invoices'),
                    row_security_active('sbi.payments'),
                    row_security_active('sbi.allocations'),
                    row_security_active('sbi.reconciliation_runs'),
                    r.rolsuper,
                    r.rolbypassrls,
                    has_table_privilege(
                        current_user,'sbi.invoices','INSERT'
                    )
                FROM pg_roles r
                WHERE r.rolname = session_user
            """)
            row = cur.fetchone()
            if (
                row is None
                or row[0] is not True
                or row[1] != uid
                or row[2] != "on"
                or any(v is not True for v in row[3:7])
                or any(v is not False for v in row[7:10])
            ):
                raise OwnerBindingError("RLS_OWNER_BINDING_DENIED")
    return True
