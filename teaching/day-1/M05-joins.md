# M5 · Joins & Enrichment

**Day 1 · 14:45–15:20 (ต่อจาก M04 ในบล็อก SQL + JOIN 35 นาที)**  
**สภาพแวดล้อม Lab:** ClickHouse `26.8` (LTS) บน Docker Compose (`make up-1`) · ใช้ชุดข้อมูล `ShopFlow` (`events_v2` × `dim_products` / `dim_users`)  
เอกสารชุดนี้จัดทำสำหรับผู้สอน (ใช้เป็นบทพูด สไลด์ และคู่มือคุมคลาส) และผู้เรียน (ใช้อ่านทบทวนพร้อมลิงก์อ้างอิงทางการ)

---

## เป้าหมายการเรียนรู้ (Learning Objectives)

เมื่อจบ M05 ผู้เรียนจะสามารถ:
1. อธิบายกลไก Hash Join ของ ClickHouse ได้ว่าทำไมต้องวาง **ตารางเล็กไว้ฝั่งขวา** และเมื่อไรควรใช้ Disk-spilling algorithms (`grace_hash`, `partial_merge`) เพื่อป้องกัน OOM
2. ระบุและแก้กับดัก `join_use_nulls = 0` (ค่า default) ที่ทำให้ `LEFT JOIN` คืนค่า `0` หรือ `''` แทน `NULL` ได้ถูกต้อง
3. ตัดสินใจเลือกวิธีทำ Data Enrichment ระหว่าง **JOIN**, **Dictionary (`dictGet`)** และ **Denormalization** รวมถึงอธิบายความจำเป็นของ `GLOBAL JOIN` บน Distributed table ได้

---

## ตารางคุมเวลา (Run-of-Show · ส่วนของ M05 ภายในบล็อก 14:45–15:20)

| เวลา | หัวข้อ / บนจอ | กิจกรรมและบทบาทผู้สอน |
|---|---|---|
| 15:00–15:04 | **ClickHouse JOIN Internals & Spilling** | วาดแผนภาพ Hash Join (ฝั่งขวาเข้า RAM), แนะนำ `grace_hash` / `partial_merge` และเกริ่น `ASOF JOIN` |
| 15:04–15:06 | **Live Demo #4: `join_use_nulls = 0` Gotcha** | รัน `LEFT JOIN` ที่ไม่ match → เห็น `0`/`''` → เปิด `join_use_nulls = 1` แล้วเห็น `NULL` |
| 15:06–15:09 | **GLOBAL JOIN & Denormalization** | อธิบายความต่าง `JOIN` vs `GLOBAL JOIN` บนคลัสเตอร์ + เหตุผลที่ ClickHouse แนะนำ Denormalize |
| 15:09–15:12 | **Dictionaries (ข้อสังเกต 3 นาที)** | โชว์โครงสร้าง Dictionary + `dictGet()` บน `dim_products` และตารางเทียบ 3 วิธี |
| 15:12–15:20 | **In-Class Exercise & Checkpoint (ร่วมกับ M04)** | ตรวจ `memory_usage` ของ JOIN ใน `system.query_log` + Checkpoint 2 เคส (1K vs 50M rows) |

> **แผนสำรองหากเวลาขาด:** ตัดช่วง **Dictionary (3 นาที)** ออกให้ผู้เรียนอ่านเอง เหลือเฉพาะ **Hash Join (เล็กไว้ขวา) + Live Demo #4 (`join_use_nulls`) + Denormalize** และเก็บ Checkpoint ไว้ครบ

---

## 1. ClickHouse JOIN Internals & Disk-Spilling Algorithms (15:00–15:04)

