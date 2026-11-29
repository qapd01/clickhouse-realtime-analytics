-- Lab 03: Ingestion — Batch, async_insert และ Dedupe (Solution · ShopFlow)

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
ENGINE = ReplacingMergeTree(version)
ORDER BY order_id;

-- 1) Batch insert คำสั่งซื้อจาก ShopFlow (กรองเฉพาะ purchase)
INSERT INTO shopflow.orders
SELECT
    cityHash64(user_id, product_id, event_time) AS order_id,
    user_id,
    product_id,
    amount,
    'paid' AS status,
    1 AS version
FROM shopflow.gen_events
WHERE event_type = 'purchase'
LIMIT 50000;

-- 2) ทดลอง async_insert (server buffer รวมให้เอง เหมาะกับยิงทีละน้อยถี่ๆ)
INSERT INTO shopflow.orders
SETTINGS async_insert = 1, wait_for_async_insert = 1
VALUES (9990001, 101, 501, 250.00, 'paid', 1);

INSERT INTO shopflow.orders
SETTINGS async_insert = 1, wait_for_async_insert = 1
VALUES (9990002, 102, 502, 490.00, 'paid', 1);

-- 3) จำลองการส่งซ้ำ / อัปเดตสถานะเป็น version 2 (at-least-once)
INSERT INTO shopflow.orders
SELECT order_id, user_id, product_id, amount, 'refunded', 2
FROM shopflow.orders
WHERE user_id % 20 = 1;

-- 4) เทียบก่อน dedupe (ยังมีทั้ง version 1 และ 2) vs หลัง dedupe ด้วย FINAL
SELECT *
FROM (
    SELECT 'without_final' AS mode, status, count() AS cnt FROM shopflow.orders GROUP BY status
    UNION ALL
    SELECT 'with_final' AS mode, status, count() AS cnt FROM shopflow.orders FINAL GROUP BY status
)
ORDER BY mode, status;

-- 5) ทางเลือกที่ไม่ใช้ FINAL: ใช้ argMax(status, version)
SELECT latest_status, count() AS cnt
FROM (
    SELECT order_id, argMax(status, version) AS latest_status
    FROM shopflow.orders
    GROUP BY order_id
)
GROUP BY latest_status
ORDER BY latest_status;
