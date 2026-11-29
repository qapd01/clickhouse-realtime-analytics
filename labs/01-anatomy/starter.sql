-- Lab 01: MergeTree, Parts & Part Explosion (ShopFlow)
-- ต้องรัน `make setup` ก่อนเพื่อให้มี `shopflow.gen_events`

-- TODO 1: สร้างตาราง shopflow.events_v1 (MergeTree, ORDER BY event_time)
-- TODO 2: ลอง INSERT ทีละแถว 5 ครั้ง (หยุด merge ชั่วคราวด้วย SYSTEM STOP MERGES)
-- TODO 3: ลอง INSERT ก้อนใหญ่ 1 ครั้งจาก shopflow.gen_events (1,000,000 แถว)
-- TODO 4: เทียบจำนวน active parts ใน system.parts และเปิด merge กลับด้วย SYSTEM START MERGES
-- TODO 5: รัน EXPLAIN indexes = 1 ดูว่ากรองด้วย event_time ข้าม granule ไปเท่าไหร่
