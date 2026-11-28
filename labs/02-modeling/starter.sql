-- Lab 02: Schema A/B Benchmark (Starter)
CREATE DATABASE IF NOT EXISTS lab02;

-- Table A (Naive): ORDER BY (event_time), String instead of LowCardinality
-- TODO: Create lab02.events_naive

-- Table B (Tuned): ORDER BY (event_type, user_id, event_time), LowCardinality, ZSTD(3)
-- TODO: Create lab02.events_tuned

-- TODO: Load 2M rows into both tables and compare:
-- SELECT count(), uniq(user_id) FROM lab02.events_... WHERE event_type = 'purchase' AND event_time >= now() - INTERVAL 6 HOUR;
-- Check system.query_log (read_rows, query_duration_ms, memory_usage)
