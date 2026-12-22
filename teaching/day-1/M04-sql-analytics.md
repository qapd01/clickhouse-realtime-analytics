# M4 · SQL for Analytics

**Day 1 · 14:45–15:20 (รวมกับ M05: บรรยาย 20 นาที + Exercise 15 นาที)**  
**สภาพแวดล้อม Lab:** ClickHouse `26.8` (LTS) บน Docker Compose (`make up-1`) · ใช้ชุดข้อมูล `ShopFlow` (`shopflow.events_v2`)  
เอกสารชุดนี้จัดทำสำหรับผู้สอน (ใช้เป็นบทพูด สไลด์ และคู่มือคุมคลาส) และผู้เรียน (ใช้อ่านทบทวนพร้อมลิงก์อ้างอิงทางการ)

---

## เป้าหมายการเรียนรู้ (Learning Objectives)

เมื่อจบ M04 ผู้เรียนจะสามารถ:
1. เขียน SQL เชิงวิเคราะห์ด้วยสำนวนเฉพาะของ ClickHouse (`LIMIT n BY`, Aggregate Combinators อย่าง `-If` / `-State` / `-Merge`, Approximate Functions อย่าง `uniq`, `quantiles`, `topK`, `windowFunnel`, และ Window Functions) บน `shopflow.events_v2` ได้ถูกต้อง
2. เลือกใช้ฟังก์ชันประมาณค่า (`uniq` / `uniqCombined`) เทียบกับค่าแม่นยำ (`uniqExact`) ได้อย่างมีเหตุผลตามข้อจำกัดด้าน RAM และความคลาดเคลื่อนที่ยอมรับได้
3. อ่าน `EXPLAIN indexes = 1` (พร้อมปิด `use_query_condition_cache = 0`) และตรวจ `system.query_log` เพื่อระบุว่าคิวรีอ่าน `read_rows` / granules เกินจำเป็นตรงไหน

---

## ตารางคุมเวลา (Run-of-Show · ส่วนของ M04 ภายในบล็อก 14:45–15:20)

| เวลา | หัวข้อ / บนจอ | กิจกรรมและบทบาทผู้สอน |
|---|---|---|
| 14:45–14:50 | **SQL Dialect & Combinators** | ชี้สำนวนที่ทำให้ SQL สั้นลงมากใน ClickHouse (`LIMIT n BY`, `countIf`, `-State`/`-Merge` ปูทางสู่ M07) |
| 14:50–14:56 | **Approximate, Behavioral & Window** | เทียบ `uniq` vs `uniqExact`, เดโม `windowFunnel`, `quantiles`, `topK` และ `avg(revenue) OVER (...)` บน `shopflow.events_v2` |
| 14:56–15:00 | **EXPLAIN & Query Condition Cache** | เดโม `EXPLAIN indexes = 1` + ปิด `use_query_condition_cache = 0` และตรวจ `system.query_log` |
| 15:00–15:05 | *(ส่งต่อช่วงบรรยาย M05 · Joins)* | สอน M05 ต่อเนื่องในบล็อกเดียวกัน (ดู `M05-joins.md`) |
| 15:05–15:20 | **In-Class Exercise (M04 + M05) & Checkpoint** | ให้ผู้เรียนรัน 3 โจทย์ธุรกิจบน `shopflow.events_v2` + เช็ก `EXPLAIN` และปิดท้ายด้วย Checkpoint |

> **แผนสำรองหากเวลาขาด (บล็อก M04 + M05 เหลือ < 25 นาที):** รวบ M04 กับ M05 สอนพร้อมกันผ่านโจทย์เดียว ตัด `Array functions` และ `WITH ROLLUP/CUBE` ออกเป็นเอกสารอ่านเอง แต่ **ห้ามตัด** `uniq` vs `uniqExact`, `EXPLAIN indexes = 1` (กับ `use_query_condition_cache = 0`) และ `join_use_nulls` ใน M05

