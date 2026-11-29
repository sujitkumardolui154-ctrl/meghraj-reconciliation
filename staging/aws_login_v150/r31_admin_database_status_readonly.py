"""R31: permanent application Database Status, ADMIN ONLY, default disabled.

This feature only probes PostgreSQL's identity and pg_catalog metadata. It
must not be deployed or switched on until the operator independently approves
the PG socket/credential trust boundary and same-host rollback. It never
SELECTs invoice/payment rows and cannot apply reconciliation.
"""
from __future__ import annotations

import base64
import hashlib
import os
from pathlib import Path
import stat

from flask import Blueprint, Response, g, jsonify, request

FLAG="SBI_R31_DB_STATUS_ENABLED"
FLAG_VALUE="admin-readonly-metadata-v1"
SECRET_ENV="SBI_R31_DB_STATUS_DSN_FILE"
SCHEMA="sbi"
DATABASE="sbi_reconciliation_main"
READER="sbi_r31_dbstatus_login"
SOCKET="/var/run/postgresql"

STATUS_ROUTE="/control-tower/api/database-status"
PAGE_ROUTE="/control-tower/database-status"
db_status_readonly=Blueprint("r31_admin_database_status_readonly",__name__)

# Query only pg_catalog. No SELECT from finance summary views themselves.
CATALOG_SQL="""WITH business_relations AS (
   SELECT c.oid
   FROM pg_catalog.pg_class c
   JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
   WHERE c.relkind IN ('r','p','v','m','f')
     AND n.nspname NOT IN ('pg_catalog','information_schema')
     AND n.nspname NOT LIKE 'pg_toast%'
     AND n.nspname NOT LIKE 'pg_temp_%'
), summary_relations AS (
   SELECT c.oid
   FROM pg_catalog.pg_class c
   JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
   WHERE n.nspname=%s
     AND c.relname IN ('invoice_financial_summary','payment_financial_summary')
     AND c.relkind IN ('r','p','v','m')
), business_schemas AS (
   SELECT oid FROM pg_catalog.pg_namespace
   WHERE nspname NOT IN ('pg_catalog','information_schema')
     AND nspname NOT LIKE 'pg_toast%'
     AND nspname NOT LIKE 'pg_temp_%'
)
SELECT
   (current_database()=%s AND session_user=%s AND current_user=%s
     AND current_setting('transaction_read_only')='on') AS verified_identity,
   (SELECT count(*)::int FROM pg_catalog.pg_roles
    WHERE rolname=current_user AND rolcanlogin AND NOT rolsuper
      AND NOT rolbypassrls AND NOT rolcreatedb AND NOT rolcreaterole
      AND NOT rolreplication) AS restricted_status_role,
   (SELECT count(*)::int FROM summary_relations) AS summary_objects,
   (SELECT count(*)::int FROM business_relations r
    WHERE pg_catalog.has_any_column_privilege(current_user,r.oid,'SELECT')
   ) AS business_read_grants,
   (SELECT count(*)::int FROM business_relations r
    WHERE pg_catalog.has_table_privilege(current_user,r.oid,'INSERT')
       OR pg_catalog.has_any_column_privilege(current_user,r.oid,'UPDATE')
       OR pg_catalog.has_table_privilege(current_user,r.oid,'DELETE')
       OR pg_catalog.has_table_privilege(current_user,r.oid,'TRUNCATE')
   ) AS business_write_grants,
   (SELECT count(*)::int FROM business_schemas s
    WHERE pg_catalog.has_schema_privilege(current_user,s.oid,'CREATE')
   ) AS schema_create_grants,
   pg_catalog.has_database_privilege(current_user,current_database(),'CREATE')
   AS database_create_grant,
   (SELECT count(*)::int FROM pg_catalog.pg_auth_members m
    JOIN pg_catalog.pg_roles r ON r.oid=m.member
    WHERE r.rolname=current_user) AS role_memberships,
   (SELECT count(*)::int FROM pg_catalog.pg_class c
    JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
    WHERE c.relkind='S'
      AND n.nspname NOT IN ('pg_catalog','information_schema')
      AND n.nspname NOT LIKE 'pg_temp_%'
      AND n.nspname NOT LIKE 'pg_toast%'
      AND (pg_catalog.has_sequence_privilege(current_user,c.oid,'USAGE')
        OR pg_catalog.has_sequence_privilege(current_user,c.oid,'SELECT'))
   ) AS business_sequence_access,
   (SELECT count(*)::int FROM pg_catalog.pg_proc p
    JOIN pg_catalog.pg_namespace n ON n.oid=p.pronamespace
    WHERE n.nspname NOT IN ('pg_catalog','information_schema')
      AND n.nspname NOT LIKE 'pg_temp_%'
      AND n.nspname NOT LIKE 'pg_toast%'
      AND p.prosecdef
      AND pg_catalog.has_function_privilege(current_user,p.oid,'EXECUTE')
      AND pg_catalog.has_schema_privilege(current_user,n.oid,'USAGE')
   ) AS executable_security_definer_functions
"""

def _enabled():
    return os.environ.get(FLAG)==FLAG_VALUE

