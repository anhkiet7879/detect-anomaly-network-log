-- Run through psql as the same TCP login used by the Grafana datasource.
BEGIN READ ONLY;

DO $p11$
BEGIN
    IF current_user <> 'p7_grafana' THEN
        RAISE EXCEPTION 'P11 Grafana preflight must run as p7_grafana';
    END IF;
END;
$p11$;

SELECT public.p11_assert_metric_windows_schema();

DO $p11$
BEGIN
    IF EXISTS (
        SELECT 1 FROM (VALUES ('public.alerts'), ('public.log_windows'), ('public.metric_windows')) AS t(name)
        WHERE has_any_column_privilege(t.name, 'INSERT, UPDATE')
           OR has_table_privilege(t.name, 'DELETE, TRUNCATE')
    ) THEN
        RAISE EXCEPTION 'P11 Grafana preflight: p7_grafana has write privileges';
    END IF;
END;
$p11$;

SELECT (:'p6_dashboard'::jsonb ->> 'uid' = 'p6-sample-alerts'
    AND jsonb_path_exists(:'p6_dashboard'::jsonb, '$.templating.list[*] ? (@.name == "source").query')
    AND jsonb_path_exists(:'p6_dashboard'::jsonb, '$.panels[*] ? (@.id == 9).targets[*].rawSql')
) IS TRUE AS p6_sql_present
\gset
\if :p6_sql_present
\else
DO $$ BEGIN RAISE EXCEPTION 'P11 Grafana preflight: P6 source query or KPI panel is missing'; END; $$;
\endif

-- Prepare each authored P6 SQL query with the dashboard's All selection and an
-- empty UTC range. LIMIT 0 checks SQL and permissions without returning data.
WITH dashboard AS (
    SELECT :'p6_dashboard'::jsonb AS doc
), queries AS (
    SELECT variable->>'query' AS sql
    FROM dashboard, jsonb_array_elements(doc #> '{templating,list}') AS variable
    UNION ALL
    SELECT target->>'rawSql'
    FROM dashboard, jsonb_array_elements(doc->'panels') AS panel,
         jsonb_array_elements(panel->'targets') AS target
)
SELECT format('SELECT * FROM (%s) AS p6_query LIMIT 0;', rtrim(
    replace(replace(replace(replace(sql,
        '$__unixEpochFrom()', '0'), '$__unixEpochTo()', '0'),
        '${source:sqlstring}', 'NULL'), '${severity:sqlstring}', 'NULL'),
    E' ;\t\r\n'))
FROM queries
\gexec

COMMIT;
\echo P11 Grafana preflight PASS
