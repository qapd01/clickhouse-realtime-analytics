# M03 · Ingestion: Batch & Streaming

**Day 1 · 13:40–14:05 บรรยาย 25 นาที · 14:05–14:30 Lab 3 25 นาที**  
**สภาพแวดล้อม Lab:** ClickHouse `26.8` (LTS) บน Docker Compose (`make up-1` + `make setup`)  
เอกสารชุดนี้จัดทำสำหรับผู้สอนและผู้เรียน ครอบคลุมกลยุทธ์การนำเข้าข้อมูล (Batch Sizing, `async_insert`, Delivery Semantics & Deduplication, ภาพรวม Streaming/Kafka/CDC) และ Lab 3 ทดลองจริงบนตาราง `shopflow.orders`

---

## เป้าหมายการเรียนรู้ (Learning Objectives)

เมื่อจบ M03 ผู้เรียนจะสามารถ:
1. เลือกขนาด Batch ที่เหมาะสม (`10k–100k` แถวต่อครั้ง) และอธิบายความเสี่ยงเมื่อ batch เล็กเกินไป vs ใหญ่เกินไปได้
2. ใช้ `async_insert = 1` คู่กับ `wait_for_async_insert = 1` เพื่อรองรับการเขียนความถี่สูงได้ปลอดภัย
3. อธิบายได้ว่าเหตุใดระบบส่งข้อมูลแบบ **at-least-once** (รวมถึง Kafka Engine) จึงทำให้เกิดข้อมูลซ้ำ และแยกแยะกลไก **Block-level Deduplication** (`insert_deduplication_token`) กับ **Row-level Deduplication** (`ReplacingMergeTree(version)` + `FINAL` / `argMax`) ได้ถูกต้อง

---

## ตารางคุมเวลา (Run-of-Show · 50 นาที)

| เวลา | ช่วง | กิจกรรมและจุดเน้น |
|---|---|---|
| 13:40–13:47 | **1. Batch Ingestion & Sweet Spot** | Format ที่รองรับ (`CSV`, `JSONEachRow`, `Parquet`, `s3()`), ขนาด Batch ที่เหมาะสม (`10k–100k` แถว) |
| 13:47–13:52 | **2. `async_insert` & Safety** | Server-side buffering, `wait_for_async_insert = 1`, และ `deduplicate_insert` ใน `26.2+` |
| 13:52–14:00 | **3. Delivery Semantics & Dedupe** | At-least-once → Duplicate, Block Deduplication + `insert_deduplication_token`, `ReplacingMergeTree(version)` + `FINAL` vs `argMax` |
| 14:00–14:05 | **4. Streaming, Kafka & CDC (5 นาที)** | Kafka Engine + MV, Gotcha (ไม่ใช่ exactly-once!), DLQ & `fsync_after_insert`, CDC และ Backfill |
| 14:05–14:22 | **5. Lab 3 · Batch, `async_insert` & Dedupe** | รัน `labs/03-ingestion/` บน `shopflow.orders` เทียบผล `52,532` raw rows vs `50,002` unique orders (`FINAL` vs `argMax`) |
| 14:22–14:30 | **6. Debrief, Misconceptions & Checkpoint** | ตรวจ `labs/03-ingestion/checkpoint.sql`, ล้างความเข้าใจผิด และส่งต่อ M04 |

> **แผนสำรองหากเวลาขาด:** ย่อหัวข้อ Streaming & CDC เหลือ 2 นาที (เน้นแค่ว่า Kafka Engine เป็น at-least-once และใช้คู่ MV) เพื่อรักษาเวลา 25 นาทีเต็มของ Lab 3 ไว้ให้ครบ

---

## 1. Batch Ingestion & ขนาด Batch ที่เหมาะสม (13:40–13:47)

