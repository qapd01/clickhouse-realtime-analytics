-- Lab 04: Checkpoint
SELECT
    hostName() AS host,
    count() AS rows_on_shard
FROM clusterAllReplicas('cluster_2x2', 'lab04', 'events_local')
GROUP BY host
ORDER BY host;
