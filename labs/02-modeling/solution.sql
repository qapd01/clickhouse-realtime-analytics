-- Lab 02: Data Modeling A/B Benchmark (Solution · ShopFlow)
-- เป้าหมาย: เห็นผลของ ORDER BY, LowCardinality และ CODEC ต่อขนาดดิสก์และ read_rows จริง

DROP TABLE IF EXISTS shopflow.events_v1;
DROP TABLE IF EXISTS shopflow.events_v2;

-- ตาราง A (naive): String ปกติ, ORDER BY แค่ event_time
CREATE TABLE shopflow.events_v1
(
    event_time DateTime,
    user_id    UInt32,
    product_id UInt32,
    event_type String,
    device     String,
    country    String,
    amount     Decimal(10, 2)
)
ENGINE = MergeTree
ORDER BY event_time;

-- ตาราง B (tuned): LowCardinality + CODEC + ORDER BY ตรงกับ query หลัก
CREATE TABLE shopflow.events_v2
(
    event_time DateTime CODEC(DoubleDelta, ZSTD(3)),
    user_id    UInt32,
    product_id UInt32,
    event_type LowCardinality(String),
    device     LowCardinality(String),
    country    LowCardinality(String),
    amount     Decimal(10, 2)
)
ENGINE = MergeTree
PARTITION BY toYYYYMM(event_time)
ORDER BY (event_type, toDate(event_time), user_id);

-- โหลด 2,000,000 แถวเหมือนกันทั้งสองตาราง
INSERT INTO shopflow.events_v1 SELECT * FROM shopflow.gen_events LIMIT 2000000;
INSERT INTO shopflow.events_v2 SELECT * FROM shopflow.events_v1;

-- Q1: ตรงกับ ORDER BY ของ v2 (ปิด cache เพื่อเทียบแฟร์ๆ)
SELECT count(), sum(amount)
FROM shopflow.events_v1
WHERE event_type = 'purchase' AND event_time >= now() - INTERVAL 10 DAY AND event_time < now() - INTERVAL 9 DAY
SETTINGS use_query_condition_cache = 0, log_comment = 'lab02_q1_v1';

SELECT count(), sum(amount)
FROM shopflow.events_v2
WHERE event_type = 'purchase' AND event_time >= now() - INTERVAL 10 DAY AND event_time < now() - INTERVAL 9 DAY
SETTINGS use_query_condition_cache = 0, log_comment = 'lab02_q1_v2';

-- Q2: lookup ตาม user_id อย่างเดียว (ไม่ตรงคอลัมน์แรกของทั้งคู่ -> ช้าทั้งคู่)
SELECT count()
FROM shopflow.events_v2
WHERE user_id = 12345
SETTINGS use_query_condition_cache = 0, log_comment = 'lab02_q2_v2';

-- ดู EXPLAIN ของ Q1 บน v2
EXPLAIN indexes = 1
SELECT count()
FROM shopflow.events_v2
WHERE event_type = 'purchase' AND event_time >= now() - INTERVAL 10 DAY AND event_time < now() - INTERVAL 9 DAY
SETTINGS use_query_condition_cache = 0;

SYSTEM FLUSH LOGS;
