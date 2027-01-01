-- P11: fresh Compose init (after 02 role hook) or explicit existing-volume migration.
-- Run as database owner. Does not modify existing alerts/log_windows rows or roles.
BEGIN;
CREATE TABLE IF NOT EXISTS public.metric_windows (
    source VARCHAR(20) NOT NULL CHECK (length(btrim(source)) > 0),
    series_key VARCHAR(512) NOT NULL CHECK (length(btrim(series_key)) > 0),
    window_start_epoch BIGINT NOT NULL CHECK (
        window_start_epoch BETWEEN -62135596800 AND 253402300500
        AND window_start_epoch % 300 = 0
    ),
    metric_name VARCHAR(128) NOT NULL CHECK (length(btrim(metric_name)) > 0),
    unit VARCHAR(64) NOT NULL,
    sample_count BIGINT NOT NULL CHECK (sample_count > 0),
    valid_count BIGINT NOT NULL CHECK (valid_count BETWEEN 0 AND sample_count),
    min_value DOUBLE PRECISION,
    max_value DOUBLE PRECISION,
    sum_value DOUBLE PRECISION,
    first_sample_epoch_ms BIGINT NOT NULL,
    last_sample_epoch_ms BIGINT NOT NULL,
    sample_sha256 VARCHAR(64) NOT NULL CHECK (sample_sha256 ~ '^[0-9a-f]{64}$'),
    PRIMARY KEY (source, series_key, window_start_epoch, metric_name),
    CHECK (first_sample_epoch_ms >= window_start_epoch * 1000
        AND last_sample_epoch_ms < (window_start_epoch + 300) * 1000
        AND first_sample_epoch_ms <= last_sample_epoch_ms),
    CHECK (
        (valid_count = 0 AND min_value IS NULL AND max_value IS NULL AND sum_value IS NULL)
        OR (valid_count > 0 AND min_value IS NOT NULL AND max_value IS NOT NULL AND sum_value IS NOT NULL
            AND min_value > '-Infinity'::double precision AND min_value < 'Infinity'::double precision
            AND max_value > '-Infinity'::double precision AND max_value < 'Infinity'::double precision
            AND sum_value > '-Infinity'::double precision AND sum_value < 'Infinity'::double precision
            AND min_value <= max_value)
    )
);

-- Compare the PostgreSQL 16 catalog definitions, independently of constraint names.
-- CREATE TABLE IF NOT EXISTS alone also succeeds for an incompatible existing table.
CREATE OR REPLACE FUNCTION public.p11_assert_metric_windows_schema()
RETURNS void
LANGUAGE plpgsql STABLE
SET search_path = pg_catalog
AS $p11$
DECLARE
    target oid := to_regclass('public.metric_windows');
    columns text[];
    constraints text[];
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_class WHERE oid = target AND relkind = 'r' AND relpersistence = 'p') THEN
        RAISE EXCEPTION 'P11 schema drift: public.metric_windows must be a persistent table';
    END IF;

    SELECT array_agg(attname::text || ' ' || format_type(atttypid, atttypmod)
                     || CASE WHEN attnotnull THEN ' NOT NULL' ELSE '' END
                     || CASE WHEN attgenerated <> '' THEN ' GENERATED' ELSE '' END
                     ORDER BY attname::text COLLATE "C")
    INTO columns
    FROM pg_attribute
    WHERE attrelid = target AND attnum > 0 AND NOT attisdropped;

    IF columns IS DISTINCT FROM ARRAY[
        'first_sample_epoch_ms bigint NOT NULL', 'last_sample_epoch_ms bigint NOT NULL',
        'max_value double precision', 'metric_name character varying(128) NOT NULL',
        'min_value double precision', 'sample_count bigint NOT NULL',
        'sample_sha256 character varying(64) NOT NULL', 'series_key character varying(512) NOT NULL',
        'source character varying(20) NOT NULL', 'sum_value double precision',
        'unit character varying(64) NOT NULL', 'valid_count bigint NOT NULL', 'window_start_epoch bigint NOT NULL'
    ] THEN
        RAISE EXCEPTION 'P11 schema drift: public.metric_windows columns, types, nullability or generated attributes differ';
    END IF;

    SELECT array_agg(pg_get_constraintdef(oid, true) ORDER BY pg_get_constraintdef(oid, true) COLLATE "C")
    INTO constraints
    FROM pg_constraint
    WHERE conrelid = target AND contype IN ('p', 'c') AND convalidated;

    IF constraints IS DISTINCT FROM ARRAY[
        'CHECK (first_sample_epoch_ms >= (window_start_epoch * 1000) AND last_sample_epoch_ms < ((window_start_epoch + 300) * 1000) AND first_sample_epoch_ms <= last_sample_epoch_ms)',
        'CHECK (length(btrim(metric_name::text)) > 0)',
        'CHECK (length(btrim(series_key::text)) > 0)',
        'CHECK (length(btrim(source::text)) > 0)',
        'CHECK (sample_count > 0)',
        $check$CHECK (sample_sha256::text ~ '^[0-9a-f]{64}$'::text)$check$,
        'CHECK (valid_count = 0 AND min_value IS NULL AND max_value IS NULL AND sum_value IS NULL OR '
            'valid_count > 0 AND min_value IS NOT NULL AND max_value IS NOT NULL AND sum_value IS NOT NULL AND '
            'min_value > ''-Infinity''::double precision AND min_value < ''Infinity''::double precision AND '
            'max_value > ''-Infinity''::double precision AND max_value < ''Infinity''::double precision AND '
            'sum_value > ''-Infinity''::double precision AND sum_value < ''Infinity''::double precision AND min_value <= max_value)',
        'CHECK (valid_count >= 0 AND valid_count <= sample_count)',
        $check$CHECK (window_start_epoch >= '-62135596800'::bigint AND window_start_epoch <= '253402300500'::bigint AND (window_start_epoch % 300::bigint) = 0)$check$,
        'PRIMARY KEY (source, series_key, window_start_epoch, metric_name)'
    ] OR EXISTS (
        SELECT 1 FROM pg_constraint WHERE conrelid = target AND contype IN ('p', 'c') AND NOT convalidated
    ) THEN
        RAISE EXCEPTION 'P11 schema drift: public.metric_windows primary key or check constraints differ';
    END IF;

    -- A NOT VALID foreign key still constrains new writes.
    IF EXISTS (
        SELECT 1 FROM pg_constraint WHERE conrelid = target AND contype = 'f'
    ) THEN
        RAISE EXCEPTION 'P11 schema drift: unexpected foreign key on public.metric_windows';
    END IF;

    -- Unique constraints and standalone unique indexes can impose a second key
    -- on the writer. Ordinary lookup indexes do not constrain inserts.
    IF EXISTS (
        SELECT 1 FROM pg_index WHERE indrelid = target AND indisunique AND NOT indisprimary
    ) THEN
        RAISE EXCEPTION 'P11 schema drift: unexpected unique index on public.metric_windows';
    END IF;
END;
$p11$;

SELECT public.p11_assert_metric_windows_schema();

CREATE INDEX IF NOT EXISTS idx_metric_windows_epoch
    ON public.metric_windows (window_start_epoch DESC, source, series_key, metric_name);

-- The Grafana identity needs only metric aggregates and the source column of log_windows.
GRANT SELECT ON public.metric_windows TO p7_grafana;
GRANT SELECT (source) ON public.log_windows TO p7_grafana;
REVOKE EXECUTE ON FUNCTION public.p11_assert_metric_windows_schema() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.p11_assert_metric_windows_schema() TO p7_grafana;
COMMIT;
