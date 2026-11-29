-- Lab 07: Managing Data — Partition, TTL & Native Backup (Solution · ShopFlow)

DROP TABLE IF EXISTS shopflow.events_ttl;
DROP TABLE IF EXISTS shopflow.events_restored;

-- 1) สร้างตารางแบ่ง partition รายวัน + TTL ลบข้อมูลเก่าเกิน 15 วัน (ลบทั้ง part ไม่ rewrite)
CREATE TABLE shopflow.events_ttl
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
PARTITION BY toYYYYMMDD(event_time)
ORDER BY (event_type, event_time)
TTL event_time + INTERVAL 15 DAY DELETE
SETTINGS ttl_only_drop_parts = 1;

-- โหลด 200,000 แถว (ครอบคลุม 30 วันย้อนหลัง -> ครึ่งหนึ่งจะเข้าเกณฑ์ TTL)
INSERT INTO shopflow.events_ttl
SELECT * FROM shopflow.gen_events LIMIT 200000;

-- ดู partition ที่เหลือหลัง TTL ทำงาน
SELECT
    partition,
    count() AS parts,
    sum(rows) AS rows
FROM system.parts
WHERE database = 'shopflow' AND table = 'events_ttl' AND active
GROUP BY partition
ORDER BY partition;

-- 2) Native Backup (บน local ใช้ .tar.gz หรือ .zip ได้; บน S3 รุ่น 26.8 ให้ใช้ directory prefix หรือ .tar.gz)
BACKUP TABLE shopflow.events_ttl TO File('shopflow_events_backup.tar.gz');

-- 3) Restore ลงตารางใหม่เพื่อยืนยันว่า backup ใช้งานได้จริง
RESTORE TABLE shopflow.events_ttl AS shopflow.events_restored
FROM File('shopflow_events_backup.tar.gz');
