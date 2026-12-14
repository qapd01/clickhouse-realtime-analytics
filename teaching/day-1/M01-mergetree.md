# M01 · MergeTree, Parts และ Sparse Primary Index

**Day 1 · 09:45–10:35 (บรรยาย + เดโม 50 นาที) · พัก 15 นาที · 10:50–11:35 (Lab 1 45 นาที)**  
**สภาพแวดล้อม Lab:** ClickHouse `26.8` (LTS) บน Docker Compose (`make up-1`)  
เอกสารชุดนี้ครอบคลุมโครงสร้างภายในของ `MergeTree` บนดิสก์ (Part Naming, Wide/Compact), การทำงานของ Adaptive Granularity & Sparse Primary Index, Background Merge, ปัญหา Part Explosion และ Lab 1 พร้อมเอกสารอ้างอิงทางการ *(หมายเหตุ: Compression Codecs ย้ายไปสอนที่เดียวใน M02)*

---

## เป้าหมายการเรียนรู้ (Learning Objectives)

เมื่อจบ M01 ผู้เรียนจะสามารถ:
1. อธิบายวงจรชีวิตของข้อมูลใน `MergeTree` ตั้งแต่ `INSERT` → **Part** → **Background Merge** และแยกความแตกต่างระหว่าง **Partition**, **Part** และ **Granule** ได้
2. ถอดความหมายชื่อ Part และอธิบายความต่างของ **Wide vs Compact Part** รวมถึงหน้าที่ของ `primary.idx` กับ `.mrk`/`.mrk2`/`.mrk3` ได้
3. อ่านจำนวน part, สถานะ `active`, `level` และขนาดข้อมูลจาก `system.parts` และ `system.merges` ได้
4. ใช้ `EXPLAIN indexes = 1` เพื่อตรวจสอบว่า query ใช้ Sparse Primary Index (`binary search` หรือ `generic exclusion search`) และข้าม granule ได้หรือไม่
5. ทำนายจำนวน part ที่เกิดจากการเขียนแบบทีละแถวเทียบกับแบบ batch ได้ก่อนรันจริง และอธิบายวิธีแก้ปัญหา `Too many parts`

---

## ตารางคุมเวลา (Run-of-Show)

| เวลา | ช่วง | กิจกรรมและจุดเน้น |
|---|---|---|
| 09:45–10:00 | **1. Part & Storage Layout** | `INSERT` → immutable part, ถอดรหัสชื่อ Part, Wide vs Compact Part *(Packed Storage เป็น Optional 1 สไลด์)* |
| 10:00–10:15 | **2. Adaptive Granularity & Sparse Index** | `index_granularity = 8192` & `index_granularity_bytes = 10 MiB`, ตัวอย่างบนกระดาน, `.mrk` / `.mrk2` / `.mrk3` |
| 10:15–10:25 | **3. Live Demo (`EXPLAIN`)** | รัน `demo_events` เทียบ query ที่ใช้ vs ไม่ใช้ sorting key (`binary search` vs `generic exclusion`) |
| 10:25–10:35 | **4. Background Merge & Part Explosion** | Snapshot isolation, `parts_to_delay_insert` / `parts_to_throw_insert` *(Vertical Merge เป็น Optional)* |
| 10:35–10:50 | **พักเบรก (15 นาที)** | ผู้สอนเตรียมหน้าต่าง terminal สำหรับ `system.merges` (และช่วยผู้เรียนที่ Docker ยังติดขัด) |
| 10:50–11:00 | **5. Lab 1 · Setup & Prediction** | รัน `make setup` เตรียม `shopflow.gen_events`, เปิด `labs/01-anatomy/starter.sql`, หยุด merge ชั่วคราว และให้ผู้เรียนกรอกผลทำนายก่อนรัน |
| 11:00–11:20 | **6. Lab 1 · Execution & `EXPLAIN`** | รัน 5×1 insert (`events_tiny`) vs 1×1,000,000 batch (`events_v1`), ตรวจ `system.parts`, เปิด merge กลับ และรัน `EXPLAIN indexes = 1` |
| 11:20–11:35 | **7. Debrief + Checkpoint** | ตรวจ `labs/01-anatomy/checkpoint.sql`, สรุปทางแก้ (Batching vs `async_insert`), ล้างความเข้าใจผิด และส่งต่อ M02 |

> **แผนสำรองหากเวลาขาด:** ข้ามส่วน Optional (`Packed Storage`, `Vertical Merge`) และย่อ `generic exclusion search` เหลือ 1 ภาพ; ส่วนช่วง Lab 1 **ห้ามตัด** ขั้นตอนให้ผู้เรียนทายผลและเทียบ `active_parts` + `part_type` (`events_tiny` 5 Compact parts vs `events_v1` 1 Wide part)

---

## 1. กายวิภาคของ MergeTree บนดิสก์ (09:45–10:00)