def _admin():
    user=getattr(g,"dil_user",None)
    claims=getattr(user,"custom_claims",None)
    return (
        user is not None
        and type(getattr(user,"uid",None)) is str
        and bool(getattr(user,"uid",None))
        and getattr(user,"disabled",True) is False
        and type(claims) is dict
        and claims.get("dil_dashboard") is True
        and claims.get("dil_admin") is True
    )

def _secret_conninfo():
    """Read only an operator-mounted non-root private secret, never echo it."""
    name=os.environ.get(SECRET_ENV,"")
    file=Path(name)
    if file != Path("/run/secrets/r31-dbstatus.conninfo"):
        raise ValueError("DB_STATUS_SECRET_UNAPPROVED")
    if file.is_symlink() or not file.is_file() or file.parent.is_symlink():
        raise ValueError("DB_STATUS_SECRET_UNSAFE")
    metadata=file.stat()
    if (not stat.S_ISREG(metadata.st_mode)
        or metadata.st_uid!=os.geteuid()
        or stat.S_IMODE(metadata.st_mode)&0o077
        or metadata.st_nlink!=1
        or not 8<=metadata.st_size<=2048):
        raise ValueError("DB_STATUS_SECRET_UNSAFE")
    raw=file.read_bytes()
    try:
        conninfo=raw.decode("utf-8").strip()
    except UnicodeDecodeError:
        raise ValueError("DB_STATUS_SECRET_INVALID") from None
    if "\n" in conninfo or "\x00" in conninfo:
        raise ValueError("DB_STATUS_SECRET_INVALID")
    return conninfo

def _validate_catalog_row(row):
    """Validate the *dedicated* metadata-only role: no finance DB privileges."""
    if row is None or len(row)!=10:
        raise ValueError("DB_STATUS_CATALOG_SHAPE_CHANGED")
    (identity,restricted,objects,readable,writable,
        schema_create,database_create,memberships,
        sequence_privileges,definer_access)=row
    if (identity is not True or type(restricted) is not int
        or restricted!=1 or type(objects) is not int
        or objects!=2 or type(readable) is not int
        or readable!=0 or type(writable) is not int
        or writable!=0 or type(schema_create) is not int
        or schema_create!=0 or database_create is not False
        or type(memberships) is not int or memberships!=0
        or type(sequence_privileges) is not int or sequence_privileges!=0
        or type(definer_access) is not int or definer_access!=0):
        raise ValueError("DB_STATUS_ROLE_NOT_METADATA_ONLY")
    return objects

def _probe_pg_catalog():
    """Only live DB proof allowed for an administrator status response.

    Backend must have an *approved* private Unix socket attachment and a
    restricted login. The existing AWS public login does NOT have these.
    """
    import psycopg
    from psycopg.conninfo import conninfo_to_dict
    # No libpq environment fallback or overridable service files.
    # Only the exact operator-mounted conninfo file supplies credentials.
    if any(key.startswith("PG") for key in os.environ):
        raise ValueError("DB_STATUS_UNAPPROVED_LIBPQ_ENV")
    conninfo=_secret_conninfo()
    config=conninfo_to_dict(conninfo)
    # Do not allow libpq service files, TCP fallback targets or
    # client-defined options through an otherwise approved secret.
    if set(config)-{"dbname","user","host","port","password"}:
        raise ValueError("DB_STATUS_EXTRA_CONNECTION_OPTIONS_REFUSED")
    if (config.get("dbname")!=DATABASE
        or config.get("user")!=READER
        or config.get("host")!=SOCKET
        or config.get("port","5432")!="5432"
        or "service" in config
        or "servicefile" in config
        or "passfile" in config):
        raise ValueError("DB_STATUS_CONNECTION_TARGET_NOT_APPROVED")
    with psycopg.connect(conninfo,connect_timeout=3,autocommit=True) as conn:
        with conn.cursor() as cur:
            cur.execute("BEGIN TRANSACTION READ ONLY")
            try:
                cur.execute("SET LOCAL statement_timeout = '3000ms'")
                cur.execute("SET LOCAL lock_timeout = '1000ms'")
                cur.execute(CATALOG_SQL,(SCHEMA,DATABASE,READER,READER))
                row=cur.fetchone()
                objects=_validate_catalog_row(row)
            finally:
                cur.execute("ROLLBACK")
    return {
        "database": DATABASE,
        "source":"LIVE_POSTGRESQL_PG_CATALOG",
        "connected":True,
        "summary_objects_found":objects,
        "business_data_read_grants":0,
        "business_data_write_grants":0,
        "metadata_only_role_verified":True,
        "financial_rows_accessed":False,
        "employee_record_isolation_verified":False,
        "employee_financial_reports_enabled":False,
        "central_financial_calculations_enabled":False,
        "financial_apply_locked":True,
        "production_release_blocked":True,
    }

