-- Lab 02: Data Modeling A/B Benchmark (ShopFlow)
-- เป้าหมาย: เทียบ events_v1 (naive) กับ events_v2 (tuned: LowCardinality + CODEC + ORDER BY)

-- ตาราง A (naive) — รันได้เลยเพื่อใช้เป็น Baseline
DROP TABLE IF EXISTS shopflow.events_v1;
DROP TABLE IF EXISTS shopflow.events_v2;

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

-- TODO 1: เติม Type, CODEC, PARTITION BY และ ORDER BY ของ shopflow.events_v2 ให้เหมาะกับ query หลัก
--   - ใช้ CODEC(DoubleDelta, ZSTD(3)) กับ event_time
--   - ใช้ LowCardinality(String) กับ event_type, device, country
--   - PARTITION BY toYYYYMM(event_time)
--   - ORDER BY (event_type, toDate(event_time), user_id)
CREATE TABLE shopflow.events_v2
(
    event_time DateTime /* TODO: CODEC(...) */,
    user_id    UInt32,
    product_id UInt32,
    event_type /* TODO: LowCardinality(String) */,
    device     /* TODO: LowCardinality(String) */,
    country    /* TODO: LowCardinality(String) */,
    amount     Decimal(10, 2)
)
ENGINE = MergeTree
-- PARTITION BY ...
-- ORDER BY (...)
;

-- TODO 2: โหลดข้อมูล 2,000,000 แถวจาก shopflow.gen_events เข้าทั้ง events_v1 และ events_v2
-- INSERT INTO shopflow.events_v1 SELECT * FROM shopflow.gen_events LIMIT 2000000;
-- INSERT INTO shopflow.events_v2 SELECT * FROM shopflow.events_v1;

-- TODO 3: รัน Q1 (กรอง event_type = 'purchase' + ช่วงเวลา 1 วัน) บนทั้ง v1 และ v2
--         และ Q2 (กรอง user_id = 12345 อย่างเดียวบน v2)
--         *สำคัญ:* ใส่ SETTINGS use_query_condition_cache = 0, log_comment = 'lab02_q1_v1' (และ lab02_q1_v2, lab02_q2_v2)
--         แล้วปิดท้ายด้วย SYSTEM FLUSH LOGS;

-- TODO 4: เทียบขนาดดิสก์ใน system.parts และจำนวนแถวที่อ่าน (read_rows) ใน system.query_log
--         (หรือรัน labs/02-modeling/checkpoint.sql เพื่อตรวจผล)