**ข้อความบนสไลด์:**
> **ClickHouse อ่านไฟล์ได้หลาย Format ในตัว:** `CSV`, `TSV`, `JSONEachRow`, `Parquet`, `ORC`, `Avro`
> - จาก CLI / Pipe: `clickhouse-client --query "INSERT INTO t FORMAT CSV" < data.csv`
> - จากไฟล์ในเครื่อง: `INSERT INTO t SELECT * FROM file('data.parquet')`
> - จาก Object Storage / HTTP: `INSERT INTO t SELECT * FROM s3('https://...', 'Parquet')` / `url(...)`
>
> **Batch Size Sweet Spot:** เป้าหมาย **`10,000–100,000` แถวต่อ `INSERT`** (ขั้นต่ำ ~1,000 แถว, ราว ~1 sync insert/วินาที)

**บทพูดผู้สอน:**
> "จาก M01 เราเห็นแล้วว่า 1 `INSERT` เท่ากับ 1 Part ใหม่บนดิสก์ ดังนั้นคำถามที่ทุกคนต้องเจอใน Production คือ 'แล้วควรรวมกี่แถวต่อ 1 INSERT ดี?'  
> คำตอบมาตรฐานจาก ClickHouse คือช่วง **`10,000–100,000` แถวต่อครั้ง** ครับ  
> - ถ้า **เล็กเกินไป** (เช่น 1–100 แถว ยิงวินาทีละ 50 ครั้ง) → เกิด Part Explosion (`Too many parts`), Merge ตามไม่ทัน  
> - ถ้า **ใหญ่เกินไป** (เช่น ยัดทีเดียว 10 ล้านแถว) → กิน RAM ตอน sort สูง, เพิ่ม latency กว่าข้อมูลจะโผล่ และถ้าเน็ตหลุดกลางทางต้อง retry ทั้งก้อนใหม่"

---

## 2. `async_insert` สำหรับ Workload ที่ยิงถี่ (13:47–13:52)

เมื่อฝั่ง Client ไม่สามารถทำ batching เองได้ (เช่น microservice หลายร้อยตัว หรือ IoT ยิง event เข้ามาพร้อมกัน):

```sql
INSERT INTO shopflow.orders
SETTINGS async_insert = 1, wait_for_async_insert = 1
VALUES (9990001, 101, 501, 250.00, 'paid', 1);
```

- **`async_insert = 1`:** ClickHouse จะเก็บข้อมูลไว้ใน in-memory buffer ฝั่ง server ชั่วคราว แล้วค่อย flush รวมกันลงดิสก์เป็น Part เดียวเมื่อครบขนาดหรือครบเวลา (`async_insert_busy_timeout_ms`)
- **`wait_for_async_insert = 1` (แนะนำเป็นหลัก):** Client จะรอจนกว่า server flush ลงดิสก์สำเร็จจริงก่อนตอบ OK — ได้ทั้งความปลอดภัย (ไม่เงียบหายถ้า server ดับ) และได้ backpressure อัตโนมัติ (ถ้าตั้งเป็น `0` จะเป็น fire-and-forget เสี่ยงข้อมูลหายหรือ error เงียบ)
- **อัปเดตสำคัญตั้งแต่ `26.2+`:** `deduplicate_insert = 'enable'` รองรับการทำงานร่วมกับ `async_insert` แล้ว (แยกตาม user query) ช่วยลดปัญหาข้อมูลซ้ำเมื่อ client retry

