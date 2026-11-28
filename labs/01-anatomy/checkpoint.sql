-- Lab 01: Checkpoint
SELECT
    count() AS total_rows,
    countIf(active) AS active_parts
FROM system.parts
WHERE database = 'lab01' AND table = 'events' AND active;
