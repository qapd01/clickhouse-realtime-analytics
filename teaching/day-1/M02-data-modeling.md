# M02 · Data Modeling for Analytics

**Day 1 · 11:35–12:15 บรรยาย 40 นาที · พักกลางวัน · 13:00–13:40 Lab 2 40 นาที**  
**สภาพแวดล้อม Lab:** ClickHouse `26.8` (LTS) บน Docker Compose (`make up-1` + `make setup`)  
เอกสารชุดนี้จัดทำสำหรับผู้สอนและผู้เรียน ครอบคลุมการออกแบบ Schema ที่ดีสำหรับ ClickHouse ตั้งแต่การเลือก Data Type, `ORDER BY` vs `PARTITION BY`, Compression Codecs, Denormalization ไปจนถึง Lab 2 วัดผลแบบ A/B (`events_v1` vs `events_v2`)

---

## เป้าหมายการเรียนรู้ (Learning Objectives)

เมื่อจบ M02 ผู้เรียนจะสามารถ:
1. เลือกชนิดข้อมูลที่ประหยัดพื้นที่และประมวลผลเร็วได้ถูกต้อง (`UInt8/16/32`, `LowCardinality(String)`, หลีกเลี่ยง `Nullable`, `DateTime`, และรู้จัก `JSON` type ใน `25.3+`)
2. ออกแบบ `ORDER BY` และ `PARTITION BY` ให้เหมาะกับ query pattern หลัก 3 รูปแบบ พร้อมอธิบายเหตุผลด้าน cardinality และการตัด granule ได้
3. เลือกใช้ **Compression Codecs** (`DoubleDelta`, `ZSTD`, `T64`, `ALP`) ให้เหมาะกับชนิดข้อมูลและอธิบายได้ว่าทำไมใส่ codec ผิดคอลัมน์จึงแย่ลง
4. วัดผลเปรียบเทียบ Schema A/B จาก `system.parts`, `system.query_log` และ `EXPLAIN indexes = 1` โดยปิด `use_query_condition_cache = 0` เพื่อให้การ benchmark ยุติธรรม

---

## ตารางคุมเวลา (Run-of-Show)

| เวลา | ช่วง | กิจกรรมและจุดเน้น |
|---|---|---|
| 11:35–11:45 | **1. Data Types & `Nullable` Cost** | เลือกขนาด Integer, `LowCardinality`, ต้นทุน `Nullable`, `DateTime` และ `JSON` type (`25.3+`) |
| 11:45–11:57 | **2. `ORDER BY` vs `PARTITION BY`** | หลักเรียงคีย์ (Equality ก่อน Range, Low → High cardinality), Partition สำหรับ Lifecycle ไม่ใช่ Query Speed + ตระกูล MergeTree เฉพาะทาง |
| 11:57–12:07 | **3. Compression Codecs** | `LZ4` vs `ZSTD`, `DoubleDelta`, `T64`, `Gorilla`/`ALP` พร้อมตารางจับคู่ชนิดข้อมูล |
| 12:07–12:15 | **4. Denormalization & Fair Benchmarking** | Wide Table vs Star Schema, ทำไมเปลี่ยน `ORDER BY` ทีหลังถึงแพง, แนะนำ `use_query_condition_cache = 0` |
| 12:15–13:00 | **พักกลางวัน (45 นาที)** | ผู้สอนรันตรวจ `make lab2` ล่วงหน้าเพื่อเช็กความพร้อมของเครื่อง |
| 13:00–13:25 | **5. Lab 2 · Schema A/B Benchmark** | สร้าง `shopflow.events_v2` เทียบ `events_v1` (2M rows), รัน Q1 & Q2, อ่าน `system.parts`, `system.query_log` และ `EXPLAIN` |
| 13:25–13:40 | **6. Debrief, Misconceptions & Checkpoint** | เฉลยตัวเลขจริง (`36.61 MiB` vs `24.42 MiB`, `90,112` vs `15,194` rows), ตรวจ Checkpoint และส่งต่อ M03 |

