-- Lab 05: Materialized View Real-time Pipeline (Solution)
CREATE DATABASE IF NOT EXISTS lab05;

DROP VIEW IF EXISTS lab05.mv_hourly_stats;
DROP TABLE IF EXISTS lab05.hourly_stats;
DROP TABLE IF EXISTS lab05.raw_events;

CREATE TABLE lab05.raw_events
(
    event_time DateTime,
    user_id    UInt64,
    event_type LowCardinality(String),
    amount     Float64
)
ENGINE = MergeTree
PARTITION BY toYYYYMM(event_time)
ORDER BY (event_type, event_time)
TTL event_time + INTERVAL 30 DAY DELETE
SETTINGS ttl_only_drop_parts = 1;

CREATE TABLE lab05.hourly_stats
(
    hour_bucket  DateTime,
    event_type   LowCardinality(String),
    event_count  SimpleAggregateFunction(sum, UInt64),
    unique_users AggregateFunction(uniq, UInt64),
    total_amount SimpleAggregateFunction(sum, Float64)
)
ENGINE = AggregatingMergeTree
ORDER BY (event_type, hour_bucket);

-- 1) Seed historical data BEFORE creating MV (to demonstrate manual backfill)
INSERT INTO lab05.raw_events
SELECT
    now() - INTERVAL 2 DAY - (number % 7200),
    number % 5000,
    arrayElement(['click', 'view', 'purchase'], (number % 3) + 1),
    (number % 100) * 1.5
FROM numbers(100000);

-- 2) Create Incremental MV (no POPULATE to avoid race condition)
CREATE MATERIALIZED VIEW lab05.mv_hourly_stats
TO lab05.hourly_stats
AS SELECT
    toStartOfHour(event_time) AS hour_bucket,
    event_type,
    count() AS event_count,
    uniqState(user_id) AS unique_users,
    sum(amount) AS total_amount
FROM lab05.raw_events
GROUP BY hour_bucket, event_type;

-- 3) Live insert via source table -> MV triggers automatically
INSERT INTO lab05.raw_events
SELECT
    now() - (number % 14400),
    number % 20000,
    arrayElement(['click', 'view', 'purchase'], (number % 3) + 1),
    (number % 100) * 1.5
FROM numbers(500000);

-- 4) Manual backfill of historical rows inserted before MV existed
INSERT INTO lab05.hourly_stats
SELECT
    toStartOfHour(event_time) AS hour_bucket,
    event_type,
    count() AS event_count,
    uniqState(user_id) AS unique_users,
    sum(amount) AS total_amount
FROM lab05.raw_events
WHERE event_time < now() - INTERVAL 1 DAY
GROUP BY hour_bucket, event_type;

-- 5) Query aggregated table using -Merge
SELECT
    hour_bucket,
    event_type,
    sum(event_count) AS events,
    uniqMerge(unique_users) AS users,
    round(sum(total_amount), 2) AS revenue
FROM lab05.hourly_stats
GROUP BY hour_bucket, event_type
ORDER BY hour_bucket DESC, event_type
LIMIT 15;
