# M3 — Ingestion: Batch & Streaming

**Session:** Day 1 · 13:40–14:05 (talk 25 นาที — Kafka แค่ 5 นาที) + 14:05–14:30 Lab 3 แบบสั้น (25 นาที)
**รูปแบบ:** talk + in-class lab สั้น

## Objective (วัดผลได้)
import ได้หลาย format และอธิบายได้ว่า at-least-once ทำให้ duplicate เกิดตรงไหน พร้อมเลือกกลไก dedupe

## Prerequisite
M2 (เลือก engine/key ต้องเข้าใจ modeling ก่อน — ไม่งั้นจะ dedupe ผิดวิธี)

## เนื้อหา

1. **Batch ingestion**
   - `clickhouse-client --query "INSERT ... FORMAT CSV"` จากไฟล์
   - `INSERT INTO ... SELECT * FROM file('data.parquet')` — อ่านในตัว
   - `INSERT INTO ... SELECT * FROM s3(...)` / `url(...)`
   - รองรับ CSV, TSV, JSONEachRow, Parquet, ORC, Avro
2. **Batch size ที่เหมาะสม**
   - เป้า **~10k–100k แถว** ต่อ insert (ขั้นต่ำ ~1,000 แถว, ~1 sync INSERT/sec) — ใหญ่เกิน (เช่น 1M+) เพิ่ม latency และกิน RAM
   - เล็กเกิน → part explosion (M1)
   - ใหญ่เกิน → memory/timeout
3. **async_insert**
   - ให้ server buffer แล้วรวมเป็น part เอง — เหมาะ workload ที่ insert ถี่มาก
   - `async_insert = 1`, `wait_for_async_insert = 1` (ปลอดภัยกว่า 0)
   - ตั้งแต่ `26.2+` `deduplicate_insert = 'enable'` ครอบคลุม `async_insert` ด้วย (แยก per user query)
4. **Streaming & CDC Architecture**
   - Kafka engine table = consumer, ไม่เก็บข้อมูลถาวร; MV ดึงจาก Kafka table → MergeTree ปลายทาง
   - Production essentials สำหรับ Kafka engine: **`kafka_handle_error_mode = 'dead_letter_queue'`** (กัน poison pill ทำ consumer ค้างทั้ง topic) และ **`fsync_after_insert = 1`** (กัน data loss หลัง commit offset)
   - ทางเลือก Production: ClickHouse Kafka Connect Sink, Vector, Benthos
   - **CDC (Change Data Capture):** เช่น Postgres/MySQL → Debezium / PeerDB → `ReplacingMergeTree(ver, is_deleted)` เพื่อซิงก์ OLTP เข้า OLAP
5. **Delivery semantics & Idempotent Retries (Block Deduplication)**
   - ClickHouse + Kafka = **at-least-once** ไม่ใช่ exactly-once; duplicate เกิดเมื่อ consumer restart / offset replay / retry
   - **Block Deduplication:** non-replicated `MergeTree` **ปิดไว้เป็น default** (`non_replicated_deduplication_window = 0`); บน `ReplicatedMergeTree` (รายละเอียดใน M08) คำนวณ checksum ต่อ block อัตโนมัติ หรือระบุ `insert_deduplication_token` ต่อ partition เพื่อ retry batch ซ้ำได้อย่าง idempotent แม้มี `now()`
   - **Row-level dedupe:** ใช้ `ReplacingMergeTree(version)` + `FINAL` หรือ `argMax`
6. **Backfill**
   - โหลดย้อนหลังด้วย `INSERT SELECT` จาก raw table
   - ต้อง idempotent — รันซ้ำต้องไม่ทำให้ข้อมูลซ้ำ

## Lab 3 (25 นาที — in-class แบบสั้น)
1. batch: โหลดไฟล์ตัวอย่างเข้าตาราง
2. ทดลอง `async_insert = 1` เทียบกับ sync insert
3. ส่งซ้ำเพื่อดู dedupe behavior บน ClickHouse `26.8` (ทดสอบพฤติกรรม `non_replicated_deduplication_window` / `ReplacingMergeTree` ให้เห็นจริง)
*(ส่วน streaming Kafka/Redpanda ให้รวบไปทำใน Lab 5 บน Day 2 หรือดูเป็น demo สั้น)*

Checkpoint: "duplicate เกิดที่ขั้นไหน และแก้ที่ไหน"

## Misconceptions
- Kafka engine รับประกัน exactly-once — ไม่จริง
- insert ถี่ = real-time ที่ดีกว่า — มักได้ part explosion
- MV ช่วย dedupe ให้อัตโนมัติ — ไม่ ให้แค่ transform

## สื่อที่ต้องเตรียม
- Redpanda compose (ไม่ใช้ external broker, ไม่พึ่ง network ภายนอก)
- ไฟล์ CSV/Parquet ตัวอย่าง + generator
- demo: stop consumer แล้ว start ใหม่ ให้เห็น duplicate

## ถ้าเวลาขาด
ตัด streaming เหลือ demo 10 นาที, ให้ Lab 3 เป็น homework