> **แผนสำรองหากเวลาขาด:** ตัดรายละเอียด Compression Codecs เฉพาะทาง (`T64`/`ALP`/`ZXC`) เหลือแค่ `DoubleDelta + ZSTD(3)` และ `CoalescingMergeTree` ให้เป็นอ่านเพิ่มเติม แต่ **ห้ามตัด** หลักการเลือก `ORDER BY` vs `PARTITION BY` และ Lab 2 A/B Benchmark

---

## 1. เลือกชนิดข้อมูลให้ถูก (11:35–11:45)

**ข้อความบนสไลด์:**
> **กฎทองของ Columnar Storage:** คอลัมน์ยิ่งแคบและเป็นระเบียบ → อ่านจากดิสก์น้อยลง + ใส่ใน CPU L1/L2 cache ได้มากขึ้น + บีบอัดได้แน่นขึ้น
> - ใช้ `UInt8` / `UInt16` / `UInt32` แทนการเหมา `Int64` ทุกคอลัมน์
> - ใช้ `LowCardinality(String)` สำหรับคอลัมน์ที่มีค่าซ้ำเยอะ (< ~10,000 ค่าที่ไม่ซ้ำ เช่น `event_type`, `device`, `country`)
> - หลีกเลี่ยง `Nullable(...)` ถ้าใช้ค่า default (`0`, `''`) แทนได้
> - เก็บเวลาเป็น `DateTime` / `DateTime64` ไม่ใช่ `String`
> - ข้อมูลกึ่งโครงสร้าง (semi-structured): ใช้ **`JSON` data type** (`25.3+`) แทนการยัดทั้งก้อนลง `String`

**บทพูดผู้สอน:**
> "หลายคนย้ายมาจาก Postgres แล้วติดนิสัยสร้างทุกคอลัมน์เป็น `Nullable` กับ `Int64` หรือ `String` หมด ใน ClickHouse นิสัยนี้มีราคาที่ต้องจ่ายจริงครับ  
> หนึ่ง — `LowCardinality(String)` จะทำ dictionary encoding เก็บเลข index ตัวเล็ก ๆ แทนข้อความซ้ำ ๆ เช่น `'purchase'`, `'mobile'`, `'TH'` ทำให้ทั้งไฟล์เล็กลงและ `GROUP BY` เร็วขึ้น  
> สอง — `Nullable(T)` ไม่ใช่แค่ flag ฟรี ๆ แต่มันสร้างไฟล์ `.null.bin` แยกอีก 1 สตรีม (1 byte ต่อแถว) ต้องอ่านและประมวลผลเพิ่มทุก query แถม **ใส่ใน `ORDER BY` ไม่ได้โดย default** (เว้นแต่ฝืนเปิด `allow_nullable_key = 1` ซึ่งไม่แนะนำ)  
> สาม — ตั้งแต่ ClickHouse `25.3` เป็นต้นมา ชนิดข้อมูล **`JSON`** พร้อมใช้งานระดับ Production แล้ว มัน parse ตั้งแต่ตอน `INSERT` แล้วแตกแต่ละ path ออกเป็น subcolumn แบบ columnar แท้ ทำให้ query ด้วย dot-notation เช่น `payload.utm_source` ได้เร็วกว่าการเก็บ JSON เป็น `String` แล้วมานั่ง `JSONExtractString` ตอนอ่านหลายเท่าครับ"