def _reject_unapproved_request():
    if request.method!="GET":
        return jsonify(error="Method not allowed",financial_writes=False),405
    if not _enabled():
        return jsonify(error="Database status feature unavailable",
                       financial_writes=False),503
    if (request.args or request.content_length not in (None,0)
        or any(key in request.headers for key in (
            "X-Owner-Uid","X-Pg-Role","X-Tenant-Uid","X-DIL-Owner"
        ))):
        return jsonify(error="Unsupported request parameters",
                       financial_writes=False),400
    if not _admin():
        return jsonify(error="Administrator access required",
                       financial_writes=False),403
    return None

@db_status_readonly.route(
    STATUS_ROUTE,methods=["GET","HEAD","OPTIONS","POST","PUT","PATCH","DELETE"],
    provide_automatic_options=False,
)
def status_json():
    refused=_reject_unapproved_request()
    if refused is not None:
        return refused
    try:
        metadata=_probe_pg_catalog()
    except Exception:
        # No DB errors, conninfo, role secrets or host paths returned.
        return jsonify(
            connected=False,
            source="LIVE_POSTGRESQL_PG_CATALOG",
            error="Database connection or verified catalog unavailable",
            financial_rows_accessed=False,
            employee_record_isolation_verified=False,
            financial_apply_locked=True,
            production_release_blocked=True,
        ),503
    return jsonify(metadata)

PAGE="""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Database Status | SBI Workspace</title>
<style>
body{font:16px/1.5 system-ui,sans-serif;margin:0;background:#f6f8fb;color:#1d2634}
main{max-width:850px;margin:28px auto;padding:24px}
.panel{background:white;padding:26px;border:1px solid #dfe5ed;border-radius:14px}
h1{margin-top:0}h2{font-size:1.15rem;margin-bottom:10px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px}
.tile{border:1px solid #dfe5ed;border-radius:10px;padding:12px}
small,.sub{color:#526071}.value{display:block;font-size:1.08rem;font-weight:650;margin-top:5px}
button{margin-top:18px;background:#122b52;color:white;border:0;border-radius:8px;padding:10px 16px;cursor:pointer}
a{color:#143b78}pre{white-space:pre-wrap}
</style></head><body><main><div class="panel">
<a href="/dashboard">Back to Dashboard</a>
<h1>Database Status</h1>
<p class="sub">Administrator-only, live read-only PostgreSQL metadata. No financial rows.</p>
<div class="grid">
<div class="tile"><small>Application → Database</small><span class="value" id="conn">Checking…</span></div>
<div class="tile"><small>Summary objects found</small><span class="value" id="found">—</span></div>
<div class="tile"><small>Read-only reporting</small><span class="value" id="report">Checking…</span></div>
<div class="tile"><small>Employee record isolation</small><span class="value">NOT VERIFIED</span></div>
</div>
<h2>Financial Apply: LOCKED</h2>
<p class="sub">Production release remains BLOCKED. A connected database does not mean financial reports are authorized.</p>
<button type="button" id="refresh">Check connection again</button>
<p id="detail" role="status" aria-live="polite"></p>
</div></main>
<script>
async function refresh(){
 const conn=document.getElementById('conn'),report=document.getElementById('report');
 conn.textContent='Checking…'; report.textContent='Checking…';
 try {
   const response=await fetch('/control-tower/api/database-status',{credentials:'same-origin',cache:'no-store'});
   const data=await response.json();
   if(!response.ok||data.connected!==true)throw Error('Connection not verified');
   conn.textContent='CONNECTED';
   document.getElementById('found').textContent=String(data.summary_objects_found);
   report.textContent=data.metadata_only_role_verified===true&&data.business_data_read_grants===0&&data.business_data_write_grants===0?'METADATA ONLY':'REVIEW REQUIRED';
   document.getElementById('detail').textContent='Live PostgreSQL metadata confirmed; employee financial access remains disabled.';
 } catch(err) {
   conn.textContent='NOT VERIFIED';report.textContent='NOT VERIFIED';
   document.getElementById('found').textContent='—';
   document.getElementById('detail').textContent='Live database check failed or is unavailable. No success is assumed.';
 }
}
document.getElementById('refresh').addEventListener('click',refresh);
refresh();
</script></body></html>"""

@db_status_readonly.route(
    PAGE_ROUTE,methods=["GET","HEAD","OPTIONS","POST","PUT","PATCH","DELETE"],
    provide_automatic_options=False,
)
def status_page():
    refused=_reject_unapproved_request()
    if refused is not None:
        return refused
    response=Response(PAGE,mimetype="text/html; charset=utf-8")
    # Hash-pin the two immutable inline blocks; never allow arbitrary inline
    # scripts on an administrator page. No dynamic data is embedded in HTML.
    script=PAGE.split("<script>",1)[1].split("</script>",1)[0]
    style=PAGE.split("<style>",1)[1].split("</style>",1)[0]
    def csp_sha(value):
        digest=hashlib.sha256(value.encode("utf-8")).digest()
        return "'sha256-"+base64.b64encode(digest).decode("ascii")+"'"
    response.headers["Content-Security-Policy"]=(
        "default-src 'none'; script-src "+csp_sha(script)+"; "
        "style-src "+csp_sha(style)+"; connect-src 'self'; "
        "frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
    )
    return response
