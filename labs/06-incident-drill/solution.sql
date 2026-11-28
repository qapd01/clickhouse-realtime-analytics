-- Lab 06: Incident Drill (Solution)
-- Case 1: Too many parts -> DO NOT run OPTIMIZE TABLE ... FINAL (worsens I/O/merge backlog).
--   Root cause: merges stopped or single-row inserts.
--   Fix: resume merges (`SYSTEM START MERGES incidents.too_many_parts`), batch inserts (10k-100k rows), or enable async_insert.
-- Case 2: Memory limit exceeded -> inspect system.query_log (exception_code = 241, memory_usage),
--   Fix: add selective WHERE, reduce max_threads, or switch join_algorithm to grace_hash / partial_merge.
-- Case 3: Stuck mutation -> inspect system.mutations (is_done = 0, parts_to_do, latest_fail_reason).
--   Fix: resume merges (`SYSTEM START MERGES incidents.stuck_mutation`) or cancel bad mutation (`KILL MUTATION WHERE ...`).
-- Case 4: Replica lag (cluster-2x2) -> inspect system.replicas on ch-s1-r2 (absolute_delay, queue_size, fetches_stopped).
--   Fix: `SYSTEM START FETCHES incidents.repl_lag;` and verify queue drains to 0.

-- 1) Inspect active part count per table
SELECT database, table, count() AS active_parts, sum(rows) AS total_rows
FROM system.parts
WHERE active AND database = 'incidents'
GROUP BY database, table
ORDER BY active_parts DESC;

-- 2) Inspect recent MEMORY_LIMIT_EXCEEDED queries
SELECT event_time, exception_code, formatReadableSize(memory_usage) AS mem, left(query, 120) AS query_preview
FROM system.query_log
WHERE type = 'ExceptionWhileProcessing' AND exception_code = 241
ORDER BY event_time DESC
LIMIT 5;

-- 3) Inspect stuck mutations
SELECT database, table, mutation_id, command, parts_to_do, is_done, latest_fail_reason
FROM system.mutations
WHERE is_done = 0;

-- 4) Inspect replication lag (run on cluster nodes)
SELECT database, table, is_readonly, absolute_delay, queue_size
FROM system.replicas;