| กรณีใช้งาน | แนะนำ | หลีกเลี่ยง | เหตุผล |
|---|---|---|---|
| ค่าซ้ำสูง (< ~10k unique) เช่น `country`, `device` | `LowCardinality(String)` หรือ `Enum8/16` | `String` เปล่า | Dictionary encoding ลด I/O และเร่ง `GROUP BY` |
| รหัสผู้ใช้ / สินค้าไม่ติดลบ | `UInt32` / `UInt64` | `Int64` หรือ `String` | กิน memory น้อยกว่า, SIMD ประมวลผลได้แถวเยอะกว่าต่อรอบ |
| เวลาเกิดเหตุการณ์ | `DateTime` (4B) / `DateTime64(3)` (8B) | `String` (`'2026-...'`) | ประหยัดพื้นที่, ใช้ `DoubleDelta` ได้, คำนวณช่วงเวลาเร็ว |
| ค่าที่อาจว่าง (optional) | ค่า default (`0`, `''`) | `Nullable(T)` โดยไม่จำเป็น | เลี่ยง null map แยกไฟล์ และใส่ใน `ORDER BY` ได้ |
| Event payload ยืดหยุ่น | `JSON` (`25.3+`) | `String` + `JSONExtract*` | เก็บ subcolumn แยกจริง อ่านเฉพาะ path ที่ใช้ |