---

## 1. SQL Dialect & Idioms ที่ต่างจาก RDBMS (14:45–14:50)

**ข้อความบนสไลด์:**
> **ClickHouse SQL ออกแบบมาเพื่อ Analytics ไม่ใช่แค่ ANSI SQL พื้นฐาน**
> - `LIMIT n BY col`: หา Top-N ต่อกลุ่มในคิวรีเดียว (ไม่ต้องเขียน subquery + `row_number()`)
> - **Aggregate Combinators:** เติมคำต่อท้ายให้ฟังก์ชันใดก็ได้ เช่น `countIf`, `sumIf`, `uniqState` / `uniqMerge`, `sumArray`, `sumDistinct`
> - **Array & Rollup:** `groupArray`, `arrayJoin`, `arrayMap`, `WITH TOTALS`, `WITH ROLLUP` / `CUBE`

**บทพูดผู้สอน:**
> "หลายคนย้ายมาจาก PostgreSQL หรือ MySQL แล้วเขียน subquery ซ้อน 3 ชั้นเพื่อหา Top-3 สินค้าขายดีของแต่ละประเทศ หรือเขียน `SUM(CASE WHEN ... THEN ... END)` ยาวเหยียด ใน ClickHouse มีของที่ทำให้สั้นและเร็วกว่าเยอะครับ  
> ตัวแรกคือ **`LIMIT n BY`** — ขอ 3 อันดับแรก *ต่อประเทศ* ในบรรทัดเดียว ตัวที่สองคือ **Aggregate Function Combinators** เช่นเติม `-If` ต่อท้าย `countIf` / `sumIf` หรือเติม `-State` / `-Merge` ซึ่งเราจะใช้สร้าง Materialized View ใน M07 ช่วงท้ายวันนี้ด้วย"

### ตัวอย่างบน `shopflow.events_v2`

```sql
-- 1) Top-3 สินค้าขายดีของแต่ละประเทศใน 7 วันล่าสุด (ไม่ต้องใช้ row_number())
SELECT
    country,
    product_id,
    count() AS orders,
    sum(amount) AS revenue
FROM shopflow.events_v2
WHERE event_type = 'purchase'
  AND event_time >= now() - INTERVAL 7 DAY
GROUP BY country, product_id
ORDER BY country ASC, revenue DESC
LIMIT 3 BY country;

-- 2) Aggregate Combinators (-If) + WITH TOTALS
SELECT
    country,
    countIf(event_type = 'page_view') AS views,
    countIf(event_type = 'add_to_cart') AS carts,
    countIf(event_type = 'purchase') AS purchases,
    round(purchases / nullIf(views, 0) * 100, 2) AS conv_pct,
    sumIf(amount, event_type = 'purchase') AS revenue
FROM shopflow.events_v2
WHERE event_time >= now() - INTERVAL 7 DAY
GROUP BY country
WITH TOTALS
ORDER BY revenue DESC;
```

*(หมายเหตุผู้สอน: สามารถพูดถึง `groupArray` / `arrayJoin` / `arrayMap` สั้น ๆ ว่าใช้แปลงกลุ่มแถวเป็น array หรือแตก array กลับเป็นแถวได้โดยไม่ต้อง JOIN)*

