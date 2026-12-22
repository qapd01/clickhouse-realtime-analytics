-- Lab 03: Ingestion — Batch, async_insert และ Dedupe (ShopFlow · 25 นาที)
-- เป้าหมาย: เห็นความต่างของ sync vs async_insert และวิธีจัดการข้อมูลซ้ำด้วย ReplacingMergeTree

-- TODO 1: สร้างตาราง shopflow.orders ด้วย ReplacingMergeTree(version), ORDER BY order_id
DROP TABLE IF EXISTS shopflow.orders;
CREATE TABLE shopflow.orders
(
    order_id   UInt64,
    user_id    UInt32,
    product_id UInt32,
    amount     Decimal(10, 2),
    status     LowCardinality(String),
    version    UInt32
)
ENGINE = /* TODO: ReplacingMergeTree(version) */
ORDER BY /* TODO: order_id */;

-- TODO 2a: Batch insert คำสั่งซื้อจาก shopflow.gen_events (กรอง event_type = 'purchase', LIMIT 50000)
--          สร้าง order_id ด้วย cityHash64(user_id, product_id, event_time), status = 'paid', version = 1

-- TODO 2b: ลอง insert ทีละแถวด้วย async_insert = 1, wait_for_async_insert = 1
--          เช่น VALUES (9990001, 101, 501, 250.00, 'paid', 1) และ (9990002, 102, 502, 490.00, 'paid', 1)

-- TODO 3: จำลองการส่งซ้ำ / อัปเดตสถานะ (at-least-once)
--         insert order_id เดิมที่ user_id % 20 = 1 พร้อม status = 'refunded', version = 2

-- TODO 4: เทียบผล SELECT ธรรมดา (ยังเห็นซ้ำทั้ง version 1 & 2) กับ
--         4a) SELECT ... FROM shopflow.orders FINAL GROUP BY status
--         4b) SELECT latest_status, count() FROM (SELECT order_id, argMax(status, version) AS latest_status FROM shopflow.orders GROUP BY order_id) GROUP BY latest_status
