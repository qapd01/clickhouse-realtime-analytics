-- Lab 03 Checkpoint: เช็คว่าจำนวนแถวแบบ FINAL น้อยกว่าแบบไม่ใส่ FINAL (dedupe ทำงานจริง)
SELECT
    count() AS raw_rows,
    uniqExact(order_id) AS unique_orders
FROM shopflow.orders;

SELECT status, count() AS cnt
FROM shopflow.orders FINAL
GROUP BY status
ORDER BY status;
