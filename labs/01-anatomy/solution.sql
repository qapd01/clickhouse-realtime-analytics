-- Lab 01: MergeTree, Parts & Part Explosion (Solution · ShopFlow)
-- เป้าหมาย: เห็นว่า 1 INSERT = 1 part, เปรียบเทียบ insert เล็ก vs batch และอ่าน EXPLAIN indexes = 1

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

-- 1) หยุด merge ชั่วคราว แล้วลอง insert ทีละแถว 5 รอบ -> จะเกิด 5 parts
SYSTEM STOP MERGES shopflow.events_tiny;
INSERT INTO shopflow.events_tiny SETTINGS async_insert = 0 SELECT * FROM shopflow.gen_events LIMIT 1;
INSERT INTO shopflow.events_tiny SETTINGS async_insert = 0 SELECT * FROM shopflow.gen_events LIMIT 1;
INSERT INTO shopflow.events_tiny SETTINGS async_insert = 0 SELECT * FROM shopflow.gen_events LIMIT 1;
INSERT INTO shopflow.events_tiny SETTINGS async_insert = 0 SELECT * FROM shopflow.gen_events LIMIT 1;
INSERT INTO shopflow.events_tiny SETTINGS async_insert = 0 SELECT * FROM shopflow.gen_events LIMIT 1;

-- 2) Insert ก้อนใหญ่ 1 ครั้ง (1,000,000 แถว) เข้า events_v1 -> เกิด part น้อยมาก
INSERT INTO shopflow.events_v1
SELECT * FROM shopflow.gen_events LIMIT 1000000;

-- 3) เทียบจำนวน part และขนาดบนดิสก์
SELECT
    table,
    part_type,
    count() AS active_parts,
    sum(rows) AS total_rows,
    formatReadableSize(sum(bytes_on_disk)) AS disk_size
FROM system.parts
WHERE database = 'shopflow' AND table IN ('events_tiny', 'events_v1') AND active
GROUP BY table, part_type
ORDER BY table;

-- 4) เปิด merge กลับ (ในงานจริงปล่อยให้ background merge รวมเอง ไม่ต้องสั่ง OPTIMIZE TABLE)
SYSTEM START MERGES shopflow.events_tiny;

-- 5a) ดูการใช้ Sparse Primary Index เมื่อกรองด้วยคอลัมน์ใน ORDER BY (ปิด cache เพื่อดูผลดิบ)
EXPLAIN indexes = 1
SELECT count()
FROM shopflow.events_v1
WHERE event_time >= now() - INTERVAL 10 DAY AND event_time < now() - INTERVAL 9 DAY
SETTINGS use_query_condition_cache = 0;

-- 5b) เทียบกับคอลัมน์ที่ "ไม่อยู่ใน" ORDER BY -> จะเห็น Condition: true, Granules: 123/123 (Full Scan)
EXPLAIN indexes = 1
SELECT count()
FROM shopflow.events_v1
WHERE country = 'TH'
SETTINGS use_query_condition_cache = 0;
