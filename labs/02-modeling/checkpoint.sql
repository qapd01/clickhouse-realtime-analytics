-- Lab 02: Checkpoint (Compare disk size & read_rows)
SELECT
    table,
    sum(rows) AS total_rows,
    formatReadableSize(sum(bytes_on_disk)) AS disk_size
FROM system.parts
WHERE database = 'lab02' AND active
GROUP BY table;
