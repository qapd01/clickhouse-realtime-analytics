-- Lab 03 Checkpoint:
-- 1) เช็ค Step 1 (Batch 50k = 1 Part) จาก system.parts
SELECT name, rows, part_type, active
FROM system.parts
WHERE database = 'shopflow' AND table = 'orders' AND active
ORDER BY name;

-- 2) เช็ค Step 2 (async_insert วิ่งผ่าน Buffer และ Flush ลง Disk จริง) จาก system.asynchronous_insert_log
SYSTEM FLUSH LOGS;
SELECT query_id, flush_query_id, status, bytes, flush_time
FROM system.asynchronous_insert_log
WHERE database = 'shopflow' AND table = 'orders'
ORDER BY event_time DESC
LIMIT 5;

-- 3) เช็ค Step 3–4 (จำนวนแถวแบบ FINAL น้อยกว่าแบบไม่ใส่ FINAL — dedupe ทำงานจริง)
SELECT
    count() AS raw_rows,
    uniqExact(order_id) AS unique_orders
FROM shopflow.orders;

SELECT status, count() AS cnt
FROM shopflow.orders FINAL
GROUP BY status
ORDER BY status;
