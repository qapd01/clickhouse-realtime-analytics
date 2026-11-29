-- Lab 02 Checkpoint: เทียบขนาดดิสก์และจำนวนแถวที่อ่านระหว่าง v1 กับ v2
SELECT
    table,
    sum(rows) AS total_rows,
    formatReadableSize(sum(bytes_on_disk)) AS disk_size
FROM system.parts
WHERE database = 'shopflow' AND table IN ('events_v1', 'events_v2') AND active
GROUP BY table
ORDER BY table;

SELECT
    log_comment,
    query_duration_ms,
    read_rows,
    formatReadableSize(read_bytes) AS read_size
FROM system.query_log
WHERE type = 'QueryFinish' AND log_comment LIKE 'lab02_%'
ORDER BY event_time DESC
LIMIT 6;
