-- Lab 04 Checkpoint: ตรวจจำนวนแถวรวม (200,000) และสถานะ replica (is_readonly = 0, queue_size = 0)
SELECT count() AS total_distributed_rows FROM shopflow.events_dist;

SELECT
    database,
    table,
    is_readonly,
    absolute_delay,
    queue_size
FROM system.replicas
WHERE database = 'shopflow' AND table = 'events_local';
