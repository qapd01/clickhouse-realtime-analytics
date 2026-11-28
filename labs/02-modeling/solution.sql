-- Lab 02: Schema A/B Benchmark (Solution)
CREATE DATABASE IF NOT EXISTS lab02;

DROP TABLE IF EXISTS lab02.events_naive;
DROP TABLE IF EXISTS lab02.events_tuned;

CREATE TABLE lab02.events_naive
(
    event_time DateTime,
    user_id    UInt64,
    event_type String,
    payload    String
)
ENGINE = MergeTree
ORDER BY (event_time);

CREATE TABLE lab02.events_tuned
(
    event_time DateTime CODEC(DoubleDelta, ZSTD(3)),
    user_id    UInt64,
    event_type LowCardinality(String),
    payload    String CODEC(ZSTD(3))
)
ENGINE = MergeTree
ORDER BY (event_type, user_id, event_time);

INSERT INTO lab02.events_naive
SELECT
    now() - (number % 86400),
    number % 100000,
    arrayElement(['click', 'view', 'purchase', 'signup'], (number % 4) + 1),
    concat('payload_', toString(number))
FROM numbers(2000000);

INSERT INTO lab02.events_tuned
SELECT * FROM lab02.events_naive;

-- Disable Query Condition Cache (default=1 in 26.8) for fair A/B benchmarking
-- Query 1: Filter by event_type + time range
EXPLAIN indexes = 1
SELECT count(), uniq(user_id)
FROM lab02.events_naive
WHERE event_type = 'purchase' AND event_time >= now() - INTERVAL 6 HOUR
SETTINGS use_query_condition_cache = 0;

EXPLAIN indexes = 1
SELECT count(), uniq(user_id)
FROM lab02.events_tuned
WHERE event_type = 'purchase' AND event_time >= now() - INTERVAL 6 HOUR
SETTINGS use_query_condition_cache = 0;

SELECT count(), uniq(user_id)
FROM lab02.events_naive
WHERE event_type = 'purchase' AND event_time >= now() - INTERVAL 6 HOUR
SETTINGS use_query_condition_cache = 0;

SELECT count(), uniq(user_id)
FROM lab02.events_tuned
WHERE event_type = 'purchase' AND event_time >= now() - INTERVAL 6 HOUR
SETTINGS use_query_condition_cache = 0;

-- Query 2: Filter by specific user_id + event_type
SELECT count()
FROM lab02.events_tuned
WHERE event_type = 'purchase' AND user_id = 42
SETTINGS use_query_condition_cache = 0;

-- Query 3: Disk footprint comparison
SELECT
    table,
    formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed,
    formatReadableSize(sum(data_compressed_bytes)) AS compressed,
    round(sum(data_uncompressed_bytes) / sum(data_compressed_bytes), 2) AS ratio
FROM system.columns
WHERE database = 'lab02'
GROUP BY table
ORDER BY table;
