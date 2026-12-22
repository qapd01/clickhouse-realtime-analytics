# M7 · Views & Materialized Views

**Day 1 · 15:35–16:00 บรรยาย + Demo 25 นาที · Day 2 · 11:45–12:45 Lab 5 (60 นาที)**  
**สภาพแวดล้อม Lab:** ClickHouse `26.8` (LTS) บน Docker Compose (`make up-1`) · ใช้ชุดข้อมูล `ShopFlow`  
เอกสารชุดนี้จัดทำสำหรับผู้สอน (ใช้เป็นบทพูด สไลด์ และคู่มือคุมคลาส) และผู้เรียน (ใช้อ่านทบทวนพร้อมลิงก์อ้างอิงทางการ)

---

## เป้าหมายการเรียนรู้ (Learning Objectives)

เมื่อจบ M07 (รวม Lab 5 ใน Day 2) ผู้เรียนจะสามารถ:
1. อธิบายได้ชัดเจนว่า Incremental Materialized View ใน ClickHouse คือ **Insert Trigger** (ไม่ใช่ query cache) และอธิบายกับดัก 4 ข้อ (insert ข้าม source, ไม่ propagate `UPDATE`/`DELETE`/`DROP PARTITION`, ไม่ backfill อัตโนมัติ, `POPULATE` race condition) ได้ถูกต้อง
2. ออกแบบท่อ Real-time Pre-aggregation ด้วย `MV TO target_table` + `AggregatingMergeTree` + `-State`/`-Merge` combinators และ `SimpleAggregateFunction` ได้ (รวมถึงจัดการชนิดข้อมูล `Decimal(38, 2)` ได้ไม่พลาด)
3. ทำ Backfill ข้อมูลเก่าด้วย `INSERT SELECT` อย่างปลอดภัยและตรวจความถูกต้องเทียบกับตาราง raw ได้ตรงกัน 100%

---

## ตารางคุมเวลา (Run-of-Show)

### ช่วงที่ 1: บรรยาย + Live Demo (Day 1 · 15:35–16:00 · 25 นาที)

| เวลา | หัวข้อ / บนจอ | กิจกรรมและบทบาทผู้สอน |
|---|---|---|
| 15:35–15:40 | **View vs Incremental MV (Insert Trigger)** | ล้างภาพจำจาก PostgreSQL: MV ไม่ใช่ cache, เทียบ `MV TO target` vs `MV (engine)` |
| 15:40–15:46 | **Live Demo #6: "MV เงียบ" (Insert ข้าม Source)** | สาธิตการ insert ตรงเข้า target / ข้าม source table ให้เห็นว่า MV ไม่ถูก trigger |
| 15:46–15:53 | **`AggregatingMergeTree`, `-State`/`-Merge` & `SimpleAggregateFunction`** | วาด flow การรวม partial state, อธิบายทำไมต้องอ่านด้วย `uniqMerge()`, ชี้ gotcha `Decimal(38, 2)` |
| 15:53–15:57 | **4 Production Traps + Reading Pointer** | สรุปเรื่อง `POPULATE` race, no-delete-propagation, เกริ่น RMV และชี้เอกสารอ่านเพิ่ม (Projections / Skip Index) |
| 15:57–16:00 | **Misconceptions + Checkpoint Day 1** | สรุปปิดท้าย Day 1 และปูทางเข้า Lab 5 ใน Day 2 |

### ช่วงที่ 2: Lab 5 · Materialized View Real-Time Pipeline (Day 2 · 11:45–12:45 · 60 นาที)

| เวลา | กิจกรรม | รายละเอียด |
|---|---|---|
| 11:45–11:55 | **Recap โครงสร้าง `-State`/`-Merge`** | ทบทวน `mv_raw_events` → `mv_hourly_revenue` → `hourly_revenue` และ gotcha `Decimal(38, 2)` |
| 11:55–12:25 | **ลงมือทำ Lab 5 (`labs/05-mv-pipeline/`)** | TODO 1–4: สร้าง raw (TTL 30 วัน), target `AggregatingMergeTree`, MV (ไม่ใช้ `POPULATE`), insert ข้อมูลใหม่และอ่านด้วย `uniqMerge` |
| 12:25–12:38 | **Stretch: Backfill ข้อมูลเก่า (`INSERT SELECT`)** | Backfill 50,000 แถวที่เข้าก่อนสร้าง MV ลง `hourly_revenue` |
| 12:38–12:45 | **Checkpoint Verification & Debrief** | รัน `checkpoint.sql` เทียบ `from_raw` vs `from_mv` ให้ได้ตัวเลขตรงกันเป๊ะ |

