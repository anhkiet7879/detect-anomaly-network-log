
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