แหล่งอ้างอิง: [Data Types](https://clickhouse.com/docs/sql-reference/data-types), [LowCardinality](https://clickhouse.com/docs/sql-reference/data-types/lowcardinality), [Nullable](https://clickhouse.com/docs/sql-reference/data-types/nullable), [JSON Data Type](https://clickhouse.com/docs/sql-reference/data-types/newjson)

---

## 2. `ORDER BY` vs `PRIMARY KEY` vs `PARTITION BY` (11:45–11:57)

### 2.1 `ORDER BY` และ `PRIMARY KEY` (ตัวเร่ง Query ตัวจริง)
- `PRIMARY KEY` ต้องเป็น **prefix** ของ `ORDER BY` (99% ของงานจริงตั้งให้เหมือนกัน โดยประกาศแค่ `ORDER BY (...)` ClickHouse จะตั้ง `PRIMARY KEY` ให้ตรงกันอัตโนมัติ)
- `ORDER BY` **ไม่ได้บังคับความไม่ซ้ำ (not unique)** — ถ้าต้องการ dedupe ต้องเลือก engine เฉพาะทาง
- **กฎการจัดลำดับคอลัมน์ใน `ORDER BY`:**
  1. วางคอลัมน์ที่ถูกกรองใน `WHERE` บ่อยที่สุดไว้ข้างหน้า
  2. คอลัมน์ที่กรองแบบเท่ากับ (`=`, `IN`) และ **cardinality ต่ำ → สูง** มักวางก่อนคอลัมน์แบบ range (`>=`, `<`)
  3. วางคอลัมน์ time หรือ high-cardinality ไว้ถัดมา เช่น `(event_type, toDate(event_time), user_id)`

```mermaid
flowchart LR
    Q["WHERE event_type = 'purchase'\nAND event_time ในช่วง 1 วัน"] --> P["1. Partition Pruning\n(ตัดเดือนที่ไม่เกี่ยว)"]
    P --> M["2. Min-Max Index\n(ตัด Part ที่ช่วงเวลาไม่ทับ)"]
    M --> K["3. PrimaryKey Sparse Index\nORDER BY (event_type, toDate(event_time), user_id)"]
    K --> G["เหลืออ่านเพียง 3/229 Granules!"]
```

**บทพูดผู้สอน:**
> "ลองเทียบกับสมุดโทรศัพท์ครับ ถ้าเราเรียงตาม `(จังหวัด, นามสกุล, ชื่อ)` การหาคนในจังหวัด 'เชียงใหม่' ที่นามสกุล 'ใจดี' จะพลิกเปิดเจอทันที แต่ถ้ามีคนถามหา 'ทุกคนชื่อสมชายทั่วประเทศ' โดยไม่บอกจังหวัด เราต้องเปิดไล่ดูแทบทุกหน้า  
> ใน Lab 2 เดี๋ยวเราจะเห็นกับตาเลยครับว่า `events_v2` ที่เรียงด้วย `(event_type, toDate(event_time), user_id)` จะเร็วมากสำหรับ Q1 ที่กรอง `event_type + event_time` แต่พอเจอ Q2 ที่กรองแค่ `user_id = 12345` อย่างเดียว มันจะยังต้องสแกนข้อมูลกว่าครึ่งตาราง!"

### 2.2 `PARTITION BY` (เครื่องมือจัดการ Lifecycle — ไม่ใช่ตัวเร่ง Query หลัก)
- **ใช้เมื่อ:** ต้องการ `DROP PARTITION` เพื่อลบข้อมูลเก่าทันที, ทำ **TTL** แยกตามช่วงเวลา, หรือย้ายข้อมูลเก่าไป Cold Storage
- **กฎเหล็ก:** ปกติแบ่งรายเดือน `toYYYYMM(event_time)` (หรือรายวันเมื่อข้อมูลระดับ TB/วัน) เพื่อให้จำนวน partition ต่อตารางอยู่ในหลักสิบถึงร้อยต้น ๆ
- **ห้ามเด็ดขาด:** Partition ด้วยคอลัมน์ cardinality สูง เช่น `user_id` หรือ `product_id` → 1 batch `INSERT` จะแตกออกเป็นหลายร้อย/พัน part ทันที เกิด `Too many parts` (Part Explosion จาก M01)

### 2.3 ภาพรวมตระกูล `MergeTree` เฉพาะทาง
| Engine | ใช้ทำอะไร | ข้อควรรู้ |
|---|---|---|
| `MergeTree` | ตารางมาตรฐานสำหรับ event / log / analytics | append-only, เร็วและตรงไปตรงมาที่สุด |
| `ReplacingMergeTree(ver)` | Dedupe เก็บแถวเวอร์ชันล่าสุดตาม `ORDER BY` | ทำ dedupe ตอน merge เบื้องหลัง; ตอนอ่านต้องใช้ `FINAL` หรือ `argMax` (ลงมือทำจริงใน M03) |
| `SummingMergeTree` / `AggregatingMergeTree` | รวมยอด / เก็บ aggregate state ระหว่าง merge | ใช้เป็นตารางปลายทางของ Materialized View (M07) |
| `CoalescingMergeTree` *(Optional · `25.6+`)* | รวมแถว key เดียวกันโดยเก็บค่าที่ไม่ใช่ `NULL` ล่าสุดของแต่ละคอลัมน์ | ข้อยกเว้น: คอลัมน์ที่ไม่ใช่ key **ต้องเป็น `Nullable`** และต้องอ่านด้วย `FINAL` |

แหล่งอ้างอิง: [Sparse Primary Indexes Guide](https://clickhouse.com/docs/guides/clickhouse/data-modelling/sparse-primary-indexes), [Table Partitions](https://clickhouse.com/docs/concepts/core-concepts/partitions), [ReplacingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/replacingmergetree), [CoalescingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/coalescingmergetree)

---

## 3. Compression Codecs (11:57–12:07)

ใน ClickHouse เราสามารถซ้อน **Specialized Codec** (แปลงข้อมูลให้ตัวเลขมีค่าน้อย/ซ้ำกันก่อน) คู่กับ **General-purpose Codec** (`LZ4` หรือ `ZSTD`) ระดับคอลัมน์ได้:

```sql
event_time DateTime CODEC(DoubleDelta, ZSTD(3))
```

| ชนิดข้อมูล / ลักษณะข้อมูล | Codec ที่แนะนำ | คำอธิบาย |
|---|---|---|
| ค่าเริ่มต้นทั่วไป (Default) | `LZ4` | บีบอัด/แตกไฟล์เร็วมาก ใช้ CPU ต่ำ |
| ข้อความยาว / JSON / ต้องการประหยัดดิสก์ | `ZSTD(1)` ถึง `ZSTD(3)` | เล็กลงชัดเจน กิน CPU เพิ่มเล็กน้อย (ไม่แนะนำระดับสูงกว่า 3 สำหรับ hot data) |
| Timestamp / ตัวเลขเพิ่มสม่ำเสมอ | `DoubleDelta, ZSTD(3)` หรือ `Delta, LZ4` | เก็บผลต่างของผลต่าง (second-order delta) เหมาะมากกับ `DateTime` ที่เรียงแล้ว |
| Integer ช่วงค่าแคบ | `T64, LZ4` หรือ `T64, ZSTD(1)` | ตัดบิตบนที่เป็นศูนย์ทิ้ง เหมาะกับตัวเลขขนาดเล็ก |
| Float / Metric / Sensor | `ALP` หรือ `Gorilla` + `ZSTD(1)` | `ALP` ออกแบบเฉพาะสำหรับ floating-point ที่แปลงเป็นทศนิยมลงตัวได้ |
| *(Optional)* เน้นแตกไฟล์เร็วมาก แต่อัดช้าได้ | `ZXC` | Asymmetric codec สำหรับข้อมูลที่เขียนครั้งเดียวแต่อ่านซ้ำหนักมาก |

**คำเตือนสำหรับผู้สอน (ย้ำในคลาส):**
> "อย่าใส่ `DoubleDelta` หรือ `Gorilla` มั่วทุกคอลัมน์! ถ้าเอา `DoubleDelta` ไปใส่คอลัมน์ที่ค่าสุ่มกระโดดไปมา (เช่น `user_id` ที่ไม่ได้เรียง หรือ `cityHash64`) ผลต่างจะใหญ่กว่าค่าเดิม ทำให้ไฟล์ **ใหญ่กว่าไม่ใส่ codec** และกิน CPU เปล่าเสมอ ต้องวัดจาก `system.columns` ทุกครั้ง"

แหล่งอ้างอิง: [Compression in ClickHouse](https://clickhouse.com/docs/data-compression/compression-in-clickhouse), [CODEC Reference](https://clickhouse.com/docs/reference/statements/create/table/codec)

---

## 4. Denormalization & Fair Benchmarking (12:07–12:15)

### 4.1 Wide Table (Denormalization) vs Star Schema
- ในโลก OLTP เรา normalize แยกตาราง `orders`, `users`, `products`, `countries` เพื่อไม่ให้เก็บซ้ำเวลาอัปเดต
- ใน ClickHouse การ `JOIN` ตารางขนาดใหญ่มีต้นทุน RAM และ CPU สูงกว่าการ scan คอลัมน์ตรง ๆ มาก
- **แนวทางที่แนะนำ:** ถ้า dimension เปลี่ยนช้า (เช่น `country`, `device`, `product_category`) ให้ **denormalize เก็บลงใน fact table** (Wide Table) ไปเลย — เพราะ Columnar Storage + `LowCardinality` บีบอัดค่าซ้ำได้ดีมากจนแทบไม่เปลืองพื้นที่
- **เหตุผลที่ต้องคิด Modeling ให้จบก่อน Ingestion (M03):** การเปลี่ยน `ORDER BY` หรือชนิดข้อมูลหลักภายหลังใน ClickHouse ไม่ใช่แค่แก้ metadata แต่เท่ากับต้องสร้างตารางใหม่และ **rewrite ข้อมูลทั้งหมด**

### 4.2 ข้อควรระวังเวลา Benchmark บน ClickHouse `26.8`
ตั้งแต่ ClickHouse `25.3+` มีฟีเจอร์ **Query Condition Cache** (`use_query_condition_cache = 1` เป็น default) ซึ่งจำไว้ใน RAM ว่า granule ไหนไม่ตรงเงื่อนไข `WHERE` เมื่อรัน query เดิมรอบที่ 2 จะข้าม granule ได้ทันที ทำให้ผล benchmark รอบหลังเร็วผิดปกติ  
→ **กฎของ Lab 2:** ทุก query ที่ใช้วัดผล A/B ต้องใส่ `SETTINGS use_query_condition_cache = 0` เสมอ (และตรวจสอบได้จาก `system.query_condition_cache`)

แหล่งอ้างอิง: [Query Condition Cache](https://clickhouse.com/docs/operations/query-condition-cache)

---

## 5. Lab 2 · Schema A/B Benchmark บน ShopFlow (13:00–13:40)

ไฟล์แล็บ: `labs/02-modeling/starter.sql` · เฉลย: `labs/02-modeling/solution.sql` · ตรวจผล: `labs/02-modeling/checkpoint.sql`  
*(ผู้สอนสามารถรันทั้งชุดเพื่อตรวจผลได้ด้วย `make lab2`)*

### ขั้นที่ 1: โจทย์และสมมติฐานก่อนรัน (5 นาที)
ให้ผู้เรียนเปิด `labs/02-modeling/starter.sql` และเปรียบเทียบ Schema 2 แบบบนข้อมูล `shopflow.gen_events` จำนวน **2,000,000 แถว** เท่ากันเป๊ะ:
- **ตาราง A (`shopflow.events_v1` — Naive):** `String` ปกติทุกคอลัมน์ข้อความ, ไม่ใส่ `CODEC`, ไม่แบ่ง partition, `ORDER BY event_time`
- **ตาราง B (`shopflow.events_v2` — Tuned):** `LowCardinality(String)` สำหรับ `event_type`, `device`, `country`; `CODEC(DoubleDelta, ZSTD(3))` สำหรับ `event_time`; `PARTITION BY toYYYYMM(event_time)`; `ORDER BY (event_type, toDate(event_time), user_id)`

**คำถามชวนทายก่อนรัน:**
1. `events_v2` จะประหยัดพื้นที่ดิสก์ลงประมาณกี่เปอร์เซ็นต์?
2. สำหรับ **Q1** (`WHERE event_type = 'purchase' AND event_time` ช่วง 1 วัน) ตารางไหนจะอ่านแถวน้อยกว่า และต่างกันกี่เท่า?
3. สำหรับ **Q2** (`WHERE user_id = 12345` อย่างเดียว) บน `events_v2` จะอ่านแถวน้อยหรือเยอะ? ทำไม?

### ขั้นที่ 2: สร้างตาราง โหลดข้อมูล 2M แถว และรัน Benchmark (20 นาที)
อ้างอิงจาก `labs/02-modeling/solution.sql`:

```sql
DROP TABLE IF EXISTS shopflow.events_v1;
DROP TABLE IF EXISTS shopflow.events_v2;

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

CREATE TABLE shopflow.events_v2
(
    event_time DateTime CODEC(DoubleDelta, ZSTD(3)),
    user_id    UInt32,
    product_id UInt32,
    event_type LowCardinality(String),
    device     LowCardinality(String),
    country    LowCardinality(String),
    amount     Decimal(10, 2)
)
ENGINE = MergeTree
PARTITION BY toYYYYMM(event_time)
ORDER BY (event_type, toDate(event_time), user_id);

-- โหลด 2,000,000 แถวเหมือนกันทั้งสองตาราง
INSERT INTO shopflow.events_v1 SELECT * FROM shopflow.gen_events LIMIT 2000000;
INSERT INTO shopflow.events_v2 SELECT * FROM shopflow.events_v1;

-- Q1: ตรงกับ ORDER BY ของ v2 (ปิด cache เพื่อเทียบแฟร์ๆ)
SELECT count(), sum(amount)
FROM shopflow.events_v1
WHERE event_type = 'purchase' AND event_time >= now() - INTERVAL 10 DAY AND event_time < now() - INTERVAL 9 DAY
SETTINGS use_query_condition_cache = 0, log_comment = 'lab02_q1_v1';

SELECT count(), sum(amount)
FROM shopflow.events_v2
WHERE event_type = 'purchase' AND event_time >= now() - INTERVAL 10 DAY AND event_time < now() - INTERVAL 9 DAY
SETTINGS use_query_condition_cache = 0, log_comment = 'lab02_q1_v2';

-- Q2: lookup ตาม user_id อย่างเดียว (ไม่ตรงคอลัมน์แรกของ v2)
SELECT count()
FROM shopflow.events_v2
WHERE user_id = 12345
SETTINGS use_query_condition_cache = 0, log_comment = 'lab02_q2_v2';

-- ดู EXPLAIN ของ Q1 บน v2
EXPLAIN indexes = 1
SELECT count()
FROM shopflow.events_v2
WHERE event_type = 'purchase' AND event_time >= now() - INTERVAL 10 DAY AND event_time < now() - INTERVAL 9 DAY
SETTINGS use_query_condition_cache = 0;

SYSTEM FLUSH LOGS;
```

### ขั้นที่ 3: อ่านผลจาก `labs/02-modeling/checkpoint.sql` (5 นาที)
```sql
SELECT
    table,
    sum(rows) AS total_rows,
    formatReadableSize(sum(bytes_on_disk)) AS disk_size
FROM system.parts
WHERE database = 'shopflow' AND table IN ('events_v1', 'events_v2') AND active
GROUP BY table
ORDER BY table;

SELECT
    log_comment,
    query_duration_ms,
    read_rows,
    formatReadableSize(read_bytes) AS read_size
FROM system.query_log
WHERE type = 'QueryFinish' AND log_comment LIKE 'lab02_%'
ORDER BY event_time DESC
LIMIT 6;
```

### ผลลัพธ์ที่ยืนยันแล้วบน ClickHouse `26.8.49.6`

**1) ขนาดบนดิสก์ (`system.parts` · 2,000,000 แถวเท่ากัน):**

| `table` | `total_rows` | `disk_size` | เทียบกับ `v1` |
|---|---:|---:|---|
| `events_v1` | `2,000,000` | `36.61 MiB` | Baseline |
| `events_v2` | `2,000,000` | `24.42 MiB` | **เล็กลง ~33%** (จาก `LowCardinality` + `DoubleDelta, ZSTD(3)` + การเรียงคอลัมน์) |

**2) จำนวนแถวและข้อมูลที่อ่านจริง (`system.query_log`):**

| `log_comment` | `read_rows` | `read_size` | บทวิเคราะห์สำหรับผู้สอน |
|---|---:|---:|---|
| `lab02_q1_v1` | `90,112` | `1.35 MiB` | กรองได้แค่ `event_time` แต่ต้องอ่านทุก `event_type` ของวันนั้นมาทิ้งทีหลัง |
| `lab02_q1_v2` | **`15,194`** | **`186.49 KiB`** | ตรงทั้ง `event_type` และ `toDate(event_time)` — **อ่านแถวน้อยลง ~6× และอ่าน bytes น้อยลง ~7.4×!** |
| `lab02_q2_v2` | `1,000,576` | `3.82 MiB` | `user_id` อยู่ตำแหน่งที่ 3 ของ `ORDER BY` จึงต้องใช้ generic exclusion search สแกนกว่า 1 ล้านแถว (จะแก้โจทย์นี้ด้วย Skipping Index / Projection ใน M04) |

**3) การตัดข้อมูล 3 ชั้นใน `EXPLAIN indexes = 1` บน `events_v2` (Q1):**
- `Min-Max`: ตัด Part ที่ช่วง `event_time` ไม่ตรง
- `Partition`: ตัด Partition (`toYYYYMM(event_time)`) เดือนอื่นทิ้ง
- `PrimaryKey`: ตัด Granule ด้วย Sparse Index เหลือ **`Granules: 3/229`** (ตัดทิ้งกว่า 98.6% ของตาราง 2 ล้านแถว!)

**Troubleshooting ระหว่างทำ Lab 2:**
- *`system.query_log` ไม่ขึ้นแถว `lab02_*`:* ตรวจว่ารัน `SYSTEM FLUSH LOGS;` แล้วหรือยัง เพราะ ClickHouse buffer log ไว้ก่อน flush ลงตารางทุกไม่กี่วินาที
- *ผลรอบ 2 อ่าน `0` rows หรือเร็วผิดปกติ:* ลืมใส่ `SETTINGS use_query_condition_cache = 0`

---

## 6. Debrief, Misconceptions และ Checkpoint (13:25–13:40)

### 6.1 ความเข้าใจผิดที่พบบ่อย (Misconceptions)
- **เข้าใจผิด:** *"ใส่คอลัมน์ใน `ORDER BY` เยอะ ๆ ยิ่งดี จะได้เร็วทุก query"*  
  **ความจริง:** คอลัมน์ที่ได้ประโยชน์เต็มที่คือ prefix ด้านหน้าเท่านั้น (ดูจาก Q2 ที่ `user_id` อยู่ตำแหน่ง 3 ยังอ่านถึง `1,000,576` แถว) ยิ่งใส่เยอะยิ่งเปลือง RAM ของ `primary.idx` และเรียงช้าลงตอน merge
- **เข้าใจผิด:** *"Partition ยิ่งละเอียดยิ่งทำให้ query เร็ว"*  
  **ความจริง:** ตรงกันข้าม ถ้าแบ่ง partition ถี่เกินไป (เช่น ตาม `user_id` หรือรายชั่วโมงเมื่อข้อมูลน้อย) จะได้ part เล็กจำนวนมหาศาล กิน file descriptor และเสี่ยงชน `parts_to_throw_insert`
- **เข้าใจผิด:** *"ใช้ `Nullable` ไว้ก่อนปลอดภัยกว่า เผื่ออนาคตมีค่าว่าง"*  
  **ความจริง:** มีต้นทุนทั้งพื้นที่ไฟล์ null map, CPU ตอนประมวลผล และไม่สามารถใส่ใน `ORDER BY` ได้โดย default

### 6.2 Checkpoint · หลักฐานที่ให้แต่ละคู่ส่ง
รัน `labs/02-modeling/checkpoint.sql` แล้วอธิบายให้ได้ 3 ข้อ (อ้างตัวเลขจริง ไม่ใช่ความรู้สึก):
1. ทำไม `events_v2` (`24.42 MiB`) ถึงเล็กกว่า `events_v1` (`36.61 MiB`) ทั้งที่มี 2,000,000 แถวเท่ากัน?
2. ทำไม Q1 บน `events_v2` อ่านเพียง `15,194` แถว (`Granules: 3/229`) เทียบกับ `90,112` แถวบน `events_v1`?
3. ทำไม Q2 (`WHERE user_id = 12345`) บน `events_v2` จึงยังต้องอ่านถึง `1,000,576` แถว?

**คำถามส่งต่อ M03:**  
> *"ตอนนี้เราออกแบบตาราง `events_v2` ได้ทั้งเล็กและเร็วแล้ว — แต่ในระบบจริง ข้อมูลไม่ได้เกิดจาก `INSERT SELECT` ทีเดียว 2 ล้านแถว มันไหลเข้ามาตลอดเวลา มีทั้งไฟล์ Batch, HTTP event ทีละแถว และระบบส่งซ้ำ (retry) เราจะส่งข้อมูลเข้า ClickHouse ยังไงไม่ให้ part ระเบิดและไม่ให้ยอดขายซ้ำ?"*

---

## รวมลิงก์อ้างอิง (ClickHouse Official Documentation)
- [Data Types](https://clickhouse.com/docs/sql-reference/data-types) · [LowCardinality](https://clickhouse.com/docs/sql-reference/data-types/lowcardinality) · [Nullable](https://clickhouse.com/docs/sql-reference/data-types/nullable) · [JSON Data Type (`25.3+`)](https://clickhouse.com/docs/sql-reference/data-types/newjson)
- [A practical introduction to primary indexes](https://clickhouse.com/docs/guides/clickhouse/data-modelling/sparse-primary-indexes) · [Table partitions](https://clickhouse.com/docs/concepts/core-concepts/partitions)
- [Compression in ClickHouse](https://clickhouse.com/docs/data-compression/compression-in-clickhouse) · [CODEC reference](https://clickhouse.com/docs/reference/statements/create/table/codec)
- [ReplacingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/replacingmergetree) · [CoalescingMergeTree (`25.6+`)](https://clickhouse.com/docs/engines/table-engines/mergetree-family/coalescingmergetree)
- [Query Condition Cache](https://clickhouse.com/docs/operations/query-condition-cache) · [system.query_log](https://clickhouse.com/docs/reference/system-tables/query_log)

ถัดไป: [M03 · Ingestion: Batch & Streaming](M03-ingestion.md)