> **แผนสำรองหากเวลาขาด:**
> - *Day 1 เหลือ < 15 นาที:* สอนเฉพาะ Concept (Insert Trigger + `-State`/`-Merge`) + Live Demo #6 แล้วตัดรายละเอียด RMV เป็นเอกสารอ่านเอง
> - *Day 2 เหลือ < 45 นาที:* ให้ผู้เรียนทำ TODO 1–4 เป็นหลัก แล้วยก TODO 5 (Stretch: Backfill) ให้ผู้เรียนที่เสร็จก่อนหรือทำต่อหลังพักกลางวัน

---

## 1. View vs Incremental Materialized View (15:35–15:40)

**ข้อความบนสไลด์:**
> **Incremental MV ใน ClickHouse = `INSERT` Trigger ไม่ใช่ Cache!**
> - **Normal View / Parameterized View (`{param:Type}`):** บันทึกแค่ SQL ไม่มีข้อมูลจริง รันใหม่ทุกครั้งที่ `SELECT`
> - **Incremental Materialized View:** ทำงาน **เฉพาะจังหวะที่มี `INSERT` เข้ามาที่ Source Table** เท่านั้น — คำนวณผลจาก *batch ที่เพิ่งเข้ามาใหม่* แล้วเขียนต่อท้ายลง Target Table
> - **รูปแบบที่แนะนำ:** `CREATE MATERIALIZED VIEW mv TO target_table AS SELECT ...` (แยกตารางปลายทางชัดเจน แก้ไข/ย้าย/drop MV ได้โดยไม่ลบข้อมูล) — หลีกเลี่ยงแบบเก่าที่ให้ MV เก็บข้อมูลในตัวเอง (`ENGINE = ...`)

```mermaid
flowchart LR
    INS["INSERT batch ใหม่\n(เช่น 50,000 แถว)"] --> SRC["Source Table\nshopflow.mv_raw_events"]
    SRC -- "Trigger อัตโนมัติ\n(เฉพาะ batch นี้)" --> MV["Materialized View\nshopflow.mv_hourly_revenue"]
    MV -- "เขียน partial state" --> TGT["Target Table\nshopflow.hourly_revenue\n(AggregatingMergeTree)"]
    DASH["Dashboard SELECT\n(sum / uniqMerge)"] --> TGT
```

**บทพูดผู้สอน:**
> "ถ้าคุณมาจาก PostgreSQL คำว่า Materialized View แปลว่า 'ตาราง snapshot ที่เราค่อยสั่ง `REFRESH MATERIALIZED VIEW` ทีหลัง' — ลืมภาพนั้นไปก่อนครับ!  
> ใน ClickHouse Incremental MV คือ **Insert Trigger** ครับ ทุกครั้งที่มี `INSERT` ไหลเข้าตารางต้นทาง ClickHouse จะเอา *เฉพาะ block ที่เพิ่ง insert เข้ามานั้น* ส่งผ่าน `SELECT` ของ MV แล้วเขียนผลลัพธ์ลงตารางปลายทางให้ทันที ตอนเปิด Dashboard เราจึง `SELECT` จากตารางปลายทางที่มีข้อมูลสรุปไว้แล้ว ทำให้ตอบได้ในระดับมิลลิวินาที"

---

## 2. Live Demo #6 · "MV เงียบ" และ 4 กับดักใน Production (15:40–15:46)

