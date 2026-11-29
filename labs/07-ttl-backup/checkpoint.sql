-- Lab 07 Checkpoint: เทียบจำนวนแถวระหว่าง events_ttl กับ events_restored ต้องเท่ากัน
SELECT 'events_ttl' AS table_name, count() AS rows FROM shopflow.events_ttl
UNION ALL
SELECT 'events_restored', count() FROM shopflow.events_restored;
