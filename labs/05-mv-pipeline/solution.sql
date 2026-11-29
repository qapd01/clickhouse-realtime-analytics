-- Lab 05: Materialized View Real-Time Pipeline (Solution · ShopFlow)

DROP VIEW IF EXISTS shopflow.mv_hourly_revenue;
DROP TABLE IF EXISTS shopflow.hourly_revenue;
DROP TABLE IF EXISTS shopflow.mv_raw_events;

-- 1) ตาราง raw รับ event (ตั้ง TTL 30 วันแบบลบทั้ง part)
CREATE TABLE shopflow.mv_raw_events
(
    event_time DateTime,
    user_id    UInt32,
    product_id UInt32,
    event_type LowCardinality(String),
    device     LowCardinality(String),
    country    LowCardinality(String),
    amount     Decimal(10, 2)
)
ENGINE = MergeTree
PARTITION BY toYYYYMM(event_time)
ORDER BY (event_type, event_time)
TTL event_time + INTERVAL 30 DAY DELETE
SETTINGS ttl_only_drop_parts = 1;

-- 2) ตารางสรุปรายชั่วโมง (AggregatingMergeTree เก็บ state ของ uniq)
CREATE TABLE shopflow.hourly_revenue
(
    hour_bucket  DateTime,
    country      LowCardinality(String),
    event_count  SimpleAggregateFunction(sum, UInt64),
    unique_users AggregateFunction(uniq, UInt32),
    revenue      SimpleAggregateFunction(sum, Decimal(38, 2))
)
ENGINE = AggregatingMergeTree
ORDER BY (country, hour_bucket);

-- 3) ใส่ข้อมูลเก่าก่อนสร้าง MV (จำลองข้อมูลย้อนหลังที่ MV จะไม่เห็นเอง)
INSERT INTO shopflow.mv_raw_events
SELECT * FROM shopflow.gen_events
WHERE event_type = 'purchase' AND event_time < now() - INTERVAL 15 DAY
LIMIT 50000;

-- 4) สร้าง Incremental MV (ไม่ใช้ POPULATE เพื่อกันข้อมูลหายระหว่างสร้าง)
CREATE MATERIALIZED VIEW shopflow.mv_hourly_revenue
TO shopflow.hourly_revenue
AS SELECT
    toStartOfHour(event_time) AS hour_bucket,
    country,
    count() AS event_count,
    uniqState(user_id) AS unique_users,
    sum(toDecimal64(amount, 2)) AS revenue
FROM shopflow.mv_raw_events
WHERE event_type = 'purchase'
GROUP BY hour_bucket, country;

-- 5) ข้อมูลใหม่ไหลเข้า mv_raw_events -> MV ทำงานอัตโนมัติ
INSERT INTO shopflow.mv_raw_events
SELECT * FROM shopflow.gen_events
WHERE event_type = 'purchase' AND event_time >= now() - INTERVAL 15 DAY
LIMIT 50000;

-- 6) Stretch: Backfill ข้อมูลเก่าที่เข้ามาก่อนสร้าง MV
INSERT INTO shopflow.hourly_revenue
SELECT
    toStartOfHour(event_time) AS hour_bucket,
    country,
    count() AS event_count,
    uniqState(user_id) AS unique_users,
    sum(toDecimal64(amount, 2)) AS revenue
FROM shopflow.mv_raw_events
WHERE event_type = 'purchase' AND event_time < now() - INTERVAL 15 DAY
GROUP BY hour_bucket, country;

-- 7) อ่านผลสรุปจากตาราง MV ด้วย -Merge
SELECT
    country,
    sum(event_count) AS orders,
    uniqMerge(unique_users) AS buyers,
    sum(revenue) AS total_revenue
FROM shopflow.hourly_revenue
GROUP BY country
ORDER BY total_revenue DESC;