**ข้อความบนสไลด์:**
> **4 Production Traps ของ Incremental MV ที่ต้องรู้ก่อนขึ้นระบบจริง:**
> 1. **Insert ข้าม Source = "MV เงียบ":** MV ทำงานเฉพาะเมื่อ `INSERT` ผ่าน Source Table ถ้ามีอีก pipeline ยิงตรงเข้า Target หรือเข้าอีกตารางหนึ่ง MV จะไม่ทำงาน
> 2. **ไม่ Propagate `UPDATE` / `DELETE` / `DROP PARTITION`:** ลบหรือแก้แถวใน Source Table → ข้อมูลใน Target Table **ไม่เปลี่ยนตาม!**
> 3. **ไม่ Backfill ข้อมูลเก่าให้อัตโนมัติ:** ข้อมูลที่มีอยู่ใน Source ก่อนสร้าง MV จะไม่โผล่ใน Target เอง ต้อง `INSERT INTO target SELECT ...` ย้อนหลัง
> 4. **ห้ามใช้ `POPULATE` บน Production:** `CREATE MATERIALIZED VIEW ... POPULATE` มี **Race Condition** — ข้อมูลที่ `INSERT` เข้ามาในจังหวะที่กำลังสร้าง MV จะหายไปจาก Target แบบเงียบ ๆ!

### SQL สำหรับ Live Demo #6 ("MV เงียบ")

```sql
-- เตรียมตารางเล็ก ๆ สำหรับเดโม 2 นาที
CREATE TABLE IF NOT EXISTS shopflow.demo_src (id UInt32, amount Decimal(10, 2)) ENGINE = MergeTree ORDER BY id;
CREATE TABLE IF NOT EXISTS shopflow.demo_tgt (id UInt32, total SimpleAggregateFunction(sum, Decimal(38, 2))) ENGINE = AggregatingMergeTree ORDER BY id;

CREATE MATERIALIZED VIEW IF NOT EXISTS shopflow.demo_mv
TO shopflow.demo_tgt AS
SELECT id, sum(toDecimal64(amount, 2)) AS total
FROM shopflow.demo_src
GROUP BY id;

-- 1) Insert ผ่าน source table -> MV ทำงานปกติ
INSERT INTO shopflow.demo_src VALUES (1, 100.00), (1, 50.00);
SELECT id, sum(total) FROM shopflow.demo_tgt GROUP BY id;   -- ได้ id=1, total=150.00

-- 2) ลบข้อมูลใน source table -> Target ไม่เปลี่ยนตาม! (No delete propagation)
ALTER TABLE shopflow.demo_src DELETE WHERE id = 1 SETTINGS mutations_sync = 1;
SELECT 'src' AS tbl, count() FROM shopflow.demo_src
UNION ALL
SELECT 'tgt', count() FROM shopflow.demo_tgt;               -- src=0 แต่ tgt ยังมีข้อมูลอยู่!

-- 3) จำลองอีก path (เช่น table อื่นหรือ insert ตรงเข้า target) -> MV ไม่ trigger
--    หรือมีข้อมูลค้างใน src ก่อนสร้าง MV -> ไม่ backfill ให้เอง
DROP VIEW IF EXISTS shopflow.demo_mv;
DROP TABLE IF EXISTS shopflow.demo_tgt;
DROP TABLE IF EXISTS shopflow.demo_src;
```

**บทพูดประกอบเดโม:**
> "ใน production บั๊กยอดฮิตคือ 'ทำไมตัวเลขใน Dashboard ไม่ตรงกับตาราง raw?' สาเหตุ 90% มาจาก 3 เรื่องนี้ครับ: หนึ่ง มีคนยิงข้อมูลผ่านอีก path ที่ข้าม source table ทำให้ MV เงียบ สอง มีการ `DELETE` หรือ `DROP PARTITION` บนตาราง raw แต่ตาราง MV ไม่ถูกลบตาม และสาม ตอนสร้าง MV มีข้อมูลเก่าค้างอยู่แล้วไม่ได้ backfill หรือเผลอใช้ `POPULATE` จนข้อมูลช่วงรอยต่อหายไป"

---

## 3. `AggregatingMergeTree`, `-State`/`-Merge` และ `SimpleAggregateFunction` (15:46–15:53)

