-- Lab 07: Managing Data — Partition, TTL & Native Backup (Take-home · ShopFlow)
-- เป้าหมาย: จัดการ partition, ตั้ง TTL แบบลบทั้ง part (ttl_only_drop_parts = 1) และ backup/restore ตาราง

-- TODO 1: สร้าง shopflow.events_ttl จาก shopflow.gen_events (แบ่ง partition รายวัน + TTL ลบข้อมูลเก่าเกิน 15 วัน)
-- TODO 2: ลอง DETACH / ATTACH partition ของวันแรกในตาราง แล้วเช็คจำนวนแถวใน system.parts
-- TODO 3: สั่ง BACKUP TABLE shopflow.events_ttl TO File('shopflow_events_backup.tar.gz')
-- TODO 4: ลอง RESTORE กลับลงตารางใหม่ shopflow.events_restored แล้วเช็คว่าจำนวนแถวเท่ากัน