แหล่งอ้างอิง: [ClickHouse Docs · LIMIT BY](https://clickhouse.com/docs/sql-reference/statements/select/limit-by), [Aggregate Function Combinators](https://clickhouse.com/docs/sql-reference/aggregate-functions/combinators)

---

## 2. Approximate, Behavioral & Window Functions (14:50–14:56)

**ข้อความบนสไลด์:**
> **ความแม่น 100% มีราคาเป็น RAM — ใน Analytics ส่วนใหญ่ความคลาดเคลื่อน ~1% ประหยัด RAM ได้เป็นสิบเท่า**
> - `uniq()` (HyperLogLog / Adaptive sampling) vs `uniqExact()` (Hash Set เต็มใน RAM)
> - `quantiles(0.5, 0.9, 0.95, 0.99)(amount)` และ `topK(5)(product_id)`
> - Behavioral ในตัว: `windowFunnel()`, `retention()`, `sequenceMatch()`
> - Window Functions: `OVER (PARTITION BY ... ORDER BY ...)` — ระวัง RAM เพราะต้อง sort ทั้ง partition

**บทพูดผู้สอน:**
> "ถ้า Dashboard ถามว่า 'เดือนนี้มี Unique Buyers กี่คน' ระหว่าง `94,804` กับ `95,120` ทีมธุรกิจตัดสินใจต่างกันไหมครับ? ส่วนใหญ่ไม่ต่าง — แต่ฝั่ง RAM ต่างกันมหาศาล  
> `uniqExact(user_id)` ต้องเก็บ `user_id` ทุกตัวที่ไม่ซ้ำลงใน Hash Set บน RAM ถ้ามี 50 ล้าน user กิน RAM หลาย GB และมีสิทธิ์ OOM ส่วน `uniq(user_id)` ใช้โครงสร้างประมาณค่าคงที่แค่หลักสิบ KB ได้ผลคลาดเคลื่อนไม่เกิน ~1–2% และเร็วกว่ามาก"

### ตารางเปรียบเทียบ `uniq` Variants

| ฟังก์ชัน | กลไกภายใน | การใช้ RAM | ความแม่นยำ | เหมาะกับงานแบบไหน |
|---|---|---|---|---|
| `uniq(x)` | Adaptive sampling / HLL-like | ต่ำมาก (คงที่ ~หลักสิบ KB ต่อกลุ่ม) | ประมาณค่า (~1–2% error) | Dashboard, KPI รายวัน/รายชั่วโมง (แนะนำเป็น default) |
| `uniqCombined(x)` | Array → Hash Table → HyperLogLog | ต่ำมาก (ปรับตาม cardinality) | ประมาณค่า (แม่นกว่า `uniq` ในหลายเคส) | งานที่ cardinality กว้างมากและต้องการประหยัด RAM |
| `uniqExact(x)` | Exact Hash Table เก็บทุกค่า | สูงมาก (โตตามจำนวนค่าที่ไม่ซ้ำ) | แม่นยำ 100% | งานบัญชี/การเงินที่ห้ามคลาดเคลื่อนแม้แต่ 1 คน |

### ตัวอย่างหลักบนสไลด์ (`shopflow.events_v2` — ตรงกับสไลด์หน้า 21 เป๊ะ)

```sql
-- 1) DAU: เทียบแม่นยำ (uniqExact) vs ประมาณการเร็วและกิน RAM น้อยกว่ามาก (uniq / HLL)
SELECT toDate(event_time) AS d, uniqExact(user_id) AS dau_exact, uniq(user_id) AS dau_approx
FROM shopflow.events_v2 GROUP BY d ORDER BY d;

-- 2) Funnel: page_view -> add_to_cart -> purchase ภายใน 7 วัน (604,800 วินาที)
SELECT level, count() AS users FROM (
    SELECT user_id,
           windowFunnel(604800)(event_time, event_type='page_view', event_type='add_to_cart', event_type='purchase') AS level
    FROM shopflow.events_v2 GROUP BY user_id
) GROUP BY level ORDER BY level;

-- 3) Aggregate Combinator (-If) + Percentile (quantilesIf) + Top-K
SELECT country, countIf(event_type = 'purchase') AS orders,
       quantilesIf(0.5, 0.95)(amount, event_type = 'purchase') AS p50_p95,
       topK(5)(product_id) AS hot_items
FROM shopflow.events_v2 GROUP BY country;
```

### คู่มือเทียบ Before vs After ทั้ง 3 Query (ไว้สาธิตสดในห้อง)

#### เทียบ Q1: แยกยิงวัด `memory_usage` ใน `system.query_log` (`uniqExact` vs `uniq`)
*(รันรวมใน query เดียวเทียบได้แค่ความแม่นยำของตัวเลข — ถ้าจะเทียบ RAM ต้องแยกยิง 2 query)*
```sql
SELECT toDate(event_time) AS d, uniqExact(user_id) FROM shopflow.events_v2 GROUP BY d SETTINGS log_comment = 'm04_exact';
SELECT toDate(event_time) AS d, uniq(user_id)      FROM shopflow.events_v2 GROUP BY d SETTINGS log_comment = 'm04_approx';
SYSTEM FLUSH LOGS;

SELECT log_comment, query_duration_ms, formatReadableSize(memory_usage) AS peak_ram
FROM system.query_log
WHERE type = 'QueryFinish' AND log_comment IN ('m04_exact', 'm04_approx')
ORDER BY event_time DESC LIMIT 2;
```
*(ผลจริงบน 2M แถว: `m04_exact` ~`41.68 MiB` vs `m04_approx` ~`29.37 MiB` — บนข้อมูล 50M+ users จะต่างกันระดับหลาย GB vs หลักสิบ MB)*

#### เทียบ Q2: วิธีอธิบาย `windowFunnel` + เทียบกับท่า SQL ปกติ (`LEFT JOIN`)

> **วิธีเล่าในห้อง (อุปมาเกมผ่านด่าน 3 ด่านจับเวลา 7 วัน):**
> - **ด่าน 1** `page_view` → **ด่าน 2** `add_to_cart` → **ด่าน 3** `purchase` (ต้องเรียงตามเวลาภายใน `604,800` วินาที = 7 วัน)
> - Subquery ชั้นในให้คะแนน `level` (`0..3`) ของแต่ละ `user_id` ว่าไปไกลสุดถึงด่านไหน จากนั้นชั้นนอกนับรวมว่ามีกี่คนที่หยุดอยู่แต่ละด่าน
> - **เทียบกับท่า SQL ปกติ (Self-JOIN 2 รอบ, ~35 บรรทัด):** ต้องสแกนตาราง 3 รอบ + Range `LEFT JOIN` และใน ClickHouse ที่ค่า default คือ `join_use_nulls = 0` ยังต้องคอยดัก `toDateTime(0)` เอง (ปูทางเข้าสู่ M05!)

```sql
-- เทียบท่าปกติ (Self-JOIN 2 รอบ — ได้เลข level 1..3 ตรงกับ windowFunnel เป๊ะ: 715,536 / 38,272 / 75)
WITH
views AS (
    SELECT user_id, event_time AS t1
    FROM shopflow.events_v2
    WHERE event_type = 'page_view'
),
carts AS (
    SELECT v.user_id, v.t1, min(c.event_time) AS t2
    FROM views v
    LEFT JOIN shopflow.events_v2 c
      ON c.user_id = v.user_id
     AND c.event_type = 'add_to_cart'
     AND c.event_time >= v.t1
     AND c.event_time <= v.t1 + INTERVAL 7 DAY
    GROUP BY v.user_id, v.t1
),
purchases AS (
    SELECT c.user_id, c.t1, c.t2, min(p.event_time) AS t3
    FROM carts c
    LEFT JOIN shopflow.events_v2 p
      ON p.user_id = c.user_id
     AND p.event_type = 'purchase'
     AND c.t2 > toDateTime(0)   -- กันคนที่ไม่มี cart (default 1970-01-01 เมื่อ join_use_nulls = 0)
     AND p.event_time >= c.t2
     AND p.event_time <= c.t1 + INTERVAL 7 DAY
    GROUP BY c.user_id, c.t1, c.t2
),
user_level AS (
    SELECT
        user_id,
        max(multiIf(
            t3 > toDateTime(0), 3,
            t2 > toDateTime(0), 2,
            1
        )) AS level
    FROM purchases
    GROUP BY user_id
)
SELECT level, count() AS users
FROM user_level
GROUP BY level
ORDER BY level;
```

#### เทียบ Q3: ท่า Standard SQL (`CASE WHEN` + Subquery Top-5) vs ClickHouse (`countIf` + `quantilesIf` + `topK`)
ใน Postgres/MySQL ถ้าจะหา Orders + Percentile ราคา + Top-5 สินค้าฮิตแยกตามประเทศในตารางเดียวกัน ต้องเขียน 2 CTEs แล้ว JOIN กลับ:
```sql
-- ท่า Standard SQL (ต้องสแกนตาราง 2 รอบ + JOIN กลับ)
WITH stats AS (
    SELECT
        country,
        SUM(CASE WHEN event_type = 'purchase' THEN 1 ELSE 0 END) AS orders,
        PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY CASE WHEN event_type = 'purchase' THEN amount END) AS p50,
        PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY CASE WHEN event_type = 'purchase' THEN amount END) AS p95
    FROM events_v2
    GROUP BY country
),
hot AS (
    SELECT country, ARRAY_AGG(product_id ORDER BY cnt DESC) AS hot_items
    FROM (
        SELECT country, product_id, COUNT(*) AS cnt,
               ROW_NUMBER() OVER (PARTITION BY country ORDER BY COUNT(*) DESC) AS rn
        FROM events_v2
        GROUP BY country, product_id
    ) t
    WHERE rn <= 5
    GROUP BY country
)
SELECT s.*, h.hot_items
FROM stats s JOIN hot h USING (country);
```
เทียบกับ ClickHouse ที่จบใน **4 บรรทัด สแกนรอบเดียว** (`countIf` + `quantilesIf` + `topK(5)`)!

### ตัวอย่างเสริม / Bonus (สำหรับโชว์ `LIMIT n BY` และ Window Function เพิ่มเติม)

```sql
-- Bonus A) Top-3 สินค้าขายดีของแต่ละประเทศ (ไม่ต้องเขียน subquery + row_number())
SELECT
    country,
    product_id,
    count() AS orders,
    sum(amount) AS revenue
FROM shopflow.events_v2
WHERE event_type = 'purchase'
  AND event_time >= now() - INTERVAL 7 DAY
GROUP BY country, product_id
ORDER BY country ASC, revenue DESC
LIMIT 3 BY country;

-- Bonus B) Window Function: ยอดขายรายวัน + ค่าเฉลี่ยเคลื่อนที่ 7 วัน (7-day Moving Average) แยกตามประเทศ
WITH daily AS (
    SELECT
        country,
        toDate(event_time) AS day,
        sum(amount) AS revenue
    FROM shopflow.events_v2
    WHERE event_type = 'purchase'
    GROUP BY country, day
)
SELECT
    country,
    day,
    revenue,
    round(
        avg(revenue) OVER (
            PARTITION BY country
            ORDER BY day
            ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
        ), 2
    ) AS ma7_revenue
FROM daily
ORDER BY country, day DESC
LIMIT 5 BY country;
```

**ข้อควรระวังสำหรับ Window Functions:**  
ควร `GROUP BY` ให้ข้อมูลเล็กลงก่อน (เหมือน CTE `daily` ด้านบน) แล้วค่อยรัน `OVER (PARTITION BY ... ORDER BY ...)` ห้ามรัน Window Function ตรง ๆ บน raw event หลายสิบล้านแถวโดยไม่จำเป็น เพราะ ClickHouse ต้อง sort ข้อมูลทั้ง partition ใน RAM

แหล่งอ้างอิง: [ClickHouse Docs · uniq](https://clickhouse.com/docs/sql-reference/aggregate-functions/reference/uniq), [windowFunnel](https://clickhouse.com/docs/sql-reference/aggregate-functions/parametric-functions#windowfunnel), [quantiles](https://clickhouse.com/docs/sql-reference/aggregate-functions/parametric-functions#quantiles), [topK](https://clickhouse.com/docs/sql-reference/aggregate-functions/parametric-functions#topk), [Window Functions](https://clickhouse.com/docs/sql-reference/window-functions)

---

## 3. อ่าน `EXPLAIN indexes = 1`, Query Condition Cache และ `system.query_log` (14:56–15:00)

**ข้อความบนสไลด์:**
> **อย่าเดาว่าคิวรีเร็วเพราะ Schema ดี — วัดจาก `Granules` และ `read_rows` เสมอ**
> 1. รัน `EXPLAIN indexes = 1` เพื่อดู `PrimaryKey` และ `Granules: X/Y`
> 2. ปิด **`use_query_condition_cache = 0`** ทุกครั้งที่ benchmark (บน `25.3+` / `26.8` เปิดเป็น default!)
> 3. ตรวจต้นทุนจริงหลังรันใน `system.query_log` (`read_rows`, `read_bytes`, `memory_usage`, `ProfileEvents`)

```mermaid
flowchart LR
    Q["Query บน shopflow.events_v2"] --> C{"use_query_condition_cache = 1?"}
    C -- "ใช่ (Default 26.8)" --> QCC["Query Condition Cache\nข้าม granule ที่เคยไม่ match"]
    C -- "ปิด (= 0) สำหรับ Benchmark" --> PK["Sparse Primary Index\n(event_type, toDate(event_time), user_id)"]
    PK --> G["Granules ที่เหลือถูกอ่านจริง"]
    G --> QL["system.query_log\n(read_rows, read_bytes, memory_usage)"]
```

**บทพูดผู้สอน:**
> "ใน ClickHouse `26.8` มีฟีเจอร์หนึ่งที่ทำให้คน benchmark พลาดบ่อยมาก คือ **Query Condition Cache** (เพิ่มมาตั้งแต่ `25.3` และเปิดเป็น default `use_query_condition_cache = 1`) เวลารันคิวรีเดิมซ้ำรอบที่ 2 ClickHouse จำได้ว่า granule ไหนไม่ผ่าน `WHERE` แล้วข้ามไปเลย ทำให้รอบ 2 เร็วขึ้นจนเราหลงคิดว่า schema ดี  
> ดังนั้นทุกครั้งที่จะเดโมหรือ benchmark ให้ต่อท้าย `SETTINGS use_query_condition_cache = 0` เสมอ แล้วอ่าน 2 ที่: **`EXPLAIN indexes = 1`** ก่อนรัน และ **`system.query_log`** หลังรัน"

### เดโมตรวจ `EXPLAIN indexes = 1` และ `system.query_log`

```sql
-- 1) เทียบ EXPLAIN: Query ที่ตรงกับ ORDER BY (event_type, toDate(event_time), user_id)
EXPLAIN indexes = 1
SELECT count(), sum(amount)
FROM shopflow.events_v2
WHERE event_type = 'purchase'
  AND event_time >= now() - INTERVAL 3 DAY
SETTINGS use_query_condition_cache = 0;

-- 2) เทียบ EXPLAIN: Query ที่กรองเฉพาะ user_id (ข้าม prefix ของ ORDER BY -> อ่านเกือบทุก granule)
EXPLAIN indexes = 1
SELECT count(), sum(amount)
FROM shopflow.events_v2
WHERE user_id = 12345
SETTINGS use_query_condition_cache = 0;

-- 3) รันจริงพร้อมแปะ tag แล้วตรวจต้นทุนใน system.query_log
SELECT count(), sum(amount)
FROM shopflow.events_v2
WHERE event_type = 'purchase'
  AND event_time >= now() - INTERVAL 3 DAY
SETTINGS use_query_condition_cache = 0, log_comment = 'm04_good_filter';

SYSTEM FLUSH LOGS;

SELECT
    log_comment,
    query_duration_ms,
    read_rows,
    formatReadableSize(read_bytes) AS read_size,
    formatReadableSize(memory_usage) AS peak_mem,
    ProfileEvents['SelectedGranules'] AS selected_granules
FROM system.query_log
WHERE type = 'QueryFinish'
  AND log_comment = 'm04_good_filter'
ORDER BY event_time DESC
LIMIT 5;
```

*(เสริม: หากต้องการดูว่า Query Condition Cache เก็บอะไรอยู่ สามารถรัน `SELECT * FROM system.query_condition_cache LIMIT 5;`)*

แหล่งอ้างอิง: [ClickHouse Docs · EXPLAIN](https://clickhouse.com/docs/sql-reference/statements/explain), [Query Condition Cache](https://clickhouse.com/docs/operations/query-condition-cache), [system.query_log](https://clickhouse.com/docs/reference/system-tables/query_log)

---

## 4. In-Class Exercise · 3 โจทย์ธุรกิจบน `shopflow.events_v2` (ทำรวมกับ M05 ในช่วง 15:05–15:20)

ให้ผู้เรียนต่อยอดจากตาราง `shopflow.events_v2` (ที่สร้างไว้ใน Lab 2) โดยเลือกทำ 3 โจทย์นี้แล้วตรวจ `EXPLAIN indexes = 1`:

1. **โจทย์ที่ 1 (Top-N + Combinator):** หายอดขาย (`sum(amount)`) และจำนวนออเดอร์ของ Top-2 `device` ในแต่ละประเทศ (`country`) เฉพาะ `event_type = 'purchase'` ใน 7 วันล่าสุด ด้วย `LIMIT 2 BY country`
2. **โจทย์ที่ 2 (Approximate + Percentile):** หาจำนวนผู้ซื้อไม่ซ้ำ (`uniq(user_id)`) และค่า `quantile(0.95)(amount)` ของแต่ละ `country` ใน 7 วันล่าสุด พร้อมลองเปลี่ยนเป็น `uniqExact(user_id)` แล้วเทียบ `memory_usage` ใน `system.query_log`
3. **โจทย์ที่ 3 (EXPLAIN Hunt):** รัน `EXPLAIN indexes = 1` บนคิวรีที่กรอง `WHERE country = 'TH' AND event_type = 'purchase'` เทียบกับ `WHERE country = 'TH'` อย่างเดียว (ปิด `use_query_condition_cache = 0`) แล้วดูความต่างของบรรทัด `Granules: selected/total`

**เฉลยอ้างอิงสำหรับผู้สอน (โจทย์ที่ 1):**
```sql
SELECT
    country,
    device,
    count() AS orders,
    sum(amount) AS revenue
FROM shopflow.events_v2
WHERE event_type = 'purchase'
  AND event_time >= now() - INTERVAL 7 DAY
GROUP BY country, device
ORDER BY country ASC, revenue DESC
LIMIT 2 BY country
SETTINGS use_query_condition_cache = 0;
```

---

## 5. Misconceptions, Q&A และ Checkpoint

### ความเข้าใจผิดที่พบบ่อย (Misconceptions)
- **เข้าใจผิด:** *"`uniq()` ให้ผลไม่แม่น ใช้จริงใน production ไม่ได้"*  
  **ความจริง:** ในงาน analytics / dashboard ส่วนใหญ่ (DAU, unique buyers, conversion rate) ความคลาดเคลื่อน ~1–2% ยอมรับได้และช่วยลด RAM จากหลาย GB เหลือหลักสิบ KB ใช้ `uniqExact()` เฉพาะงานที่ต้องการความแม่น 100% จริง ๆ เท่านั้น
- **เข้าใจผิด:** *"Window Function ใน ClickHouse เร็วและเบาเท่า aggregate ปกติ"*  
  **ความจริง:** Window Function ต้องจัดเรียงข้อมูลทั้ง partition ใน RAM จึงกิน memory สูงกว่ามาก ควร aggregate (`GROUP BY`) ให้เล็กลงก่อนเสมอ
- **เข้าใจผิด:** *"`SELECT * FROM shopflow.events_v2 LIMIT 10` ไม่เป็นไรเพราะมี `LIMIT 10`"*  
  **ความจริง:** ในระบบ columnar การใส่ `*` ยังคงเปิดอ่านสตรีมของทุกคอลัมน์ใน granule แรก ๆ ถ้าตารางมี 100 คอลัมน์ก็ต้องอ่านทั้ง 100 คอลัมน์
- **เข้าใจผิด:** *"รันคิวรีรอบที่ 2 เร็วขึ้นมาก แปลว่า `ORDER BY` ทำงานดีแล้ว"*  
  **ความจริง:** บน ClickHouse `26.8` อาจเป็นผลจาก **`Query Condition Cache`** (`use_query_condition_cache = 1` default) หรือ OS Page Cache ต้องปิด cache และดู `EXPLAIN indexes = 1` ประกอบเสมอ

### คำถามที่ผู้เรียนมักถาม (Q&A สำรอง)
- **Q: เวลาดู `system.query_log` ทำไมเพิ่งรันคิวรีเสร็จแล้วหาไม่เจอ?**  
  **A:** ClickHouse buffer log ไว้ใน RAM ก่อน flush ลงตาราง (ปกติทุก ~7.5 วินาที) เวลาเดโมหรือตรวจทันทีให้รัน `SYSTEM FLUSH LOGS;` ก่อน
- **Q: `toStartOfHour(event_time)` กับ `GROUP BY` ทำให้ Primary Index ใช้ไม่ได้ไหม?**  
  **A:** การใช้ฟังก์ชันใน `SELECT` / `GROUP BY` ไม่กระทบ Primary Index สิ่งที่กระทบคือเงื่อนไขใน `WHERE` ซึ่งควรเขียนให้อยู่ในรูปช่วงเวลาตรง ๆ เช่น `event_time >= ...`

### Checkpoint · ท้ายบท
- **คำถาม:** จากผลลัพธ์ของ `EXPLAIN indexes = 1` ด้านล่าง บรรทัดไหนที่บอกว่าคิวรีนี้กำลังอ่านข้อมูลเกินจำเป็น และเพราะอะไร?
  ```text
  ReadFromMergeTree (shopflow.events_v2)
  Indexes:
    PrimaryKey
      Condition: true
      Parts: 2/2
      Granules: 245/245
  ```
- **เกณฑ์ผ่าน:** ผู้เรียนชี้บรรทัด `Condition: true` และ `Granules: 245/245` ได้ และอธิบายได้ว่าเงื่อนไข `WHERE` ไม่ตรงกับ prefix ของ `ORDER BY (event_type, toDate(event_time), user_id)` จึง prune granule ไม่ได้เลย (Full Scan)

---

## รวมลิงก์อ้างอิง (ClickHouse Official Documentation)
- [LIMIT BY Clause](https://clickhouse.com/docs/sql-reference/statements/select/limit-by)
- [Aggregate Function Combinators](https://clickhouse.com/docs/sql-reference/aggregate-functions/combinators)
- [Aggregate Function: uniq / uniqExact](https://clickhouse.com/docs/sql-reference/aggregate-functions/reference/uniq)
- [Parametric Aggregate Functions (windowFunnel, quantiles, topK)](https://clickhouse.com/docs/sql-reference/aggregate-functions/parametric-functions)
- [Window Functions](https://clickhouse.com/docs/sql-reference/window-functions)
- [EXPLAIN Statement](https://clickhouse.com/docs/sql-reference/statements/explain)
- [Query Condition Cache](https://clickhouse.com/docs/operations/query-condition-cache)
- [System Table: system.query_log](https://clickhouse.com/docs/reference/system-tables/query_log)

ถัดไป: [M05 · Joins & Enrichment](M05-joins.md)
