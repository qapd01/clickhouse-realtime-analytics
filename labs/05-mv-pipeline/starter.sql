-- Lab 05: Materialized View Real-Time Pipeline (ShopFlow · 60 นาที)
-- เป้าหมาย: สร้าง MV แบบ incremental (AggregatingMergeTree + uniqState/uniqMerge) และเข้าใจเรื่อง backfill

-- TODO 1: สร้าง shopflow.mv_raw_events (MergeTree + TTL 30 วัน + ttl_only_drop_parts = 1)
-- TODO 2: สร้างตารางปลายทาง shopflow.hourly_revenue (AggregatingMergeTree, เก็บ uniqState(user_id) + sum(amount))
-- TODO 3: สร้าง MV shopflow.mv_hourly_revenue TO shopflow.hourly_revenue (ไม่ใช้ POPULATE)
-- TODO 4: Insert ข้อมูลใหม่จาก shopflow.gen_events ผ่าน mv_raw_events -> เช็คผลด้วย uniqMerge(unique_users)
-- TODO 5 (Stretch): ลอง backfill ข้อมูลเก่าที่ insert ก่อนสร้าง MV ด้วย INSERT SELECT และเทียบผลกับ query จาก raw ตรงๆ