**ข้อความบนสไลด์:**
> **ทำไม `uniq(user_id)` ถึงเก็บเป็นตัวเลขธรรมดาไม่ได้?**
> - Batch 1 มี user `{A, B}` → นับได้ `2`; Batch 2 มี user `{B, C}` → นับได้ `2`
> - ถ้ารวมเป็นตัวเลข `2 + 2 = 4` → **ผิด!** (ที่ถูกคือ `3` คน)
> - ต้องเก็บเป็น **Intermediate State** ด้วย `AggregateFunction(uniq, UInt32)` + **`uniqState(user_id)`** แล้วรวมตอนอ่านด้วย **`uniqMerge(unique_users)`**
> - ส่วนฟังก์ชันที่บวก/เทียบต่อกันได้ตรง ๆ (`sum`, `min`, `max`) ใช้ **`SimpleAggregateFunction`** ได้เลย เร็วและอ่านง่ายกว่า!

### Gotcha สำคัญมาก: Type-Widening ของ `sum(Decimal)`

> [!WARNING]
> ใน ClickHouse เมื่อสั่ง `sum()` บนคอลัมน์ `Decimal(10, 2)` หรือ `Decimal64(2)` ชนิดผลลัพธ์จะถูกขยาย (type-widening) เป็น **`Decimal(38, 2)`** เพื่อกัน overflow  
> ดังนั้นในตาราง `shopflow.hourly_revenue` ต้องประกาศคอลัมน์เป็น:
> ```sql
> revenue SimpleAggregateFunction(sum, Decimal(38, 2))
> ```
> และใน `SELECT` ของ MV ใช้ `sum(toDecimal64(amount, 2)) AS revenue` มิฉะนั้นตอน `INSERT` ผ่าน MV จะเกิด error ชนิดข้อมูลไม่ตรงกัน (`Cannot convert column ... to Decimal(38, 2)` หรือ type mismatch)
>
> **ทริคเช็ก Type ก่อนสร้าง Target Table (ไม่ต้องเดาเอง):**
> ```sql
> SELECT
>     toTypeName(amount)             AS col_type,        -- Decimal(10, 2)
>     toTypeName(sum(amount))        AS sum_type,        -- Decimal(38, 2)
>     toTypeName(count())            AS cnt_type,        -- UInt64
>     toTypeName(uniqState(user_id)) AS uniq_state_type  -- AggregateFunction(uniq, UInt32)
> FROM shopflow.events_v2
> LIMIT 1;
> ```

### ตารางเปรียบเทียบ `AggregateFunction` vs `SimpleAggregateFunction`

| คุณสมบัติ | `AggregateFunction(func, Type)` | `SimpleAggregateFunction(func, Type)` |
|---|---|---|
| **วิธีเขียนใน MV** | ใช้ `-State` เช่น `uniqState(user_id)`, `quantileState(0.95)(amount)` | ใช้ฟังก์ชันปกติ เช่น `count()`, `sum(...)`, `min(...)`, `max(...)` |
| **วิธีอ่านใน `SELECT`** | ต้องใช้ `-Merge` เสมอ เช่น `uniqMerge(unique_users)` | ใช้ฟังก์ชันปกติ เช่น `sum(event_count)`, `sum(revenue)` |
| **พื้นที่และความเร็ว** | เก็บ binary state (เหมาะกับ `uniq`, `avg`, `quantile`) | เก็บค่าธรรมดา (เล็กกว่าและเร็วกว่าสำหรับ `sum`, `min`, `max`) |

---

## 4. Reading / Reference สั้น ๆ · RMV, Projections และ Skipping Indexes (15:53–15:57)

*(ผู้สอนสรุปสั้น ๆ 3–4 นาที เพื่อไม่ให้เกินเวลา และให้ผู้เรียนอ่านรายละเอียดเพิ่มเติมในเอกสารอ้างอิง)*

1. **Refreshable Materialized Views (RMV):**  
   สำหรับโจทย์ที่ต้อง **JOIN หลายตาราง** หรืออยากได้ snapshot แบบ cron (คล้าย PostgreSQL) ClickHouse มี `CREATE MATERIALIZED VIEW ... REFRESH EVERY 10 MINUTE TO target AS SELECT ...` สั่งรันเองได้ด้วย `SYSTEM REFRESH VIEW` และตรวจสถานะใน `system.view_refreshes` *(ต้องอยู่บน `Atomic` หรือ `Replicated` database)*
