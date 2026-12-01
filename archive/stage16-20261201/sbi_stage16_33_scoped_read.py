"""Stage 16.33 nonproduction reference, archived from conversation."""
from sbi_stage16_32_owner_binding import (
    verified_owner_uid,
    OwnerBindingError,
)

QA_DB = "sbi_stage16_disposable_qa"
TABLES = (
    "sbi.invoices",
    "sbi.payments",
    "sbi.allocations",
    "sbi.reconciliation_runs",
)

def read_own_invoice_ids(conn, limit=20):
    if type(limit) is not int or not 1 <= limit <= 100:
        raise OwnerBindingError("INVALID_LIMIT")
    uid = verified_owner_uid()
    with conn.transaction():
        with conn.cursor() as cur:
            cur.execute("SET TRANSACTION READ ONLY")
            cur.execute("""
                SELECT current_database(),
                       session_user,
                       current_user,
                       current_setting('transaction_read_only'),
                       sbi_auth.current_owner_uid(),
                       r.rolcanlogin,
                       r.rolsuper,
                       r.rolbypassrls
                FROM pg_catalog.pg_roles r
                WHERE r.rolname = session_user
            """)
            identity = cur.fetchone()
            if (
                identity is None
                or identity[0] != QA_DB
                or identity[1] != identity[2]
                or identity[3] != "on"
                or identity[4] != uid
                or identity[5] is not True
                or identity[6] is not False
                or identity[7] is not False
            ):
                raise OwnerBindingError("DB_IDENTITY_DENIED")
            for table in TABLES:
                cur.execute("""
                    SELECT row_security_active(%s::regclass),
                           has_table_privilege(
                               current_user, %s, 'INSERT'
                           ),
                           has_table_privilege(
                               current_user, %s, 'UPDATE'
                           ),
                           has_table_privilege(
                               current_user, %s, 'DELETE'
                           )
                """, (table, table, table, table))
                result = cur.fetchone()
                if result != (True, False, False, False):
                    raise OwnerBindingError("RLS_OR_WRITE_LOCK_FAILED")
            cur.execute("""
                SELECT id::text, owner_uid
                FROM sbi.invoices
                ORDER BY id
                LIMIT %s
            """, (limit,))
            rows = cur.fetchall()
            if any(row[1] != uid for row in rows):
                raise OwnerBindingError("CROSS_OWNER_DATA_DENIED")
            return [row[0] for row in rows]
