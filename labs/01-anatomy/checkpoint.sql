-- Lab 01 Checkpoint: ต้องเห็น events_v1 มี 1,000,000 แถว และ events_tiny มี 5 แถว
SELECT
    table,
    count() AS active_parts,
    sum(rows) AS total_rows,
    formatReadableSize(sum(bytes_on_disk)) AS disk_size
FROM system.parts
WHERE database = 'shopflow' AND table IN ('events_tiny', 'events_v1') AND active
GROUP BY table
ORDER BY table;
