-- Lab 06: Incident Drill (Starter)
-- Run incidents/seed-incidents.sh first, then diagnose using system tables:
-- 1. system.processes
-- 2. system.parts
-- 3. system.mutations
-- 4. system.replicas

SELECT * FROM system.processes;
SELECT database, table, count() AS parts FROM system.parts WHERE active GROUP BY database, table HAVING parts > 50;
SELECT database, table, mutation_id, is_done, latest_fail_reason FROM system.mutations WHERE is_done = 0;