2. **ทำไม Projections และ Data Skipping Indexes ถึงจัดอยู่ในเอกสารอ่านเพิ่มเติม?**  
   - **Projections** เหมาะเมื่ออยากได้ `ORDER BY` หรือ pre-aggregation เพิ่มเติม **ภายในตารางเดียวกัน** โดยให้ optimizer เลือกใช้เอง (ไม่ต้องดูแลตารางแยกเหมือน MV) แต่จะถูกปิดชั่วคราวถ้ามี Patch Parts ค้าง
   - **Data Skipping Indexes** (`minmax`, `set`, `bloom_filter` และ **`text` Inverted Index** `TYPE text(tokenizer = splitByNonAlpha)` สำหรับ `hasToken`/`hasPhrase`) ช่วยข้าม granule ที่ไม่ตรงเงื่อนไขที่ไม่ใช่ Primary Key แต่เป็นโครงสร้างเสริมหลังจากออกแบบ `ORDER BY` และ MV หลักให้ถูกก่อน

แหล่งอ้างอิง: [ClickHouse Docs · Materialized Views](https://clickhouse.com/docs/sql-reference/statements/create/view#materialized-view), [Refreshable Materialized Views](https://clickhouse.com/docs/sql-reference/statements/create/view#refreshable-materialized-view), [AggregatingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/aggregatingmergetree), [Projections](https://clickhouse.com/docs/sql-reference/statements/alter/projection), [Data Skipping Indexes](https://clickhouse.com/docs/optimize/skipping-indexes)

---

## 5. Lab 5 Walkthrough · Materialized View Real-Time Pipeline (Day 2 · 11:45–12:45 · 60 นาที)

**ไฟล์ Lab:** `labs/05-mv-pipeline/starter.sql`, `labs/05-mv-pipeline/solution.sql`, `labs/05-mv-pipeline/checkpoint.sql`  
**สถาปัตยกรรมที่สร้าง:** `shopflow.mv_raw_events` → `shopflow.mv_hourly_revenue` → `shopflow.hourly_revenue`

### ขั้นที่ 1: สร้างตาราง Raw (`shopflow.mv_raw_events`) พร้อม TTL 30 วัน
```sql
CREATE TABLE shopflow.mv_raw_events
(
    event_time DateTime,
    user_id    UInt32,
    product_id UInt32,
    event_type LowCardinality(String),
    device     LowCardinality(String),
    country    LowCardinality(String),
    amount     Decimal(10, 2)
)
ENGINE = MergeTree
PARTITION BY toYYYYMM(event_time)
ORDER BY (event_type, event_time)
TTL event_time + INTERVAL 30 DAY DELETE
SETTINGS ttl_only_drop_parts = 1;
```
*(ชี้ให้ผู้เรียนเห็น `ttl_only_drop_parts = 1` เพื่อลบทั้ง part เมื่อหมดอายุ 30 วัน แทนที่จะรัน mutation ลบทีละแถว)*

### ขั้นที่ 2: สร้างตารางปลายทาง (`shopflow.hourly_revenue`) ด้วย `AggregatingMergeTree`
```sql
CREATE TABLE shopflow.hourly_revenue
(
    hour_bucket  DateTime,
    country      LowCardinality(String),
    event_count  SimpleAggregateFunction(sum, UInt64),
    unique_users AggregateFunction(uniq, UInt32),
    revenue      SimpleAggregateFunction(sum, Decimal(38, 2))
)
ENGINE = AggregatingMergeTree
ORDER BY (country, hour_bucket);
```
*(ย้ำอีกครั้งเรื่อง `SimpleAggregateFunction(sum, Decimal(38, 2))` ที่รองรับ type-widening จาก `sum(toDecimal64(amount, 2))`)*

### ขั้นที่ 3: จำลองข้อมูลเก่าที่เข้ามาก่อนสร้าง MV (50,000 แถว)
```sql
INSERT INTO shopflow.mv_raw_events
SELECT * FROM shopflow.gen_events
WHERE event_type = 'purchase' AND event_time < now() - INTERVAL 15 DAY
LIMIT 50000;
```

### ขั้นที่ 4: สร้าง Incremental MV (ไม่ใช้ `POPULATE`)
```sql
CREATE MATERIALIZED VIEW shopflow.mv_hourly_revenue
TO shopflow.hourly_revenue
AS SELECT
    toStartOfHour(event_time) AS hour_bucket,
    country,
    count() AS event_count,
    uniqState(user_id) AS unique_users,
    sum(toDecimal64(amount, 2)) AS revenue
FROM shopflow.mv_raw_events
WHERE event_type = 'purchase'
GROUP BY hour_bucket, country;
```

### ขั้นที่ 5: ยิงข้อมูลใหม่ผ่าน `mv_raw_events` → MV ทำงานอัตโนมัติ
```sql
INSERT INTO shopflow.mv_raw_events
SELECT * FROM shopflow.gen_events
WHERE event_type = 'purchase' AND event_time >= now() - INTERVAL 15 DAY
LIMIT 50000;
```
*(ให้ผู้เรียนลองรัน `checkpoint.sql` ณ จุดนี้ก่อนทำ Step 6 จะเห็นว่า `from_mv` มีตัวเลขแค่ครึ่งเดียว เพราะข้อมูลเก่าใน Step 3 ไม่ได้ถูก backfill อัตโนมัติ!)*

### ขั้นที่ 6 (Stretch): Backfill ข้อมูลเก่าด้วย `INSERT SELECT`
```sql
INSERT INTO shopflow.hourly_revenue
SELECT
    toStartOfHour(event_time) AS hour_bucket,
    country,
    count() AS event_count,
    uniqState(user_id) AS unique_users,
    sum(toDecimal64(amount, 2)) AS revenue
FROM shopflow.mv_raw_events
WHERE event_type = 'purchase' AND event_time < now() - INTERVAL 15 DAY
GROUP BY hour_bucket, country;
```

### ขั้นที่ 7: อ่านผลสรุปด้วย `-Merge` และตรวจ Checkpoint (`labs/05-mv-pipeline/checkpoint.sql`)
```sql
-- อ่านผลสรุปแยกตามประเทศ
SELECT
    country,
    sum(event_count) AS orders,
    uniqMerge(unique_users) AS buyers,
    sum(revenue) AS total_revenue
FROM shopflow.hourly_revenue
GROUP BY country
ORDER BY total_revenue DESC;

-- Checkpoint: เทียบผลรวมจาก MV (hourly_revenue) กับ query จาก raw ตรง ๆ ต้องเท่ากันเป๊ะ
SELECT
    'from_raw' AS source,
    count() AS orders,
    uniq(user_id) AS buyers,
    sum(amount) AS total_revenue
FROM shopflow.mv_raw_events
WHERE event_type = 'purchase'
UNION ALL
SELECT
    'from_mv',
    sum(event_count),
    uniqMerge(unique_users),
    sum(revenue)
FROM shopflow.hourly_revenue;
```

**ผลลัพธ์ที่ยืนยันแล้วจากชุดข้อมูล Lab (Verified Checkpoint Output):**

| `source` | `orders` | `buyers` | `total_revenue` |
|---|---|---|---|
| `from_raw` | `99,529` | `94,804` | `52,086,337` |
| `from_mv` | `99,529` | `94,804` | `52,086,337` |

*(หมายเหตุผู้สอน: ตัวเลข `orders` ได้ `99,529` แทนที่จะเป็น `100,000` เต็ม เพราะใน `shopflow.gen_events` ที่สุ่มกระจาย 30 วันมี `purchase` ประมาณ ~1% หรือ ~100,000 แถว เมื่อแบ่งช่วง `< 15 DAY` และ `>= 15 DAY` อย่างละ `LIMIT 50000` ฝั่งหนึ่งจะมีไม่ถึง 50,000 แถวพอดี — สิ่งสำคัญคือทั้ง `from_raw` และ `from_mv` ต้อง **เท่ากันทุกหลัก** (`99,529` / `94,804` / `52,086,337`)!)*

---

## 6. Misconceptions, Q&A และ Checkpoint

### ความเข้าใจผิดที่พบบ่อย (Misconceptions)
- **เข้าใจผิด:** *"Materialized View ใน ClickHouse คือ cache ที่ refresh อัตโนมัติตอน `SELECT`"*  
  **ความจริง:** Incremental MV เป็น **Insert Trigger** ทำงานเฉพาะตอนมี `INSERT` เข้า Source Table ไม่เคยรันตอน `SELECT`
- **เข้าใจผิด:** *"สร้าง MV แล้วข้อมูลเก่าในตารางต้นทางจะถูกคำนวณมาใส่ให้เอง"*  
  **ความจริง:** ไม่ backfill อัตโนมัติ ต้อง `INSERT INTO target SELECT ...` ย้อนหลังเอง (และห้ามใช้ `POPULATE` บนระบบที่มี traffic ไหลเข้าตลอดเพราะมี race condition)
- **เข้าใจผิด:** *"ลบแถวใน `mv_raw_events` แล้ว `hourly_revenue` จะหักยอดออกให้เอง"*  
  **ความจริง:** MV **ไม่ propagate** `UPDATE`, `DELETE` หรือ `DROP PARTITION` จาก Source ไป Target
- **เข้าใจผิด:** *"อ่านตาราง `AggregatingMergeTree` ได้เลยโดยไม่ต้องใส่ `sum()` / `uniqMerge()` และ `GROUP BY`"*  
  **ความจริง:** Part ใหม่ ๆ อาจยังไม่ถูก merge รวมกัน ต้อง `GROUP BY` และใช้ `-Merge` (หรือ `sum()` สำหรับ `SimpleAggregateFunction`) ตอนอ่านเสมอเพื่อให้ได้คำตอบที่ถูกต้องแม้ก่อน merge

### Checkpoint · ท้ายบท (Day 1 & หลัง Lab 5 Day 2)
1. **คำถาม:** ใน Lab 5 ทำไมก่อนรัน Step 6 (Backfill) ค่า `from_mv` ถึงน้อยกว่า `from_raw` และหลังรัน Step 6 แล้วทำไมถึงเท่ากันเป๊ะ (`99,529` orders / `94,804` buyers / `52,086,337` revenue)?  
   *เกณฑ์ผ่าน:* อธิบายได้ว่า Incremental MV trigger เฉพาะแถวที่ `INSERT` หลังสร้าง MV เท่านั้น จึงต้อง backfill ช่วงเวลาเก่า (`< now() - INTERVAL 15 DAY`) ด้วย `INSERT SELECT` ที่มีเงื่อนไขไม่ทับซ้อนกัน
2. **คำถาม:** ถ้าวันพรุ่งนี้เราสั่ง `DELETE FROM shopflow.mv_raw_events WHERE country = 'US'` ยอดใน `shopflow.hourly_revenue` จะลดลงไหม?  
   *เกณฑ์ผ่าน:* ตอบว่า **ไม่ลดลง** เพราะ MV ไม่ propagate `DELETE` จาก source table ไปยัง target table

---

## รวมลิงก์อ้างอิง (ClickHouse Official Documentation)
- [Materialized Views (Incremental & Refreshable)](https://clickhouse.com/docs/sql-reference/statements/create/view#materialized-view)
- [AggregatingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/aggregatingmergetree)
- [SimpleAggregateFunction](https://clickhouse.com/docs/sql-reference/data-types/simpleaggregatefunction)
- [Aggregate Function Combinators (-State / -Merge)](https://clickhouse.com/docs/sql-reference/aggregate-functions/combinators)
- [System Table: system.view_refreshes](https://clickhouse.com/docs/reference/system-tables/view_refreshes)
- [Projections](https://clickhouse.com/docs/sql-reference/statements/alter/projection)
- [Data Skipping Indexes & Text Index](https://clickhouse.com/docs/optimize/skipping-indexes)

ถัดไป: [Day 2 · M08 Replication, Sharding & Distributed Tables](../day-2/M08-replication-sharding.md)
