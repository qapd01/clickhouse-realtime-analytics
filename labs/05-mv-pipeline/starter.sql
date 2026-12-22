-- Lab 05: Materialized View Real-Time Pipeline (ShopFlow · 60 นาที)
-- เป้าหมาย: สร้าง MV แบบ incremental (AggregatingMergeTree + uniqState/uniqMerge) และเข้าใจเรื่อง backfill

DROP VIEW IF EXISTS shopflow.mv_hourly_revenue;
DROP TABLE IF EXISTS shopflow.hourly_revenue;
DROP TABLE IF EXISTS shopflow.mv_raw_events;

-- TODO 1: สร้าง shopflow.mv_raw_events (MergeTree + TTL 30 วัน + ttl_only_drop_parts = 1)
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

-- TODO 2: สร้างตารางปลายทาง shopflow.hourly_revenue (AggregatingMergeTree)
--   - event_count:  SimpleAggregateFunction(sum, UInt64)
--   - unique_users: AggregateFunction(uniq, UInt32)
--   - revenue:      SimpleAggregateFunction(sum, Decimal(38, 2))
CREATE TABLE shopflow.hourly_revenue
(
    hour_bucket  DateTime,
    country      LowCardinality(String),
    event_count  /* TODO: SimpleAggregateFunction(sum, UInt64) */,
    unique_users /* TODO: AggregateFunction(uniq, UInt32) */,
    revenue      /* TODO: SimpleAggregateFunction(sum, Decimal(38, 2)) */
)
ENGINE = /* TODO: AggregatingMergeTree */
ORDER BY (country, hour_bucket);

-- ใส่ข้อมูลเก่าก่อนสร้าง MV (50,000 แถว — จำลองข้อมูลย้อนหลังที่ MV จะไม่เห็นเอง)
INSERT INTO shopflow.mv_raw_events
SELECT * FROM shopflow.gen_events
WHERE event_type = 'purchase' AND event_time < now() - INTERVAL 15 DAY
LIMIT 50000;

-- TODO 3: สร้าง MV shopflow.mv_hourly_revenue TO shopflow.hourly_revenue (ห้ามใช้ POPULATE!)
--         SELECT toStartOfHour(event_time) AS hour_bucket, country,
--                count() AS event_count, uniqState(user_id) AS unique_users,
--                sum(toDecimal64(amount, 2)) AS revenue
--         FROM shopflow.mv_raw_events WHERE event_type = 'purchase' GROUP BY hour_bucket, country;

-- TODO 4: Insert ข้อมูลใหม่ 50,000 แถว (event_time >= now() - INTERVAL 15 DAY) เข้า mv_raw_events
--         แล้วลองอ่านผลจาก shopflow.hourly_revenue ด้วย sum(event_count), uniqMerge(unique_users), sum(revenue)

-- TODO 5 (Stretch): Backfill ข้อมูลเก่าที่เข้าก่อนสร้าง MV (event_time < now() - INTERVAL 15 DAY)
--                   ลง shopflow.hourly_revenue ด้วย INSERT INTO ... SELECT ...
--                   แล้วรัน labs/05-mv-pipeline/checkpoint.sql เทียบ from_raw vs from_mv (ต้องเท่ากันเป๊ะ!)
