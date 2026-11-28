-- Lab 01: Single-node anatomy & part explosion (Solution)
CREATE DATABASE IF NOT EXISTS lab01;

DROP TABLE IF EXISTS lab01.events_single_row;
DROP TABLE IF EXISTS lab01.events_batch;

CREATE TABLE lab01.events_single_row
(
    event_time DateTime,
    user_id    UInt64,
    event_type LowCardinality(String),
    payload    String
)
ENGINE = MergeTree
PARTITION BY toYYYYMM(event_time)
ORDER BY (event_type, user_id, event_time);

CREATE TABLE lab01.events_batch AS lab01.events_single_row;

-- 1) Simulate tiny inserts (stop merges temporarily to observe 1 INSERT = 1 Part)
SYSTEM STOP MERGES lab01.events_single_row;
INSERT INTO lab01.events_single_row VALUES (now(), 1, 'click', 'p1');
INSERT INTO lab01.events_single_row VALUES (now(), 2, 'view',  'p2');
INSERT INTO lab01.events_single_row VALUES (now(), 3, 'click', 'p3');
INSERT INTO lab01.events_single_row VALUES (now(), 4, 'purchase', 'p4');
INSERT INTO lab01.events_single_row VALUES (now(), 5, 'signup', 'p5');

-- 2) Batch insert 1M rows in a single INSERT
INSERT INTO lab01.events_batch
SELECT
    now() - (number % 86400) AS event_time,
    number % 100000 AS user_id,
    arrayElement(['click', 'view', 'purchase', 'signup'], (number % 4) + 1) AS event_type,
    concat('payload_', toString(number)) AS payload
FROM numbers(1000000);

-- 3) Compare active part counts and part_type (Compact vs Wide)
SELECT
    table,
    part_type,
    count() AS active_parts,
    sum(rows) AS total_rows,
    formatReadableSize(sum(bytes_on_disk)) AS disk_size
FROM system.parts
WHERE database = 'lab01' AND active
GROUP BY table, part_type
ORDER BY table;

-- 4) Resume merges on single-row table
SYSTEM START MERGES lab01.events_single_row;