**ข้อความบนสไลด์:**
> **กลไก Hash Join ใน ClickHouse (อัปเดตสำหรับ `26.8` LTS):**
> - Hash Join โหลด **ฝั่ง Build (ขวา)** เข้า RAM แล้วสตรีมฝั่งซ้ายมา probe — **แนวปฏิบัติที่ดีคือวางตารางเล็กไว้ขวาเสมอ**
> - **อัปเดต `26.8` LTS:** ค่า default เปิด `query_plan_join_swap_table = 'auto'` → ถ้ารู้ขนาดตารางจาก metadata ClickHouse จะ **สลับซ้าย–ขวาให้อัตโนมัติ** (รวมถึงแปลง `LEFT` เป็น `RIGHT JOIN`) และสร้าง Runtime Filter ให้ด้วย!
> - **จุดที่ยังต้องระวัง OOM:** (1) ฝั่งขวาเป็น **Subquery/CTE** ที่ประมาณจำนวนแถวไม่ได้ (auto-swap พลาด), (2) **ตารางใหญ่ × ตารางใหญ่ (Fact × Fact)** ที่สลับฝั่งไหนก็เกิน RAM, (3) คลัสเตอร์รุ่นเก่า (23.x–24.x)
> - ทางออกเมื่อฝั่งขวาใหญ่จริง: ใช้ Disk-spilling `join_algorithm` เช่น **`grace_hash`** หรือ **`partial_merge`**

```mermaid
flowchart LR
    R["ฝั่ง Build (ควรเป็นตารางเล็ก)\nเช่น dim_products (50K แถว)"] --> HT["สร้าง Hash Table ใน RAM"]
    L["ฝั่ง Probe (ตารางใหญ่)\nเช่น events_v2 (2M+ แถว)"] --> S["Stream อ่านทีละ Block"]
    HT --> P["Probe & Match"]
    S --> P
    P --> OUT["ผลลัพธ์ JOIN"]
```

**บทพูดผู้สอน:**
> "ใน ClickHouse ไม่มี B-Tree Index Nested Loop แบบ Postgres ครับ กลไกหลักคือ **Hash Join** ซึ่งจะโหลด *ฝั่งขวา (Build side)* เข้าไปสร้าง Hash Table ใน RAM ก่อน แล้วค่อยสตรีมฝั่งซ้ายมาเทียบ  
> **ข่าวดีใน ClickHouse `26.8` LTS:** ค่า default เปิด `query_plan_join_swap_table = 'auto'` ไว้แล้ว ถ้าระบบรู้ขนาดตารางตรงๆ เช่น `dim_products` 5 หมื่นแถว JOIN `events_v2` 2 ล้านแถว ต่อให้เราเผลอวางตารางใหญ่ไว้ขวา ClickHouse จะสลับเอาตารางเล็กไปเป็นฝั่ง Build ให้เอง (เช็กได้ด้วย `EXPLAIN` จะเห็น `e[2000000] ⋈ p[50000]`)  
> **แต่ห้ามชะล่าใจครับ!** ถ้าฝั่งขวาเป็น Subquery/CTE ที่ optimizer เดาขนาดไม่ได้ หรือเป็น **Fact × Fact ที่ใหญ่ทั้งคู่** สลับฝั่งไหนก็ล้น RAM (`Memory limit exceeded`) อยู่ดี — ดังนั้นเรายังควรวางตารางเล็กไว้ขวาเป็นนิสัย และถ้าจำเป็นต้อง JOIN ตารางใหญ่×ใหญ่จริง ๆ ให้ใช้ disk-spilling อย่าง **`grace_hash`** หรือ **`partial_merge`**"

### ตัวอย่างการวางตารางและการใช้ Disk-Spilling

```sql
-- ถูกต้อง: ตารางใหญ่ (events_v2) อยู่ซ้าย, ตารางเล็ก (dim_products 50K แถว) อยู่ขวา
SELECT
    p.category,
    count() AS orders,
    sum(e.amount) AS revenue
FROM shopflow.events_v2 AS e
INNER JOIN shopflow.dim_products AS p
    ON e.product_id = p.product_id
WHERE e.event_type = 'purchase'
GROUP BY p.category
ORDER BY revenue DESC;

-- เมื่อฝั่งขวาใหญ่ (เช่น dim_users 1M+ แถว หรือ fact x fact) และกังวลเรื่อง RAM:
-- ใช้ grace_hash (partition & spill ลงดิสก์) หรือ partial_merge
SELECT
    u.segment,
    count() AS orders,
    sum(e.amount) AS revenue
FROM shopflow.events_v2 AS e
INNER JOIN shopflow.dim_users AS u
    ON e.user_id = u.user_id
WHERE e.event_type = 'purchase'
GROUP BY u.segment
SETTINGS join_algorithm = 'grace_hash';
```

