#!/bin/sh
# PostgreSQL entrypoint hook after 01-init.sql. Also safe to rerun for credential rotation.
if [ -z "${P7_GRAFANA_DB_PASSWORD:-}" ] || [ "$P7_GRAFANA_DB_PASSWORD" = "$POSTGRES_PASSWORD" ]; then
    echo "Set a distinct P7_GRAFANA_DB_PASSWORD." >&2
    exit 1
fi

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<'SQL'
\getenv grafana_password P7_GRAFANA_DB_PASSWORD
BEGIN;
SELECT 'CREATE ROLE p7_grafana'
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'p7_grafana')
\gexec
ALTER ROLE p7_grafana WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE
    NOREPLICATION NOBYPASSRLS PASSWORD :'grafana_password';
GRANT USAGE ON SCHEMA public TO p7_grafana;
GRANT SELECT ON public.alerts TO p7_grafana;
COMMIT;
SQL