### 1.1 ลำดับชั้น: Table → Partition → Part → Granule
```mermaid
flowchart TD
    T["Table: events (MergeTree)"] --> P1["Partition 202601"]
    T --> P2["Partition 202602"]
    P1 --> PA["Part 202601_1_1_0 (immutable)"]
    P1 --> PB["Part 202601_2_2_0 (immutable)"]
    P2 --> PC["Part 202602_3_3_0 (immutable)"]
    PA --> G1["Granule 0 (≤ 8,192 rows / 10 MiB)"]
    PA --> G2["Granule 1 (≤ 8,192 rows / 10 MiB)"]
```

- **Partition:** หน่วยแบ่งข้อมูลเชิงตรรกะ (Logical) มักแบ่งตามเดือนหรือวัน (`PARTITION BY toYYYYMM(event_time)`) ใช้เพื่อการจัดการข้อมูล เช่น `DROP PARTITION` หรือ TTL — **Part จากคนละ Partition จะไม่มีวัน Merge รวมกัน**
- **Part:** หน่วยจัดเก็บทางกายภาพ (Physical) ที่เกิดจาก `INSERT` ทุก part เป็น **Immutable** (เขียนแล้วไม่แก้ไขทับ) และข้อมูลภายในถูกจัดเรียงตาม `ORDER BY` ก่อนบันทึกลงดิสก์
- **ถอดรหัสชื่อ Part** (เห็นในคอลัมน์ `name` ของ `system.parts`): เช่น `202601_1_9_2_11`
  - `202601` = Partition ID (จาก `PARTITION BY`)
  - `1` และ `9` = `min_block_number` และ `max_block_number` ที่ถูกรวมอยู่ใน Part นี้
  - `2` = Merge `level` (Part ที่เพิ่ง `INSERT` ใหม่คือ `0` และเพิ่มขึ้นเมื่อถูก merge)
  - `11` = Mutation version (มีต่อท้ายเฉพาะเมื่อ Part ผ่านการทำ Mutation)

### 1.2 โครงสร้างไฟล์ใน Part: Wide vs Compact *(และ Optional: Full vs Packed)*
ClickHouse แยกโครงสร้างไฟล์ภายใน Part ออกเป็น **Part Type** (เนื้อหาหลัก) และ **Storage Format** *(Optional สำหรับอ่านเพิ่มเติม)*:

| แกนการจัดเก็บ | รูปแบบ | กลไกและเกณฑ์การทำงาน | ความเหมาะสมและข้อควรระวัง |
|---|---|---|---|
| **Part Type** *(เนื้อหาหลัก)* | **Wide Part** | แยกไฟล์ `<col>.bin` และ `<col>.mrk2` รายคอลัมน์ | เหมาะกับ Part ใหญ่และคิวรีที่อ่านเฉพาะบางคอลัมน์ (Column Pruning เต็มที่) |
| | **Compact Part** | รวมทุกคอลัมน์ใน `data.bin` + `data.mrk3` ไฟล์เดียว (ใช้เมื่อขนาดไบต์ **หรือ** จำนวนแถว น้อยกว่า `min_bytes_for_wide_part` / `min_rows_for_wide_part`) | ลด inode / file descriptor overhead สำหรับ Part เล็ก; แต่ `system.parts_columns` จะไม่แยกขนาดรายคอลัมน์ |
| **Storage Format** *(Optional / Reading)* | **Full Storage** | เก็บแต่ละไฟล์ของ Part แยกเป็นไฟล์อิสระ (ค่าเริ่มต้น) | เหมาะกับ Local Disk |
| | **Packed Storage** *(Opt-in, v25.10+)* | มัดรวมไฟล์ส่วนใหญ่ของ Part เป็นไฟล์ Archive เดียวเมื่อเข้าเงื่อนไข `min_bytes/rows/level_for_full_part_storage` (ค่าเริ่มต้นเป็น `0` = ปิด) | เหมาะกับ Object Storage (S3) เพื่อลด S3 PUT/GET **ข้อควรระวัง:** เปิดใช้แล้ว **Downgrade** กลับรุ่นเก่าไม่ได้ |

```text
[ตัวอย่างโครงสร้างไฟล์ใน Wide + Full Part]
202601_1_9_2/
├── event_time.bin          # ข้อมูลคอลัมน์ event_time (บีบอัดเป็น blocks)
├── event_time.mrk2         # ตัวชี้ตำแหน่ง granule → byte offset ใน .bin
├── tenant_id.bin / .mrk2
├── primary.idx             # Sparse Primary Index (โหลดเข้า RAM)
├── count.txt               # จำนวนแถวใน part นี้ (ทำให้ SELECT count() เร็วมาก)
├── minmax_event_time.idx   # ค่า min/max ของ partition key (ใช้ข้ามทั้ง part)
├── columns.txt             # รายชื่อและชนิดคอลัมน์
└── checksums.txt           # ตรวจความถูกต้องของไฟล์
```