**ข้อสังเกตเรื่อง `ASOF JOIN` (Optional / Reference):**  
สำหรับงาน time-series หรือการเงิน (เช่น จับคู่ order กับราคาตลาดล่าสุด ณ เวลานั้น `e.event_time >= q.quote_time`) ClickHouse มี **`ASOF JOIN`** ในตัวที่จับคู่ค่าที่ใกล้เคียงที่สุดได้โดยไม่ต้องเขียน subquery ซับซ้อน *(หมายเหตุ: `ASOF JOIN` มีข้อจำกัดไม่รองรับ disk-spilling algorithm บางตัว)*

แหล่งอ้างอิง: [ClickHouse Docs · JOIN Clause](https://clickhouse.com/docs/sql-reference/statements/select/join)

---

## 2. Live Demo #4 · กับดัก `join_use_nulls = 0` (15:04–15:06)

**ข้อความบนสไลด์:**
> **กับดักที่ทำรายงานผิดแบบเงียบ ๆ: `join_use_nulls = 0` (Default ใน ClickHouse)**
> - ใน RDBMS: `LEFT JOIN` ที่ไม่ match → ได้ `NULL`
> - ใน ClickHouse (default): `LEFT JOIN` ที่ไม่ match → เติม **Default Value** (`0` สำหรับตัวเลข, `''` สำหรับ String)!
> - ผลกระทบ: `avg(list_price)` เพี้ยนทันทีเพราะเอา `0` มาร่วมหารด้วย!
> - วิธีแก้: `SETTINGS join_use_nulls = 1` (หรือ `SET join_use_nulls = 1` ใน session)

**บทพูดผู้สอน:**
> "เดโมนี้สั้นแต่ช่วยชีวิตใน production ได้จริงครับ ลองดูว่าถ้าเรา `LEFT JOIN` ระหว่าง `events_v2` กับสินค้าที่กรองเฉพาะหมวด `'electronics'` แถวที่ไม่ใช่ electronics ควรได้ `category = NULL` และ `list_price = NULL` ใช่ไหมครับ — มาดูกันว่า ClickHouse ตอบอะไรกลับมา"

### SQL สำหรับ Live Demo #4

```sql
-- รอบที่ 1: ค่า Default (join_use_nulls = 0)
-- แถวที่ไม่ match จะได้ p.category = '' และ p.list_price = 0.00 (ไม่ใช่ NULL!)
SELECT
    p.category,
    count() AS rows,
    countIf(p.category = '') AS empty_string_cnt,
    countIf(p.category IS NULL) AS null_cnt,
    round(avg(p.list_price), 2) AS avg_price_skewed
FROM shopflow.events_v2 AS e
LEFT JOIN (
    SELECT product_id, category, list_price
    FROM shopflow.dim_products
    WHERE category = 'electronics'
) AS p ON e.product_id = p.product_id
WHERE e.event_type = 'purchase'
GROUP BY p.category
ORDER BY rows DESC;

-- รอบที่ 2: เปิด join_use_nulls = 1
-- แถวที่ไม่ match จะเป็น NULL จริง ๆ และ avg() จะไม่เอา 0 มาหาร
SELECT
    p.category,
    count() AS rows,
    countIf(p.category IS NULL) AS null_cnt,
    round(avg(p.list_price), 2) AS avg_price_correct
FROM shopflow.events_v2 AS e
LEFT JOIN (
    SELECT product_id, category, list_price
    FROM shopflow.dim_products
    WHERE category = 'electronics'
) AS p ON e.product_id = p.product_id
WHERE e.event_type = 'purchase'
GROUP BY p.category
ORDER BY rows DESC
SETTINGS join_use_nulls = 1;
```

**จุดที่ผู้สอนต้องชี้บนจอ:**  
เทียบคอลัมน์ `avg_price_skewed` กับ `avg_price_correct` และบรรทัด `''` vs `NULL` — ถ้าไม่ตั้ง `join_use_nulls = 1` การเช็ก `WHERE p.category IS NULL` เพื่อหา orphan rows จะคืน 0 แถวเสมอ!

แหล่งอ้างอิง: [ClickHouse Docs · join_use_nulls](https://clickhouse.com/docs/operations/settings/settings#join_use_nulls)

---

## 3. Distributed JOIN (`GLOBAL JOIN`) และ Denormalization Preference (15:06–15:09)

**ข้อความบนสไลด์:**
> **บนคลัสเตอร์หลาย Shard: `JOIN` ธรรมดาอาจเกิด Query Amplification หรือได้ผลไม่ครบ**
> - `JOIN` ปกติบน Distributed table: แต่ละ shard จะส่ง subquery ฝั่งขวาไปรันซ้ำทุก shard (`N × N`) หรือ join เฉพาะข้อมูลใน shard ตัวเอง
> - **`GLOBAL JOIN`**: โหนดต้นทาง (initiator) รันตารางฝั่งขวาแค่ครั้งเดียว แล้ว **broadcast** ตารางชั่วคราวไปให้ทุก shard
> - **ทางที่ ClickHouse แนะนำที่สุด:** **Denormalize** — แปะ `country`, `category`, `segment` ลงใน fact table ตั้งแต่นำเข้าข้อมูล เพื่อไม่ต้อง JOIN ตอนคิวรีเลย

```mermaid
flowchart TD
    I["Initiator Node\nรันตารางขวาครั้งเดียว (temp table)"] -->|Broadcast ตารางขวา| S1["Shard 1\nJOIN กับข้อมูลท้องถิ่น"]
    I -->|Broadcast ตารางขวา| S2["Shard 2\nJOIN กับข้อมูลท้องถิ่น"]
    S1 --> M["รวมผลลัพธ์กลับ Initiator"]
    S2 --> M
```

**บทพูดผู้สอน:**
> "พอขึ้น Day 2 เราจะเจอ Distributed table ที่มีหลาย shard ถ้าคุณเขียน `JOIN` ธรรมดาระหว่าง 2 Distributed tables มันจะเกิดปัญหาใหญ่คือ แต่ละ shard จะไปยิง subquery ฝั่งขวาซ้ำทั้งคลัสเตอร์ หรือ join เฉพาะ shard ท้องถิ่น  
> วิธีแก้ใน ClickHouse คือเติมคำว่า **`GLOBAL`** หน้า `JOIN` (เช่น `GLOBAL INNER JOIN`) เพื่อให้โหนดต้นทางคำนวณตารางฝั่งขวาครั้งเดียวแล้วส่งไปให้ทุก shard — แต่จำไว้ว่ามันมีราคาคือ **network bandwidth + RAM** ถ้าตารางขวาใหญ่ก็ย้ายข้อมูลมหาศาล  
> เพราะฉะนั้นท่าที่ ClickHouse แนะนำที่สุดสำหรับ analytics คือ **Denormalize** ครับ ยอมเก็บ `category` หรือ `country` ซ้ำใน `events_v2` ไปเลย เพราะใน columnar store + `LowCardinality(String)` ค่าที่ซ้ำกันบีบอัดได้แทบไม่กินพื้นที่ดิสก์ แต่ตัดต้นทุน JOIN ออกไปได้ 100%"

---

## 4. ข้อสังเกต 3 นาที · Dictionaries (`dictGet` บน `dim_products`) (15:09–15:12)

**ข้อความบนสไลด์:**
> **เมื่อ Dimension เปลี่ยนบ้าง (Denormalize ไม่สะดวก) แต่ขนาดเล็ก–กลาง → ใช้ Dictionary**
> - โหลด Dimension (`dim_products` 50K แถว) ค้างไว้ใน RAM เป็น Key-Value lookup (`FLAT` / `HASHED`)
> - เรียกใช้ด้วย `dictGet('shopflow.dict_products', 'category', product_id)` — เร็วกว่า `JOIN` มากเพราะไม่ต้องสร้าง Hash Table ใหม่ทุกคิวรี
> - รองรับแหล่งข้อมูลหลากหลาย (ClickHouse table, PostgreSQL, HTTP, Redis, File) และมี **`LIFETIME`** auto-refresh อัตโนมัติ

**ตัวอย่าง Dictionary บน `shopflow.dim_products`:**

```sql
-- สร้าง Dictionary อ่านจาก shopflow.dim_products และ auto-refresh ทุก 5–10 นาที
CREATE DICTIONARY IF NOT EXISTS shopflow.dict_products
(
    product_id UInt32,
    category   String,
    brand      String,
    list_price Decimal(10, 2)
)
PRIMARY KEY product_id
SOURCE(CLICKHOUSE(DB 'shopflow' TABLE 'dim_products'))
LIFETIME(MIN 300 MAX 600)
LAYOUT(FLAT());

-- ใช้งานด้วย dictGet() แทนการ JOIN (ไม่ต้องสร้าง Hash Table ใหม่ทุกครั้งที่รัน)
SELECT
    dictGet('shopflow.dict_products', 'category', product_id) AS category,
    count() AS orders,
    sum(amount) AS revenue
FROM shopflow.events_v2
WHERE event_type = 'purchase'
GROUP BY category
ORDER BY revenue DESC;
```

*(หมายเหตุ: มีทางเลือกอีกแบบคือ **`Join` Table Engine** สำหรับเก็บ Hash Table พร้อม lookup ใน RAM เพื่อใช้กับ `joinGet()` หรือ `JOIN` ซ้ำ ๆ — แนะนำเป็นหัวข้ออ่านเพิ่มเติม)*

### ตารางเปรียบเทียบ 3 แนวทาง Enrichment

| แนวทาง | ความเร็วตอน Query | การใช้ RAM ตอน Query | ความสดเมื่อ Dimension เปลี่ยน | เหมาะกับเคสไหน |
|---|---|---|---|---|
| **Denormalize** | เร็วที่สุด (ไม่มี lookup) | ต่ำที่สุด | คงค่า ณ เวลาเกิด event (point-in-time) | Fact table หลักที่เน้นความเร็วสูงสุด (เช่น `country`, `device`) |
| **Dictionary (`dictGet`)** | เร็วมาก (in-memory lookup) | ต่ำ (แชร์ RAM ค้างไว้ครั้งเดียว) | อัปเดตตาม `LIFETIME` อัตโนมัติ | Dimension เล็ก–กลางที่เปลี่ยนช้า (สินค้า 50K, ประเทศ, เรตเงิน) |
| **`JOIN` (Hash / Spilling)** | ช้ากว่า 2 วิธีแรก | สูง (สร้าง Hash Table ต่อคิวรี เว้น spill) | สด 100% ณ เวลาคิวรี | Ad-hoc query, ตารางเปลี่ยนตลอด, หรือเงื่อนไข join ซับซ้อน |

แหล่งอ้างอิง: [ClickHouse Docs · Dictionaries](https://clickhouse.com/docs/sql-reference/dictionaries), [dictGet](https://clickhouse.com/docs/sql-reference/functions/ext-dict-functions#dictget)

---

## 5. In-Class Exercise · ตรวจ Memory Risk ของ JOIN (15:12–15:20)

ให้ผู้เรียนรันคิวรี JOIN บน `events_v2 × dim_products` และ `events_v2 × dim_users` แล้วตรวจ `memory_usage` ใน `system.query_log`:

```sql
-- 1) JOIN กับ dim_products (50K แถว)
SELECT p.category, count(), sum(e.amount)
FROM shopflow.events_v2 AS e
INNER JOIN shopflow.dim_products AS p ON e.product_id = p.product_id
WHERE e.event_type = 'purchase'
GROUP BY p.category
SETTINGS log_comment = 'm05_join_products';

-- 2) JOIN กับ dim_users (1M แถว)
SELECT u.segment, count(), sum(e.amount)
FROM shopflow.events_v2 AS e
INNER JOIN shopflow.dim_users AS u ON e.user_id = u.user_id
WHERE e.event_type = 'purchase'
GROUP BY u.segment
SETTINGS log_comment = 'm05_join_users';

SYSTEM FLUSH LOGS;

-- เทียบการใช้ RAM และเวลา
SELECT
    log_comment,
    query_duration_ms,
    formatReadableSize(memory_usage) AS peak_mem,
    read_rows
FROM system.query_log
WHERE type = 'QueryFinish'
  AND log_comment IN ('m05_join_products', 'm05_join_users')
ORDER BY event_time DESC
LIMIT 4;
```

---

## 6. Misconceptions, Q&A และ Checkpoint

### ความเข้าใจผิดที่พบบ่อย (Misconceptions)
- **เข้าใจผิด:** *"ClickHouse ห้ามใช้ JOIN เลย เพราะช้าเสมอ"*  
  **ความจริง:** JOIN ใช้ได้และเร็วพอสำหรับ dimension ขนาดเล็ก–กลาง แต่จะแพงกว่า denormalize และต้องคุมขนาดตารางฝั่งขวา/RAM ให้ดี
- **เข้าใจผิด:** *"`LEFT JOIN` ใน ClickHouse คืนค่า `NULL` เหมือน PostgreSQL/MySQL"*  
  **ความจริง:** ค่า default คือ `join_use_nulls = 0` ซึ่งจะเติม `0` หรือ `''` แทน `NULL` ต้องตั้ง `join_use_nulls = 1` เองเมื่อต้องการพฤติกรรมแบบ ANSI SQL
- **เข้าใจผิด:** *"สร้าง Dictionary แล้วต้องสั่ง `SYSTEM RELOAD DICTIONARY` เองทุกครั้งที่ข้อมูลเปลี่ยน"*  
  **ความจริง:** Dictionary มีพารามิเตอร์ `LIFETIME(MIN ... MAX ...)` ที่สั่งให้ ClickHouse เช็กและรีเฟรชอัตโนมัติในเบื้องหลัง

### Checkpoint · ท้ายบท
**โจทย์ 2 เคส:** ให้ผู้เรียนเลือกแนวทาง (JOIN / Dictionary / Denormalize) พร้อมเหตุผลด้าน RAM และความเร็ว:
1. **เคส A:** ตาราง `dim_countries` มี **1,000 แถว** (เปลี่ยนปีละครั้ง) ต้องใช้ดึงชื่อภูมิภาคบน Dashboard ทุกหน้า  
   *เกณฑ์ผ่าน:* เลือก **Denormalize** (ถ้าต้องการค่าคงที่ ณ เวลาเกิด event) หรือ **Dictionary (`dictGet`)** เพราะขนาดเล็กมาก เก็บใน RAM แทบไม่กินพื้นที่ และเร็วกว่า JOIN ทุกคิวรี
2. **เคส B:** ตาราง `dim_profiles` มี **50 ล้านแถว** ต้องดึง `segment` ของผู้ใช้มาออกรายงานยอดขายรายวัน  
   *เกณฑ์ผ่าน:* ชี้ความเสี่ยง OOM ได้ว่าถ้าเอา 50 ล้านแถวไว้ฝั่งขวาของ Hash Join จะกิน RAM มหาศาล → แนะนำ **Denormalize** `segment` ลงใน fact table ตอน ingest หรือถ้าต้อง JOIN จริง ๆ ให้ใช้ **`join_algorithm = 'grace_hash'`** / **`partial_merge`** เพื่อ spill ลงดิสก์

**คำถามส่งต่อ M06:**  
> *"เมื่อกี้เราคุยกันเรื่อง Denormalize ข้อมูลลงในตารางหลัก — แล้วถ้าข้อมูลที่เขียนลงไปแล้วเกิดต้องแก้ เช่น Order ถูก Cancel หรือลูกค้าขอ Refund เราสั่ง `UPDATE` / `DELETE` ใน ClickHouse ตรง ๆ ได้ไหม และข้างในเกิดอะไรขึ้น?"*

---

## รวมลิงก์อ้างอิง (ClickHouse Official Documentation)
- [JOIN Clause & Join Algorithms (hash, grace_hash, partial_merge, ASOF)](https://clickhouse.com/docs/sql-reference/statements/select/join)
- [Setting: join_use_nulls](https://clickhouse.com/docs/operations/settings/settings#join_use_nulls)
- [Distributed JOIN & GLOBAL JOIN](https://clickhouse.com/docs/sql-reference/statements/select/join#distributed-join)
- [Dictionaries Overview](https://clickhouse.com/docs/sql-reference/dictionaries)
- [External Dictionary Functions (dictGet)](https://clickhouse.com/docs/sql-reference/functions/ext-dict-functions#dictget)
- [Join Table Engine](https://clickhouse.com/docs/engines/table-engines/special/join)

ถัดไป: [M06 · Mutations: Update & Delete อย่างปลอดภัย](M06-mutations.md)
