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
CREATE INDEX IF NOT EXISTS idx_metric_windows_epoch
    ON public.metric_windows (window_start_epoch DESC, source, series_key, metric_name);

-- The Grafana identity needs only metric aggregates and the source column of log_windows.
GRANT SELECT ON public.metric_windows TO p7_grafana;
GRANT SELECT (source) ON public.log_windows TO p7_grafana;
COMMIT;