*(หมายเหตุ: รายละเอียด Compression Codecs เช่น `LZ4`, `ZSTD`, `DoubleDelta`, `Gorilla`/`ALP`, `T64` สอนรวมที่เดียวใน **M02** เพื่อไม่ให้เนื้อหาช่วงเช้าซ้ำซ้อน)*

แหล่งอ้างอิง: [Table parts](https://clickhouse.com/docs/concepts/core-concepts/parts), [Understanding part types and storage formats](https://clickhouse.com/docs/resources/support-center/knowledge-base/data-management/understanding-part-types-and-storage-formats), [Table partitions](https://clickhouse.com/docs/concepts/core-concepts/partitions)

---

## 2. Adaptive Granularity และ Sparse Primary Index (10:00–10:15)

### 2.1 Granule และ Adaptive Index Granularity
- **Granule** คือหน่วยย่อยที่สุดที่ ClickHouse อ่านจากดิสก์เพื่อประมวลผล
- ค่าเริ่มต้นคือ `index_granularity = 8192` แถว ทำงานร่วมกับ **Adaptive Index Granularity** (`index_granularity_bytes = 10485760` หรือ 10 MiB) — ระบบจะตัดจบ 1 Granule เมื่อสะสมครบ **8,192 แถว** หรือเมื่อขนาดข้อมูลรวมแตะ **10 MiB** อย่างใดอย่างหนึ่งถึงก่อน เพื่อไม่ให้ตารางที่มีแถวกว้างมาก ๆ (เช่น JSON/String ยาว) กิน RAM พุ่งตอนอ่าน
- **นามสกุลไฟล์ Mark** *(บน ClickHouse `26.8` เปิดบีบอัด mark เป็นค่าเริ่มต้น `compress_marks = 1` จึงมีตัว `c` นำหน้าเป็น `.cmrk*`)*:
  - `.mrk` / `.cmrk` = Wide Part ที่ปิด Adaptive Granularity (`index_granularity_bytes = 0`)
  - **`.mrk2` / `*.cmrk2`** = **Wide Part** ที่เปิด Adaptive Granularity (แยกไฟล์รายคอลัมน์ เก็บจำนวนแถวต่อ granule เพิ่ม)
  - **`.mrk3` / `.cmrk3` / `data.cmrk4`** = **Compact Part** (รวม mark ทุกคอลัมน์ไว้ไฟล์เดียว — บน ClickHouse `26.8` จะเห็นเป็น `data.cmrk4` ส่วนรุ่นเก่ากว่าจะเป็น `.mrk3` / `.cmrk3`)

### 2.2 ทำไมต้องเป็น Sparse Primary Index?
B-tree เก็บ pointer ชี้ไปที่ *ทุกแถว* ซึ่งใหญ่เกินกว่าจะอยู่ใน RAM เมื่อข้อมูลมีหลักหมื่นล้านแถว ClickHouse จึงเก็บค่า `PRIMARY KEY` **เฉพาะแถวแรกของแต่ละ Granule** (เช่น 81.92 ล้านแถว ÷ 8,192 = แค่ 10,000 entries ใน `primary.idx`) ทำให้โหลดเข้า RAM ได้ทั้งหมด

> **ข้อควรจำ:** ถ้าไม่ได้ระบุ `PRIMARY KEY` แยก ClickHouse จะใช้ `ORDER BY` เป็น `PRIMARY KEY` ให้อัตโนมัติ และ **Primary Key ใน ClickHouse ไม่บังคับ Unique** (ค่าซ้ำกันได้)

### 2.3 ตัวอย่างบนกระดาน: ทำไมค่าซ้ำถึงอ่านเกิน 1 Granule?
สมมติ `index_granularity = 3` และเรียงข้อมูลตาม `key`:
```text
Granule 0: [1, 1, 2]   → primary.idx[0] = 1
Granule 1: [2, 3, 3]   → primary.idx[1] = 2
Granule 2: [4, 4, 5]   → primary.idx[2] = 4
```
**ถามผู้เรียน:** *"ถ้าสั่ง `SELECT ... WHERE key = 2` ClickHouse ต้องอ่าน Granule ไหนบ้าง?"*  
**เฉลย:** ต้องอ่าน **ทั้ง Granule 0 และ Granule 1** เพราะค่า `2` อาจหลงเหลืออยู่ท้าย Granule 0 และอยู่ที่ต้น Granule 1 แต่ตัด Granule 2 ทิ้งได้ทันทีเพราะเริ่มที่ `4`

### 2.4 เส้นทางการอ่านข้อมูลเมื่อ Query วิ่งจริง
1. **MinMax Partition Pruning:** ตัด Partition/Part ที่ไม่เกี่ยวทิ้งก่อนผ่าน `minmax_*.idx`
2. **Primary Index Lookup (`primary.idx` ใน RAM):**
   - กรอง **คอลัมน์แรก** ของ `ORDER BY` (เช่น `tenant_id = 2`) → ค่าเรียงทั่วทั้ง part → ใช้ **Binary Search** ($O(\log N)$)
   - กรอง **คอลัมน์ถัดไป** (เช่น `event_time` โดยไม่ระบุ `tenant_id`) → ค่าเรียงเฉพาะภายในแต่ละ `tenant_id` → ใช้ **Generic Exclusion Search** (ความเร็วขึ้นกับ cardinality ของคอลัมน์หน้า)
   - กรองคอลัมน์ที่ **ไม่อยู่ใน `ORDER BY`** → ใช้ primary index ไม่ได้ (Full Scan)
3. **Mark Lookup (`.mrk2` / `.mrk3`):** แปลงหมายเลข granule เป็น `(offset ของ compressed block ใน .bin, offset ของ granule หลังแตกไฟล์)`
4. **Decompress & Filter:** แตกไฟล์เฉพาะ compressed block ที่จำเป็นแล้วกรองแถวตาม `WHERE`

แหล่งอ้างอิง: [Primary indexes](https://clickhouse.com/docs/concepts/core-concepts/primary-indexes), [A practical introduction to primary indexes](https://clickhouse.com/docs/guides/clickhouse/data-modelling/sparse-primary-indexes), [MergeTree table engine](https://clickhouse.com/docs/reference/engines/table-engines/mergetree-family/mergetree)

---

## 3. Live Demo · `EXPLAIN indexes = 1` บน ClickHouse 26.8 (10:15–10:25)

รันจากรากโปรเจกต์ใน Bash หลัง `make up-1` (เก็บ terminal นี้ไว้ใช้ต่อใน Lab 1 ด้วย)

```bash
ch() {
  docker compose -f compose/single-node.yml exec -T clickhouse clickhouse-client "$@"
}

LAB_DB="day1_$(date +%s)_$$"
ch --query "CREATE DATABASE $LAB_DB"

ch_lab() {
  ch --database "$LAB_DB" "$@"
}
```

สร้างตาราง `demo_events` (`index_granularity = 1024`) แล้วรัน `EXPLAIN indexes = 1` เปรียบเทียบ 3 รูปแบบ (ใส่ `SETTINGS use_query_condition_cache = 0, use_skip_indexes_on_data_read = 0` ตามเอกสาร ClickHouse สำหรับรุ่น 25.9+ / 26.8 เพื่อให้เห็นการตัด granule จาก Primary Index ดิบโดยไม่ติด cache):

```bash
ch_lab --multiquery <<'SQL'
CREATE TABLE demo_events (
    event_time DateTime('UTC'),
    tenant_id UInt16,
    event_id UInt64,
    payload String
)
ENGINE = MergeTree
PARTITION BY toYYYYMM(event_time)
ORDER BY (tenant_id, event_time, event_id)
SETTINGS index_granularity = 1024;

SET async_insert = 0;

INSERT INTO demo_events
SELECT
    toDateTime('2026-01-15 00:00:00', 'UTC') + toUInt32(number % 86400),
    toUInt16(number % 20),
    number,
    concat('event-', toString(number))
FROM numbers(100000);

SELECT name, partition, part_type, rows, marks
FROM system.parts
WHERE database = currentDatabase() AND table = 'demo_events' AND active;

-- กรณี 1: กรองคอลัมน์ที่ไม่อยู่ใน ORDER BY (Full Scan)
EXPLAIN indexes = 1
SELECT count() FROM demo_events WHERE payload = 'event-42'
SETTINGS use_query_condition_cache = 0, use_skip_indexes_on_data_read = 0;

-- กรณี 2: กรองคอลัมน์แรกของ ORDER BY (Binary Search)
EXPLAIN indexes = 1
SELECT count() FROM demo_events WHERE tenant_id = 2 AND payload = 'event-42'
SETTINGS use_query_condition_cache = 0, use_skip_indexes_on_data_read = 0;

-- กรณี 3: กรองคอลัมน์ที่สองของ ORDER BY โดยไม่ระบุ tenant_id (Generic Exclusion Search)
EXPLAIN indexes = 1
SELECT count() FROM demo_events
WHERE event_time BETWEEN '2026-01-15 00:00:00' AND '2026-01-15 00:01:00'
SETTINGS use_query_condition_cache = 0, use_skip_indexes_on_data_read = 0;
SQL
```

**จุดที่ผู้สอนต้องชี้บนจอให้ผู้เรียนอ่าน:**
1. กรณี 1: อ่านทุก granule (เช่น `98/98`) ไม่มีการตัดข้ามด้วย PrimaryKey
2. กรณี 2: แสดง `PrimaryKey`, `Search Algorithm: binary search` และ `Granules` ลดเหลือเฉพาะช่วงของ `tenant_id = 2` (~1/20 ของทั้งหมด)
3. กรณี 3: แสดง `Search Algorithm: generic exclusion search` — ชี้ให้เห็นว่า ClickHouse ยังช่วยตัด granule ได้บ้างแต่ต้องไล่ตรวจช่วงภายในแต่ละ `tenant_id`

แหล่งอ้างอิง: [EXPLAIN statement](https://clickhouse.com/docs/reference/statements/explain), [Primary indexes](https://clickhouse.com/docs/concepts/core-concepts/primary-indexes)

---

## 4. Background Merge และปัญหา Part Explosion (10:25–10:35)

### 4.1 วงจรการ Merge *(และ Optional: Horizontal vs Vertical Merge)*
```mermaid
sequenceDiagram
    participant App
    participant Part1 as Part 1 (active=1)
    participant Part2 as Part 2 (active=1)
    participant Merge as Background Merge
    participant Part3 as Part 1_2 (active=1)

    App->>Part1: INSERT batch 1 (พร้อมอ่านทันที)
    App->>Part2: INSERT batch 2 (พร้อมอ่านทันที)
    Note over Part1,Part2: SELECT อ่าน Snapshot ของ active parts ทั้งคู่
    Part1->>Merge: Scheduler เลือกรวม (ภายใน Partition เดียวกัน)
    Part2->>Merge: Scheduler เลือกรวม
    Merge->>Part3: เขียน Part ใหม่ (level เพิ่มขึ้น)
    Note over Part1,Part2: เปลี่ยนเป็น active=0 รอ GC ลบ
```

- **ไม่ใช่ Merge-on-Read:** `INSERT` เสร็จปุ๊บ `SELECT` เห็นข้อมูลทันทีโดยอ่านจาก **Snapshot ของ `active = 1` parts** การ merge เบื้องหลังจึงไม่บล็อกการอ่าน
- *(Optional / Reading)* **Horizontal vs Vertical Merge:** ปกติ Horizontal โหลดทุกคอลัมน์พร้อมกัน ส่วน **Vertical Merge** (`enable_vertical_merge_algorithm = 1`, ทำงานเมื่อ >= `131072` แถว) รวมคอลัมน์ Primary Key ก่อนแล้วค่อยไล่ทีละคอลัมน์เพื่อลด Peak RAM บนตารางที่มีหลายร้อยคอลัมน์

### 4.2 Part Explosion & Guardrails (เมื่อเขียนเล็กถี่เกินไป)
ถ้าแอปยิง `INSERT` ทีละ 1 แถวต่อเนื่อง Background Merge จะรวมไม่ทัน ClickHouse จึงมีกลไกป้องกัน 3 ชั้น (ระดับตารางใน `MergeTree`):
1. **`parts_to_delay_insert = 1000`** (ต่อ partition): เกิน 1,000 parts → หน่วงเวลาขา insert เพื่อให้ merge ไล่ตามทัน
2. **`parts_to_throw_insert = 3000`** (ต่อ partition): เกิน 3,000 parts → **Reject ทันที** ด้วย `Too many parts`
3. **`max_avg_part_size_for_too_many_parts = 1073741824` (1 GiB)**: เงื่อนไขหน่วง/ปฏิเสธทำงานเฉพาะเมื่อขนาดเฉลี่ยของ part ใน partition นั้นเล็กกว่า 1 GiB

> **ห้ามแก้ปัญหา `Too many parts` ด้วยการขยาย `parts_to_throw_insert` เป็นวิธีแรก หรือสั่ง `OPTIMIZE TABLE`** — ต้องแก้ที่ต้นเหตุ (Batching หรือ `async_insert`)

แหล่งอ้างอิง: [Part merges](https://clickhouse.com/docs/concepts/core-concepts/merges), [Vertical merge settings](https://clickhouse.com/docs/reference/settings/merge-tree-settings/vertical-merge), [MergeTree settings](https://clickhouse.com/docs/reference/settings/merge-tree-settings), [system.part_log](https://clickhouse.com/docs/reference/system-tables/part_log)

---

## 5. Lab 1 · MergeTree, Parts & Part Explosion บน ShopFlow (10:50–11:35)

ไฟล์แล็บ: `labs/01-anatomy/starter.sql` · เฉลย: `labs/01-anatomy/solution.sql` · ตรวจผล: `labs/01-anatomy/checkpoint.sql`  
ก่อนเริ่มแล็บ ให้รัน `make setup` จากรากโปรเจกต์เพื่อสร้างฐานข้อมูล `shopflow` และ view จำลองข้อมูล `shopflow.gen_events` (ผู้สอนสามารถรันทั้งชุดได้ด้วย `make lab1` เพื่อตรวจผลล่วงหน้า)

### ขั้นที่ 1: ทำนายผลก่อนรัน (Prediction Sheet)
ให้ผู้เรียนจับคู่และเขียนคำตอบก่อนรันคำสั่ง:
- `shopflow.events_tiny` (insert ทีละ 1 แถว × 5 ครั้ง ขณะหยุด merge): จะมีกี่ `active_parts`, เป็น `Compact` หรือ `Wide`?
- `shopflow.events_v1` (batch insert 1,000,000 แถว × 1 ครั้ง): จะมีกี่ `active_parts`, เป็น `Compact` หรือ `Wide`?
- เมื่อรัน `EXPLAIN indexes = 1` บน `events_v1` โดยกรอง `event_time` ช่วง 1 วัน (จากข้อมูลทั้งหมด 30 วัน) จะใช้ `Search Algorithm` แบบใด และคาดว่าจะอ่านกี่ granule?

### ขั้นที่ 2: สร้างตาราง หยุด Merge ชั่วคราว และ Insert เทียบกัน
ให้ผู้เรียนเปิด `labs/01-anatomy/starter.sql` แล้วเขียน/รันผ่าน `docker exec -i ch-single clickhouse-client --multiquery` (ตัวอย่างเฉลยจาก `labs/01-anatomy/solution.sql`):

```sql
DROP TABLE IF EXISTS shopflow.events_tiny;
DROP TABLE IF EXISTS shopflow.events_v1;

CREATE TABLE shopflow.events_v1
(
    event_time DateTime,
    user_id    UInt32,
    product_id UInt32,
    event_type String,
    device     String,
    country    String,
    amount     Decimal(10, 2)
)
ENGINE = MergeTree
ORDER BY event_time;

CREATE TABLE shopflow.events_tiny AS shopflow.events_v1;

-- 1) หยุด merge ชั่วคราว แล้วลอง insert ทีละแถว 5 รอบ -> จะเกิด 5 parts
SYSTEM STOP MERGES shopflow.events_tiny;
INSERT INTO shopflow.events_tiny SETTINGS async_insert = 0 SELECT * FROM shopflow.gen_events LIMIT 1;
INSERT INTO shopflow.events_tiny SETTINGS async_insert = 0 SELECT * FROM shopflow.gen_events LIMIT 1;
INSERT INTO shopflow.events_tiny SETTINGS async_insert = 0 SELECT * FROM shopflow.gen_events LIMIT 1;
INSERT INTO shopflow.events_tiny SETTINGS async_insert = 0 SELECT * FROM shopflow.gen_events LIMIT 1;
INSERT INTO shopflow.events_tiny SETTINGS async_insert = 0 SELECT * FROM shopflow.gen_events LIMIT 1;

-- 2) Insert ก้อนใหญ่ 1 ครั้ง (1,000,000 แถว) เข้า events_v1
INSERT INTO shopflow.events_v1
SELECT * FROM shopflow.gen_events LIMIT 1000000;
```

### ขั้นที่ 3: ตรวจผลใน `system.parts` ก่อนเปิด Merge
```sql
SELECT
    table,
    part_type,
    count() AS active_parts,
    sum(rows) AS total_rows,
    formatReadableSize(sum(bytes_on_disk)) AS disk_size
FROM system.parts
WHERE database = 'shopflow' AND table IN ('events_tiny', 'events_v1') AND active
GROUP BY table, part_type
ORDER BY table;
```

**ผลที่ยืนยันแล้วบน ClickHouse `26.8.49.6` (ก่อนเปิด merge):**

| `table` | `part_type` | `active_parts` | `total_rows` | `disk_size` | ข้อสังเกตสำหรับผู้สอน |
|---|---|---:|---:|---:|---|
| `events_tiny` | `Compact` | `5` | `5` | `9.83 KiB` | 5 แถวแต่แตกเป็น 5 parts (~2 KiB/แถว เพราะ metadata ซ้ำซ้อน 5 ชุด) |
| `events_v1` | `Wide` | `1` | `1,000,000` | `18.31 MiB` | 1 ล้านแถวเป็น part เดียว (~19 bytes/แถวหลังบีบอัด) และข้ามเกณฑ์เป็น `Wide` |

**เดโมเสริมบนจอผู้สอน (ส่องไฟล์จริงบนดิสก์ — Compact vs Wide):**
```bash
# ดูโฟลเดอร์ Part และไฟล์ข้างในของ Compact Part (events_tiny)
docker exec ch-single sh -c 'ls -la /var/lib/clickhouse/data/shopflow/events_tiny/all_*'

# ดูไฟล์ข้างในของ Wide Part (events_v1)
docker exec ch-single sh -c 'ls -la /var/lib/clickhouse/data/shopflow/events_v1/all_*'
```
จุดชี้ให้ผู้เรียนดูบน ClickHouse `26.8` (สังเกตว่า ClickHouse บีบอัด index และ mark file ให้เป็นค่าเริ่มต้นด้วย จึงลงท้ายด้วย `.cidx` / `.cmrk*`):
- **`events_tiny` (Compact):** มีไฟล์ข้อมูลรวมก้อนเดียว `data.bin` + `data.cmrk4` และหลังสั่ง `SYSTEM START MERGES` จะเห็นโฟลเดอร์ใหม่ `all_1_5_1` (รวม block 1..5 ที่ merge level 1)
- **`events_v1` (Wide):** แยกไฟล์รายคอลัมน์ชัดเจน เช่น `event_time.bin` + `event_time.cmrk2`, `country.bin` + `country.cmrk2`, `product_id.bin` + `product_id.cmrk2`
- **ไฮไลต์ 2 ไฟล์:** `primary.cidx` ขนาดแค่ **~521 bytes** สำหรับข้อมูล 1,000,000 แถว (พิสูจน์ว่า Sparse Index เล็กมากจนอยู่ใน RAM ได้หมด) และ `count.txt` (7 bytes เก็บเลข `1000000` — เหตุผลที่ `SELECT count()` ตอบได้ทันที)

### ขั้นที่ 4: เปิด Merge กลับ และรัน `EXPLAIN indexes = 1`
```sql
-- เปิด merge กลับ (ในงานจริงปล่อยให้ background merge รวมเอง ไม่ต้องสั่ง OPTIMIZE TABLE)
SYSTEM START MERGES shopflow.events_tiny;

-- 5a) กรองด้วยคอลัมน์ใน ORDER BY (ปิด Query Condition Cache เพื่อดูผลดิบ)
EXPLAIN indexes = 1
SELECT count()
FROM shopflow.events_v1
WHERE event_time >= now() - INTERVAL 10 DAY AND event_time < now() - INTERVAL 9 DAY
SETTINGS use_query_condition_cache = 0;

-- 5b) เทียบกับคอลัมน์ที่ "ไม่อยู่ใน" ORDER BY (ปูทางเข้าสู่ M02)
EXPLAIN indexes = 1
SELECT count()
FROM shopflow.events_v1
WHERE country = 'TH'
SETTINGS use_query_condition_cache = 0;
```

**ผลที่ยืนยันแล้วบน ClickHouse `26.8.49.6`:**
- **5a (`WHERE event_time ...`):** ในส่วน `Indexes:` → `PrimaryKey` จะแสดง:
  - `Search Algorithm: binary search` (เพราะ `event_time` คือคอลัมน์แรกของ `ORDER BY`)
  - `Granules: 5/123` หรือ `6/123` (ตาราง 1 ล้านแถวมีทั้งหมด `123` granules — ≈ 1,000,000 / 8,192 — แต่ query กรอง 1 วันอ่านเพียง **`5–6` granules** ตัดทิ้งกว่า 95%)
- **5b (`WHERE country = 'TH'`):** จะแสดง `Condition: true` และ `Granules: 123/123` (Full Scan 100% เพราะ `country` ไม่อยู่ใน `ORDER BY`) — ใช้เป็นจุดเชื่อมเข้าสู่ **M02** ทันทีว่าทำไมต้องออกแบบ `ORDER BY` ให้ตรงกับเงื่อนไข `WHERE` ที่ใช้งานจริง
- หลังจาก `SYSTEM START MERGES shopflow.events_tiny;` ไม่กี่วินาที ให้ลองรัน `labs/01-anatomy/checkpoint.sql` เพื่อตรวจว่า `events_tiny` ถูกรวมเหลือ `active_parts = 1` ขณะที่ `total_rows` ยังเป็น `5` เท่าเดิม (และ `events_v1` มี `1,000,000` แถว)

**Troubleshooting ระหว่างทำ Lab 1:**
- *ขึ้น error `Table shopflow.gen_events does not exist`:* ลืมรัน `make setup` ก่อนเริ่มแล็บ ให้รัน `make setup` จากรากโปรเจกต์
- *`system.merges` ว่างเปล่าหลัง `SYSTEM START MERGES`:* ข้อมูล 5 แถว merge เสร็จในระดับมิลลิวินาที ให้เช็ก `active_parts` / `max(level)` ใน `system.parts` หรือดูประวัติใน `system.part_log` แทน
- *ลืม `SYSTEM START MERGES`:* ตารางจะไม่ merge จนกว่าจะ start กลับ ย้ำให้ผู้เรียนรันคำสั่ง start ทุกครั้ง

แหล่งอ้างอิง: [SYSTEM STOP/START MERGES](https://clickhouse.com/docs/reference/statements/system#system-stop-merges), [system.parts](https://clickhouse.com/docs/reference/system-tables/parts), [system.merges](https://clickhouse.com/docs/reference/system-tables/merges)

---

## 6. Debrief, Misconceptions และ Checkpoint (11:20–11:35)

### 6.1 Debrief: จาก Part เยอะไปสู่วิธีแก้ใน Production
เมื่อเจอโจทย์ *"แอปส่ง 1 event ต่อ 1 HTTP request"*:
1. **Batch ฝั่ง Client / Ingestion Pipeline:** สะสมใน memory หรือ queue (เช่น Kafka / Vector) แล้ว `INSERT` เป็นชุด (คำแนะนำทางการ: อย่างน้อย 1,000 แถว, เหมาะสมที่สุด 10,000–100,000 แถวต่อชุด, ราว ~1 sync insert/วินาที)
2. **เปิด `async_insert = 1` ฝั่ง ClickHouse:** ให้ server ช่วย buffer คำขอจากหลาย connection แล้ว flush เป็น part เดียว (ใช้คู่ `wait_for_async_insert = 1` เพื่อความปลอดภัยและ backpressure — จะทดลองจริงใน Lab 3)

### 6.2 ความเข้าใจผิดที่พบบ่อย & Q&A
- **เข้าใจผิด:** *"ClickHouse ทำ Merge-on-read เหมือนบางระบบ จึง insert ช้าเวลา merge"* → `INSERT` เขียน part ใหม่ทันทีไม่รอ merge และ `SELECT` อ่านจาก active parts ทันที
- **เข้าใจผิด:** *"ใส่ทุกคอลัมน์ไว้ใน `ORDER BY` จะได้ค้นหาเร็วทุกคอลัมน์"* → index ใหญ่ขึ้น, เรียงตอน insert/merge นานขึ้น และคอลัมน์ท้าย ๆ แทบไม่ช่วยตัด granule (ต่อยอดใน M02)
- **Q: ทำไม `events_tiny` แค่ 5 แถวถึงกินพื้นที่ตั้ง `9.83 KiB` (~2 KiB/แถว) ในขณะที่ `events_v1` 1 ล้านแถวกินแค่ `18.31 MiB` (~19 bytes/แถว)?** → เพราะ `events_tiny` แตกเป็น 5 parts แยกกัน แต่ละ part ต้องเก็บไฟล์ metadata (`columns.txt`, `checksums.txt`, `count.txt`, `primary.idx`, `.mrk3`) ซ้ำซ้อน 5 ชุด และแทบไม่ได้ประโยชน์จากการบีบอัดข้อมูลจำนวนมาก

### 6.3 Checkpoint · หลักฐานที่ให้แต่ละคู่ส่ง
รัน `labs/01-anatomy/checkpoint.sql` พร้อมตอบ 3 ข้อ:
1. แคปผล `active_parts`, `part_type`, `total_rows`, `disk_size` ของ `shopflow.events_tiny` (`5` Compact parts, `9.83 KiB`) เทียบกับ `shopflow.events_v1` (`1` Wide part, `18.31 MiB`) ก่อนเปิด merge พร้อมอธิบายสาเหตุที่ต่างกัน
2. ชี้บรรทัด `Search Algorithm: binary search` และ `Granules: 5/123` ในผล `EXPLAIN indexes = 1` บน `events_v1` และอธิบายว่าทำไมจึงต้องใส่ `SETTINGS use_query_condition_cache = 0`
3. ตอบให้ได้ว่า ClickHouse รวม part ข้าม partition ได้หรือไม่ (ไม่ได้) และเสนอวิธีลดปัญหา `Too many parts` อย่างน้อย 1 วิธี

**คำถามส่งต่อ M02:**  
> *"ตอนนี้ `events_v1` เรียงด้วย `ORDER BY event_time` อย่างเดียว — ถ้า Dashboard จริงของ ShopFlow ถามหา `WHERE event_type = 'purchase' AND event_time ...` บ่อยที่สุด เราควรออกแบบ `ORDER BY`, ชนิดข้อมูล และ `CODEC` ใหม่ยังไงให้ทั้งเล็กลงและอ่าน granule น้อยลง?"*

---

## รวมลิงก์อ้างอิง (ClickHouse Official Documentation)
- [Table parts](https://clickhouse.com/docs/concepts/core-concepts/parts) · [Understanding part types and storage formats (Wide/Compact & Full/Packed)](https://clickhouse.com/docs/resources/support-center/knowledge-base/data-management/understanding-part-types-and-storage-formats)
- [Table partitions](https://clickhouse.com/docs/concepts/core-concepts/partitions) · [Part merges](https://clickhouse.com/docs/concepts/core-concepts/merges)
- [Primary indexes](https://clickhouse.com/docs/concepts/core-concepts/primary-indexes) · [A practical introduction to primary indexes](https://clickhouse.com/docs/guides/clickhouse/data-modelling/sparse-primary-indexes)
- [MergeTree table engine](https://clickhouse.com/docs/reference/engines/table-engines/mergetree-family/mergetree) · [MergeTree settings](https://clickhouse.com/docs/reference/settings/merge-tree-settings) · [Vertical merge settings](https://clickhouse.com/docs/reference/settings/merge-tree-settings/vertical-merge)
- [CODEC reference](https://clickhouse.com/docs/reference/statements/create/table/codec)
- [EXPLAIN statement](https://clickhouse.com/docs/reference/statements/explain) · [SYSTEM STOP / START MERGES](https://clickhouse.com/docs/reference/statements/system#system-stop-merges)
- [System tables: parts](https://clickhouse.com/docs/reference/system-tables/parts) · [merges](https://clickhouse.com/docs/reference/system-tables/merges) · [part_log](https://clickhouse.com/docs/reference/system-tables/part_log)
- [Bulk inserts](https://clickhouse.com/docs/concepts/features/operations/insert/bulkinserts) · [Asynchronous inserts](https://clickhouse.com/docs/concepts/features/operations/insert/asyncinserts)

ถัดไป: [M02 · Data Modeling for Analytics](M02-data-modeling.md)