แหล่งอ้างอิง: [Bulk Inserts](https://clickhouse.com/docs/concepts/features/operations/insert/bulkinserts), [Asynchronous Inserts](https://clickhouse.com/docs/concepts/features/operations/insert/asyncinserts)

---

## 3. Delivery Semantics & Deduplication (13:52–14:00)

```mermaid
flowchart LR
    P["Producer / Pipeline"] -->|"Retry เมื่อ timeout / restart"| C["ClickHouse Ingestion\n(At-Least-Once)"]
    C --> B["1. Block-level Dedupe\n(ReplicatedMergeTree checksum /\ninsert_deduplication_token)"]
    C --> R["2. Row-level Dedupe\n(ReplacingMergeTree(version)\n+ FINAL หรือ argMax)"]
```

### 3.1 ทำไมข้อมูลถึงซ้ำ? (At-Least-Once Delivery)
ในระบบ distributed เมื่อ client ส่ง `INSERT` ไปแล้วเกิด network timeout ก่อนได้รับ response client ไม่รู้ว่า ClickHouse เขียนเสร็จหรือยัง จึงต้อง **retry** ส่งซ้ำ — เช่นเดียวกับ Kafka consumer ที่ restart หลังเขียนลงตารางแต่ก่อน commit offset ผลคือระบบ ingestion แทบทั้งหมดทำงานแบบ **at-least-once** (ได้อย่างน้อย 1 ครั้ง = มีโอกาสซ้ำได้เสมอ)

### 3.2 กลไกกันซ้ำ 2 ระดับใน ClickHouse

1. **ระดับ Block (Block Deduplication):**
   - บน `MergeTree` ธรรมดา (non-replicated) **ปิดไว้เป็น default** (`non_replicated_deduplication_window = 0`) — ถ้ารัน `INSERT` เดิมซ้ำ ข้อมูลจะเข้าซ้ำทันที
   - บน `ReplicatedMergeTree` (จะลงมือทำใน M08) ClickHouse คำนวณ hash checksum ของแต่ละ block อัตโนมัติเพื่อกัน block ซ้ำ
   - **`insert_deduplication_token`:** หาก batch มีคอลัมน์ที่ค่าเปลี่ยนทุกรอบที่ retry (เช่น `now()` หรือ `generateUUIDv4()`) checksum จะไม่เท่าเดิม ให้ระบุ token คงที่ต่อ batch/partition เช่น:
     ```sql
     INSERT INTO ... SETTINGS insert_deduplication_token = 'batch-2026-11-29-001' VALUES (...);
     ```
     ช่วยให้ retry ได้อย่าง **idempotent** จริง ๆ

2. **ระดับแถว (Row-level Deduplication ด้วย `ReplacingMergeTree(version)`):**
   - เหมาะทั้งกรณีข้อมูลซ้ำข้าม batch และกรณี **อัปเดตสถานะ** (เช่น `order_id` เดิมเปลี่ยนจาก `'paid'` version 1 → `'refunded'` version 2)
   - **ข้อควรจำสำคัญ:** `ReplacingMergeTree` จะลบแถวเวอร์ชันเก่าออก **ตอน Background Merge เท่านั้น** — ก่อน merge เสร็จ `SELECT` ธรรมดาจะยังเห็นทั้ง 2 แถว!
   - **วิธีอ่านให้ได้ค่าล่าสุดเสมอ:**
     - **วิธีที่ 1: `SELECT ... FROM shopflow.orders FINAL`** — เขียนสั้น อ่านง่าย, ClickHouse ทำ merge-on-read เฉพาะส่วนที่จำเป็น (มีต้นทุน CPU/RAM เพิ่มบ้างแต่ถูกปรับปรุงให้ขนานได้ดีขึ้นมากในรุ่นใหม่)
     - **วิธีที่ 2: `argMax(status, version)` + `GROUP BY order_id`** — คุมการประมวลผลเองได้ชัดเจนใน SQL และเหมาะเมื่อต้องดึงเฉพาะไม่กี่คอลัมน์ไป aggregate ต่อ

แหล่งอ้างอิง: [insert_deduplication_token](https://clickhouse.com/docs/operations/settings/settings#insert_deduplication_token), [ReplacingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/replacingmergetree)

---

## 4. Streaming, Kafka Engine & CDC · ภาพรวม 5 นาที (14:00–14:05)

**ข้อความบนสไลด์:**
> **Kafka Engine ≠ ตารางเก็บข้อมูล** และ **ไม่ใช่ Exactly-Once โดยตัวมันเอง!**
> 1. `Kafka` engine ทำหน้าที่เป็น Consumer อ่าน stream แล้วส่งต่อผ่าน **Materialized View (MV)** ไปลง `MergeTree` ปลายทาง
> 2. **Gotcha ใหญ่:** ถ้า consumer crash หลังเขียนเข้า `MergeTree` แต่ก่อน commit offset → พอเริ่มใหม่จะอ่านซ้ำ (**at-least-once**) และ MV ไม่ได้ช่วย dedupe ให้!
> 3. **2 ค่าที่ต้องเปิดบน Production (เมื่อใช้ Kafka Engine):**
>    - `kafka_handle_error_mode = 'dead_letter_queue'` — กัน message เสีย (poison pill) 1 อันทำให้ consumer ค้างทั้ง topic
>    - `fsync_after_insert = 1` — กันข้อมูลหายหลัง commit offset ไปแล้ว
> 4. **ทางเลือก Production:** ClickHouse Kafka Connect Sink, Vector, Benthos (คุม retry/DLQ/monitoring แยกจาก ClickHouse node ได้สะดวกกว่า)
> 5. **CDC (Change Data Capture):** ซิงก์ข้อมูลจาก Postgres/MySQL ผ่าน Debezium หรือ PeerDB ลง `ReplacingMergeTree(ver, is_deleted)` เพื่อรองรับทั้ง Insert/Update/Delete
> 6. **Backfill:** โหลดย้อนหลังด้วย `INSERT INTO ... SELECT` จาก raw table โดยออกแบบให้ idempotent (รันซ้ำได้ไม่พัง เช่น แยก partition แล้ว replace หรือใช้ `ReplacingMergeTree`)

*(หมายเหตุสำหรับผู้สอน: ส่วน hands-on streaming / Materialized View pipeline จะไปลงมือทำเต็มรูปแบบใน Day 2 — วันนี้โฟกัสให้ผู้เรียนเข้าใจกลไก batch, `async_insert` และ dedupe ให้แม่นก่อน)*

แหล่งอ้างอิง: [Kafka Table Engine](https://clickhouse.com/docs/engines/table-engines/integrations/kafka), [ClickHouse Kafka Connect Sink](https://clickhouse.com/docs/integrations/kafka/clickhouse-kafka-connect-sink)

---

## 5. Lab 3 · Batch, `async_insert` และ Dedupe บน `shopflow.orders` (14:05–14:30)

ไฟล์แล็บ: `labs/03-ingestion/starter.sql` · เฉลย: `labs/03-ingestion/solution.sql` · ตรวจผล: `labs/03-ingestion/checkpoint.sql`  
*(ผู้สอนสามารถรันทั้งชุดได้ด้วย `make lab3` — หมายเหตุ: ใน `starter.sql` ระบุชื่อตัวอย่างในคอมเมนต์ว่า `orders_ingest` แต่เฉลยและ checkpoint ใช้ชื่อ `shopflow.orders` ให้แจ้งผู้เรียนใช้ `shopflow.orders` ให้ตรงกัน)*

### ขั้นที่ 1: สร้างตาราง `ReplacingMergeTree(version)` และโหลด Batch + `async_insert`
อ้างอิงจาก `labs/03-ingestion/solution.sql`:

```sql
DROP TABLE IF EXISTS shopflow.orders;
CREATE TABLE shopflow.orders
(
    order_id   UInt64,
    user_id    UInt32,
    product_id UInt32,
    amount     Decimal(10, 2),
    status     LowCardinality(String),
    version    UInt32
)
ENGINE = ReplacingMergeTree(version)
ORDER BY order_id;

-- 1) Batch insert คำสั่งซื้อจาก ShopFlow (50,000 แถว, status = 'paid', version = 1)
INSERT INTO shopflow.orders
SELECT
    cityHash64(user_id, product_id, event_time) AS order_id,
    user_id,
    product_id,
    amount,
    'paid' AS status,
    1 AS version
FROM shopflow.gen_events
WHERE event_type = 'purchase'
LIMIT 50000;

-- 2) ทดลอง async_insert (server buffer รวมให้เอง เหมาะกับยิงทีละน้อยถี่ๆ)
INSERT INTO shopflow.orders
SETTINGS async_insert = 1, wait_for_async_insert = 1
VALUES (9990001, 101, 501, 250.00, 'paid', 1);

INSERT INTO shopflow.orders
SETTINGS async_insert = 1, wait_for_async_insert = 1
VALUES (9990002, 102, 502, 490.00, 'paid', 1);
```

### ขั้นที่ 2: จำลองการส่งซ้ำ / อัปเดตสถานะเป็น `version = 2` (At-Least-Once)
```sql
-- 3) จำลอง order ที่ถูก refund (~5% ของทั้งหมด) โดย insert order_id เดิมพร้อม version = 2
INSERT INTO shopflow.orders
SELECT order_id, user_id, product_id, amount, 'refunded', 2
FROM shopflow.orders
WHERE user_id % 20 = 1;
```

### ขั้นที่ 3: เปรียบเทียบ `SELECT` ปกติ vs `FINAL` vs `argMax`
```sql
-- 4) เทียบก่อน dedupe (ยังมีทั้ง version 1 และ 2) vs หลัง dedupe ด้วย FINAL
SELECT *
FROM (
    SELECT 'without_final' AS mode, status, count() AS cnt FROM shopflow.orders GROUP BY status
    UNION ALL
    SELECT 'with_final' AS mode, status, count() AS cnt FROM shopflow.orders FINAL GROUP BY status
)
ORDER BY mode, status;

-- 5) ทางเลือกที่ไม่ใช้ FINAL: ใช้ argMax(status, version)
SELECT latest_status, count() AS cnt
FROM (
    SELECT order_id, argMax(status, version) AS latest_status
    FROM shopflow.orders
    GROUP BY order_id
)
GROUP BY latest_status
ORDER BY latest_status;
```

### ผลลัพธ์ที่ยืนยันแล้วบน ClickHouse `26.8.49.6`

เมื่อรัน `labs/03-ingestion/checkpoint.sql`:
- **จำนวนแถวดิบ vs จำนวน Order จริง:**
  - `raw_rows` = **`52,532`** (50,000 batch + 2 async_insert + 2,530 แถว version 2 ที่ยังรอ merge)
  - `unique_orders` (`uniqExact(order_id)`) = **`50,002`**

| โหมดการอ่าน | `paid` | `refunded` | รวมทั้งหมด | ข้อสังเกตสำหรับผู้สอน |
|---|---:|---:|---:|---|
| `without_final` (อ่านตรง) | `50,002` | `2,530` | **`52,532`** | **ยอดผิด!** นับ order ที่ refund ซ้ำทั้งใน `paid` (v1) และ `refunded` (v2) |
| `with_final` (`SELECT ... FINAL`) | **`47,472`** | **`2,530`** | **`50,002`** | ถูกต้อง — เก็บเฉพาะ `version` สูงสุดของแต่ละ `order_id` |
| `argMax(status, version)` | **`47,472`** | **`2,530`** | **`50,002`** | ได้ตัวเลขตรงกับ `FINAL` เป๊ะ และไม่ต้องพึ่ง merge-on-read ของทั้งแถว |

**Troubleshooting ระหว่างทำ Lab 3:**
- *รันแล้ว `raw_rows` เท่ากับ `50,002` (ไม่เห็น `52,532`):* Background merge อาจเพิ่งรันรวม part เสร็จพอดี ให้ลอง insert `version = 3` ซ้ำอีกรอบ หรืออธิบายให้ผู้เรียนเห็นว่านี่แหละคือธรรมชาติของ eventual deduplication — เราไม่สามารถคาดเดาได้ว่า merge จะเกิดเมื่อไหร่ จึงห้ามละ `FINAL` / `argMax` บน query ที่ต้องการความแม่นยำ!

---

## 6. Debrief, Misconceptions และ Checkpoint (14:22–14:30)

### 6.1 ความเข้าใจผิดที่พบบ่อย (Misconceptions)
- **เข้าใจผิด:** *"ใช้ Kafka Engine แล้วจะได้ exactly-once อัตโนมัติ"*  
  **ความจริง:** ไม่จริง Kafka + ClickHouse เป็น **at-least-once** เสมอ ต้องออกแบบตารางปลายทางหรือ query ให้รองรับ duplicate (เช่น `ReplacingMergeTree` หรือ `insert_deduplication_token`)
- **เข้าใจผิด:** *"ยิง `INSERT` ถี่ ๆ ทีละแถวจะทำให้ระบบเป็น Real-time มากขึ้น"*  
  **ความจริง:** ยิงถี่เกินไปทำให้เกิด part explosion และ merge backlog จนระบบช้าลงทั้ง cluster; ถ้าอยากได้ freshness ระดับวินาที ให้ batch ทุก ~1 วินาที หรือใช้ `async_insert = 1`
- **เข้าใจผิด:** *"ใช้ `ReplacingMergeTree` แล้ว `SELECT` ปกติจะไม่เห็นข้อมูลซ้ำ"*  
  **ความจริง:** `ReplacingMergeTree` ลบซ้ำตอน background merge เท่านั้น ถ้าไม่ใส่ `FINAL` หรือใช้ `argMax` จะยังเห็นแถวซ้ำ (`52,532` vs `50,002` ใน Lab 3)
- **เข้าใจผิด:** *"Materialized View ช่วย dedupe ข้อมูลซ้ำให้ก่อนลงตาราง"*  
  **ความจริง:** MV ทำหน้าที่แค่ transform/aggregate ตาม block ที่ไหลผ่าน ไม่ได้เช็กซ้ำย้อนหลังข้าม block

### 6.2 Checkpoint · หลักฐานที่ให้แต่ละคู่ส่ง
รัน `labs/03-ingestion/checkpoint.sql` แล้วตอบคำถาม 2 ข้อ:
1. อธิบายว่าทำไม `count()` ได้ **`52,532`** แถว แต่ `uniqExact(order_id)` ได้ **`50,002`** แถว และเมื่อใส่ `FINAL` ยอด `paid` (`47,472`) + `refunded` (`2,530`) จึงกลับมาตรงกับ `50,002`
2. ใน pipeline ที่รับข้อมูลแบบ at-least-once ข้อมูลซ้ำเกิดขึ้นที่ขั้นตอนไหนได้บ้าง และเราจะเลือกใช้ `insert_deduplication_token` vs `ReplacingMergeTree(version)` ในสถานการณ์ที่ต่างกันอย่างไร?

**คำถามส่งต่อ M04:**  
> *"ตอนนี้เรามีข้อมูลทั้ง `events_v2` (2 ล้านแถว) และ `orders` พร้อมใช้งานแล้ว — แต่จำ Q2 ใน Lab 2 (`WHERE user_id = 12345`) ที่ยังต้องอ่านกว่า 1 ล้านแถวได้ไหม? ใน M04 เราจะมาเรียนเครื่องมือเร่ง query อย่าง Data Skipping Indexes, Projections และการเขียน SQL Analytics ให้เร็วระดับมิลลิวินาทีกันครับ"*

---

## รวมลิงก์อ้างอิง (ClickHouse Official Documentation)
- [Bulk inserts](https://clickhouse.com/docs/concepts/features/operations/insert/bulkinserts) · [Asynchronous inserts](https://clickhouse.com/docs/concepts/features/operations/insert/asyncinserts)
- [Input and output formats](https://clickhouse.com/docs/interfaces/formats) · [Table functions: file / s3 / url](https://clickhouse.com/docs/sql-reference/table-functions)
- [ReplacingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/replacingmergetree) · [argMax aggregate function](https://clickhouse.com/docs/sql-reference/aggregate-functions/reference/argmax)
- [Settings: insert_deduplication_token](https://clickhouse.com/docs/operations/settings/settings#insert_deduplication_token)
- [Kafka table engine](https://clickhouse.com/docs/engines/table-engines/integrations/kafka) · [ClickHouse Kafka Connect Sink](https://clickhouse.com/docs/integrations/kafka/clickhouse-kafka-connect-sink)

ถัดไป: M04 · Query Optimization & SQL for Analytics
