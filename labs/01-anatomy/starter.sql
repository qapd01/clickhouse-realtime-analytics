-- Lab 01: MergeTree, Parts & Part Explosion (ShopFlow)
-- ต้องรัน `make setup` ก่อนเพื่อให้มี `shopflow.gen_events`

-- TODO 1: สร้างตาราง shopflow.events_v1 และ shopflow.events_tiny (รัน DDL นี้ได้เลย)
DROP TABLE IF EXISTS shopflow.events_tiny;
DROP TABLE IF EXISTS shopflow.events_v1;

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

CREATE TABLE shopflow.events_tiny AS shopflow.events_v1;

-- TODO 2: หยุด merge ชั่วคราวด้วย SYSTEM STOP MERGES shopflow.events_tiny;
--         แล้ว INSERT ทีละ 1 แถว 5 ครั้ง (ใส่ SETTINGS async_insert = 0)
--         ตัวอย่าง: INSERT INTO shopflow.events_tiny SETTINGS async_insert = 0 SELECT * FROM shopflow.gen_events LIMIT 1;

-- TODO 3: INSERT ก้อนใหญ่ 1 ครั้ง (1,000,000 แถว) จาก shopflow.gen_events เข้า shopflow.events_v1

-- TODO 4: เทียบจำนวน active_parts, part_type, total_rows, disk_size ใน system.parts
--         แล้วเปิด merge กลับด้วย SYSTEM START MERGES shopflow.events_tiny;

-- TODO 5: รัน EXPLAIN indexes = 1 เทียบ 2 กรณี (ใส่ SETTINGS use_query_condition_cache = 0 เพื่อดูผลดิบ)
--         5a) กรองด้วย event_time (อยู่ใน ORDER BY) -> สังเกต Search Algorithm: binary search และ Granules: ~5-6/123
--         5b) กรองด้วย country = 'TH' (ไม่อยู่ใน ORDER BY) -> สังเกต Condition: true และ Granules: 123/123 (Full Scan!)
