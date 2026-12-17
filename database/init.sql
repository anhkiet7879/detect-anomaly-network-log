
CREATE TABLE IF NOT EXISTS log_windows (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    source VARCHAR(32) NOT NULL DEFAULT 'bgl',
    window_start_utc TIMESTAMP NOT NULL,
    epoch BIGINT NOT NULL,

    n_logs INTEGER NOT NULL DEFAULT 0,
    n_info INTEGER NOT NULL DEFAULT 0,
    n_warning INTEGER NOT NULL DEFAULT 0,
    n_severe INTEGER NOT NULL DEFAULT 0,
    n_error INTEGER NOT NULL DEFAULT 0,
    n_fatal INTEGER NOT NULL DEFAULT 0,
    n_failure INTEGER NOT NULL DEFAULT 0,
    n_other_level INTEGER NOT NULL DEFAULT 0,

    n_nodes INTEGER NOT NULL DEFAULT 0,
    n_components INTEGER NOT NULL DEFAULT 0,
    n_alert_lines INTEGER NOT NULL DEFAULT 0,

    is_alert_window BOOLEAN NOT NULL DEFAULT FALSE,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    UNIQUE (source, window_start_utc)
);

CREATE INDEX IF NOT EXISTS idx_log_windows_time
ON log_windows (window_start_utc);

CREATE INDEX IF NOT EXISTS idx_log_windows_alert
ON log_windows (is_alert_window);

CREATE TABLE IF NOT EXISTS alerts (
    alert_id VARCHAR(64) PRIMARY KEY,
    ts_epoch BIGINT NOT NULL,
    ts_utc VARCHAR(30) NOT NULL,
    source VARCHAR(20) NOT NULL,
    detector VARCHAR(50) NOT NULL,
    alert_type VARCHAR(50) NOT NULL,
    severity VARCHAR(20) NOT NULL CHECK (severity IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
    severity_score SMALLINT NOT NULL CHECK (severity_score BETWEEN 1 AND 4),
    score DOUBLE PRECISION NOT NULL,
    threshold DOUBLE PRECISION NOT NULL,
    title VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    evidence JSONB NOT NULL CHECK (jsonb_typeof(evidence) = 'object'),
    playbook_id VARCHAR(20),
    dedup_key VARCHAR(150) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(20) NOT NULL DEFAULT 'OPEN' CHECK (status IN ('OPEN', 'ACK', 'RESOLVED')),
    operator_label VARCHAR(30) CHECK (operator_label IN ('TRUE_POSITIVE', 'FALSE_POSITIVE', 'BENIGN')),
    operator_note TEXT,
    reviewed_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_alerts_epoch ON alerts (ts_epoch);
CREATE INDEX IF NOT EXISTS idx_alerts_dedup ON alerts (dedup_key);
CREATE INDEX IF NOT EXISTS idx_alerts_severity ON alerts (severity_score DESC);

-- Absolute bounds in Unix seconds for P6 drilldown and P7 log queries.
CREATE OR REPLACE FUNCTION public.alert_loki_bounds(alert_epoch BIGINT, evidence JSONB)
RETURNS TABLE (start_epoch BIGINT, end_epoch BIGINT)
LANGUAGE SQL IMMUTABLE PARALLEL SAFE
AS $$
    WITH parsed AS (
        SELECT CASE WHEN jsonb_typeof(evidence #> '{window,ts_epoch}') = 'number'
                    THEN (evidence #> '{window,ts_epoch}')::numeric END AS window_epoch,
               CASE WHEN jsonb_typeof(evidence #> '{window,duration_sec}') = 'number'
                    THEN (evidence #> '{window,duration_sec}')::numeric END AS window_seconds,
               CASE WHEN jsonb_typeof(evidence #> '{deduplication,first_ts_epoch}') = 'number'
                    THEN (evidence #> '{deduplication,first_ts_epoch}')::numeric END AS first_epoch,
               CASE WHEN jsonb_typeof(evidence #> '{deduplication,last_ts_epoch}') = 'number'
                    THEN (evidence #> '{deduplication,last_ts_epoch}')::numeric END AS last_epoch
    ), window_bounds AS (
        SELECT CASE WHEN window_epoch = trunc(window_epoch) AND window_epoch BETWEEN min_epoch AND max_epoch
                    THEN window_epoch
                    WHEN alert_epoch BETWEEN min_epoch AND max_epoch THEN alert_epoch END AS window_start,
               CASE WHEN window_seconds = trunc(window_seconds) AND window_seconds BETWEEN 1 AND max_epoch - min_epoch
                    THEN window_seconds ELSE 300 END AS duration_sec,
               first_epoch, last_epoch,
               first_epoch >= min_epoch AND first_epoch = trunc(first_epoch)
                   AND last_epoch BETWEEN first_epoch AND max_epoch
                   AND last_epoch = trunc(last_epoch) AS valid_dedup
        FROM parsed
        CROSS JOIN (VALUES (-62135596800::bigint, 253402300799::bigint)) AS utc(min_epoch, max_epoch)
    ), bounds AS (
        -- Include the representative window and the full incident before checking Loki's range.
        SELECT CASE WHEN valid_dedup THEN least(window_start, first_epoch)
                    ELSE window_start END AS range_start,
               (CASE WHEN valid_dedup THEN greatest(window_start, last_epoch)
                     ELSE window_start END) + duration_sec AS range_end
        FROM window_bounds
    ), checked AS (
        -- These are the whole seconds that fit in signed int64 nanoseconds.
        SELECT range_start, range_end,
               range_start BETWEEN min_loki_epoch AND max_loki_epoch
                   AND range_end BETWEEN min_loki_epoch AND max_loki_epoch
                   AND range_start < range_end AS supported
        FROM bounds
        CROSS JOIN (VALUES (-9223372036::bigint, 9223372036::bigint)) AS loki(min_loki_epoch, max_loki_epoch)
    )
    SELECT CASE WHEN supported THEN range_start::bigint END,
           CASE WHEN supported THEN range_end::bigint END
    FROM checked;
$$;
