-- Lab 04: Cluster 2x2 + Keeper 3 โหนด + Config 3 ระดับ (Solution · ShopFlow)
-- รันบน ch-s1-r1 ด้วย `make lab4`

CREATE DATABASE IF NOT EXISTS shopflow ON CLUSTER cluster_2x2;

DROP TABLE IF EXISTS shopflow.events_dist ON CLUSTER cluster_2x2 SYNC;
DROP TABLE IF EXISTS shopflow.events_local ON CLUSTER cluster_2x2 SYNC;

-- 1) ตารางเก็บข้อมูลจริงบนแต่ละโหนด (ReplicatedMergeTree)
CREATE TABLE shopflow.events_local ON CLUSTER cluster_2x2
(
    event_time DateTime,
    user_id    UInt32,
    product_id UInt32,
    event_type LowCardinality(String),
    device     LowCardinality(String),
    country    LowCardinality(String),
    amount     Decimal(10, 2)
)
ENGINE = ReplicatedMergeTree('/clickhouse/tables/{shard}/shopflow/events_local', '{replica}')
PARTITION BY toYYYYMM(event_time)
ORDER BY (event_type, toDate(event_time), user_id);

-- 2) ตาราง Distributed (ไม่เก็บข้อมูล ทำหน้าที่ route query/insert ไปแต่ละ shard)
CREATE TABLE shopflow.events_dist ON CLUSTER cluster_2x2
AS shopflow.events_local
ENGINE = Distributed(cluster_2x2, shopflow, events_local, cityHash64(user_id));

-- 3) Insert ข้อมูล ShopFlow 200,000 แถวผ่าน Distributed table (รอให้ส่งครบทุก shard ก่อนตอบกลับ)
INSERT INTO shopflow.events_dist
SETTINGS insert_distributed_sync = 1
SELECT
    toStartOfDay(now()) - INTERVAL 30 DAY + toIntervalSecond(cityHash64(number, 1) % 2592000),
    (cityHash64(number, 2) % 1000000) + 1,
    (cityHash64(number, 3) % 50000) + 1,
    multiIf(r < 70, 'page_view', r < 88, 'click', r < 96, 'add_to_cart', r < 99, 'checkout_start', 'purchase'),
    arrayElement(['mobile', 'desktop', 'tablet'], cityHash64(number, 5) % 3 + 1),
    arrayElement(['TH', 'TH', 'TH', 'TH', 'SG', 'MY', 'VN', 'ID', 'JP', 'US'], cityHash64(number, 6) % 10 + 1),
    if(r >= 99, toDecimal64(50 + ((cityHash64(number, 3) % 50000) % 950), 2), toDecimal64(0, 2))
FROM (SELECT number, cityHash64(number, 4) % 100 AS r FROM numbers(200000));

-- 4) เช็คว่าข้อมูลกระจายไปทั้ง 2 shards
SELECT shardNum() AS shard, hostName() AS host, count() AS rows
FROM shopflow.events_dist
GROUP BY shard, host
ORDER BY shard;

-- 5) วัดผล M10: ลำดับความสำคัญของ Setting (Default -> Session SET -> Query SETTINGS)
SELECT 'default' AS level, value FROM system.settings WHERE name = 'max_threads';
SET max_threads = 2;
SELECT 'session_SET' AS level, value FROM system.settings WHERE name = 'max_threads';
SELECT 'query_SETTINGS' AS level, value FROM system.settings WHERE name = 'max_threads' SETTINGS max_threads = 1;
