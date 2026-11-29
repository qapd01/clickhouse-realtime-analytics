-- Lab 03: Ingestion — Batch, async_insert และ Dedupe (ShopFlow · 25 นาที)
-- เป้าหมาย: เห็นความต่างของ sync vs async_insert และวิธีจัดการข้อมูลซ้ำด้วย ReplacingMergeTree

-- TODO 1: สร้าง shopflow.orders_ingest (ReplacingMergeTree(version), ORDER BY order_id)
-- TODO 2: ลอง insert ข้อมูลซื้อสินค้าจาก shopflow.gen_events ด้วย async_insert = 1, wait_for_async_insert = 1
-- TODO 3: จำลองการส่งซ้ำ (at-least-once) โดย insert order_id เดิมพร้อม version ใหม่ (เช่น status = 'refunded', version = 2)
-- TODO 4: เทียบผล SELECT ธรรมดา (ยังเห็นซ้ำ) กับ SELECT ... FINAL และ argMax(status, version)
