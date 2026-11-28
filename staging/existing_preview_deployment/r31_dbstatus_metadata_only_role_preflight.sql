\set ON_ERROR_STOP on
-- R31 database-status role approval: existing host PostgreSQL only.
-- READ-ONLY metadata. No database creation, credential change, or data rows.
BEGIN TRANSACTION READ ONLY;
SET LOCAL statement_timeout='5s';
SET LOCAL lock_timeout='1s';
DO $gate$
BEGIN
 IF current_database()<>'sbi_reconciliation_main'
    OR session_user<>'postgres'
    OR current_user<>'postgres'
    OR current_setting('transaction_read_only')<>'on'
    OR current_setting('server_version_num')::int NOT BETWEEN 160000 AND 169999
 THEN
   RAISE EXCEPTION 'STOP_R31_DBSTATUS_WRONG_POSTGRESQL_IDENTITY';
 END IF;
END $gate$;
WITH role AS (
  SELECT oid,rolcanlogin,rolsuper,rolbypassrls,rolcreatedb,
         rolcreaterole,rolreplication
  FROM pg_catalog.pg_roles
  WHERE rolname='sbi_r31_dbstatus_login'
), data_relations AS (
 SELECT c.oid FROM pg_catalog.pg_class c
 JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
 WHERE c.relkind IN ('r','p','v','m','f')
   AND n.nspname NOT IN ('pg_catalog','information_schema')
   AND n.nspname NOT LIKE 'pg_toast%'
   AND n.nspname NOT LIKE 'pg_temp_%'
), non_system_schemas AS (
 SELECT n.oid FROM pg_catalog.pg_namespace n
 WHERE n.nspname NOT IN ('pg_catalog','information_schema')
   AND n.nspname NOT LIKE 'pg_toast%'
   AND n.nspname NOT LIKE 'pg_temp_%'
)
SELECT pg_catalog.json_build_object(
 'scope','DBSTATUS_ROLE_METADATA_ONLY',
 'role_exists',(SELECT count(*)=1 FROM role),
 'restricted_login',(SELECT count(*)=1 FROM role
   WHERE rolcanlogin AND NOT rolsuper AND NOT rolbypassrls
     AND NOT rolcreatedb AND NOT rolcreaterole AND NOT rolreplication),
 'member_of_other_roles',(SELECT count(*) FROM pg_catalog.pg_auth_members m
   JOIN role r ON r.oid=m.member),
 'business_readable_relations',(SELECT count(*) FROM data_relations d,role r
   WHERE pg_catalog.has_any_column_privilege(r.oid,d.oid,'SELECT')),
 'business_writable_relations',(SELECT count(*) FROM data_relations d,role r
   WHERE pg_catalog.has_table_privilege(r.oid,d.oid,'INSERT')
      OR pg_catalog.has_any_column_privilege(r.oid,d.oid,'UPDATE')
      OR pg_catalog.has_table_privilege(r.oid,d.oid,'DELETE')
      OR pg_catalog.has_table_privilege(r.oid,d.oid,'TRUNCATE')),
 'schema_create_privileges',(SELECT count(*) FROM non_system_schemas n,role r
   WHERE pg_catalog.has_schema_privilege(r.oid,n.oid,'CREATE')),
 'database_create_privilege',COALESCE((
   SELECT pg_catalog.has_database_privilege(r.oid,current_database(),'CREATE')
   FROM role r),false),
 'business_sequence_access',(SELECT count(*) FROM pg_catalog.pg_class c
   JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
   CROSS JOIN role r
   WHERE c.relkind='S'
     AND n.nspname NOT IN ('pg_catalog','information_schema')
     AND n.nspname NOT LIKE 'pg_temp_%'
     AND n.nspname NOT LIKE 'pg_toast%'
     AND (pg_catalog.has_sequence_privilege(r.oid,c.oid,'USAGE')
      OR pg_catalog.has_sequence_privilege(r.oid,c.oid,'SELECT'))),
 'executable_security_definer_functions',(SELECT count(*)
   FROM pg_catalog.pg_proc p
   JOIN pg_catalog.pg_namespace n ON n.oid=p.pronamespace
   CROSS JOIN role r
   WHERE p.prosecdef
     AND n.nspname NOT IN ('pg_catalog','information_schema')
     AND n.nspname NOT LIKE 'pg_temp_%'
     AND n.nspname NOT LIKE 'pg_toast%'
     AND pg_catalog.has_function_privilege(r.oid,p.oid,'EXECUTE')
     AND pg_catalog.has_schema_privilege(r.oid,n.oid,'USAGE')),
 'application_socket_or_secret_configured',false,
 'deployment_authorized',false,
 'financial_apply_locked',true,
 'production_release_blocked',true
)::text;
ROLLBACK;
