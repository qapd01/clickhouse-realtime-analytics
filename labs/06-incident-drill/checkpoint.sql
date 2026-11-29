-- Lab 06 Checkpoint: หลังแก้เคส 1 และ 3 แล้วต้องไม่มี mutation ค้าง และ merges กลับมาทำงานปกติ
SELECT database, table, count() AS active_parts
FROM system.parts
WHERE active AND database = 'incidents'
GROUP BY database, table;

SELECT count() AS stuck_mutations
FROM system.mutations
WHERE is_done = 0;
