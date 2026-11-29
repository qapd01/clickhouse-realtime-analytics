-- Lab 06: Incident Drill — 4 เคสจริง (Starter)
-- รัน `make seed-incidents` (หรือ `make seed-incidents-cluster` สำหรับเคส 4) ก่อนเริ่ม
-- ภารกิจ: หาต้นเหตุจาก system tables แล้วเขียน "อาการ -> ตารางที่เช็ค -> ต้นเหตุ -> วิธีแก้"

-- 1) เช็คตารางที่มี part เยอะผิดปกติ (system.parts)
SELECT database, table, count() AS active_parts
FROM system.parts
WHERE active AND database = 'incidents'
GROUP BY database, table
ORDER BY active_parts DESC;

-- 2) เช็ค query ที่พังเพราะ RAM เต็ม (system.query_log, exception_code = 241)
-- TODO: เขียน query ดึง event_time, memory_usage, query จาก system.query_log

-- 3) เช็ค mutation ที่ค้างอยู่ (system.mutations)
-- TODO: เขียน query ดึง table, command, parts_to_do, is_done จาก system.mutations

-- 4) เช็ค replica lag บน cluster (system.replicas)
-- TODO: เขียน query ดู is_readonly, absolute_delay, queue_size จาก system.replicas
