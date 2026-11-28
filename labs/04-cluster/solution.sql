-- Lab 04: Cluster 2x2 + Keeper (Solution)
CREATE DATABASE IF NOT EXISTS lab04 ON CLUSTER cluster_2x2;

CREATE TABLE IF NOT EXISTS lab04.events_local ON CLUSTER cluster_2x2
(
    event_time DateTime,
    user_id    UInt64,
    event_type LowCardinality(String)
)
ENGINE = ReplicatedMergeTree('/clickhouse/tables/{shard}/lab04/events_local', '{replica}')
ORDER BY (event_type, user_id, event_time);

CREATE TABLE IF NOT EXISTS lab04.events_dist ON CLUSTER cluster_2x2
AS lab04.events_local
ENGINE = Distributed('cluster_2x2', 'lab04', 'events_local', rand());

INSERT INTO lab04.events_dist
SELECT
    now() - (number % 3600),
    number % 50000,
    arrayElement(['click', 'view', 'purchase'], (number % 3) + 1)
FROM numbers(100000);
