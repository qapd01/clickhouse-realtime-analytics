# M0 · ClickHouse และ Real-time Analytics

**Day 1 · 09:00–09:45 · 45 นาที (บรรยาย + แบบสำรวจ + Lab L0)**  
**สภาพแวดล้อม Lab:** ClickHouse `26.8` (LTS) บน Docker Compose (`make up-1`)  
เอกสารชุดนี้จัดทำสำหรับผู้สอน (ใช้เป็นบทพูด สไลด์ และคู่มือคุมคลาส) และผู้เรียน (ใช้อ่านทบทวนพร้อมลิงก์อ้างอิงทางการ)

---

## เป้าหมายการเรียนรู้ (Learning Objectives)

เมื่อจบ M00 ผู้เรียนจะสามารถ:
1. อธิบายได้ว่าการเก็บข้อมูลแบบ **Columnar Storage** และการประมวลผลแบบ **Vectorized Execution** ช่วยให้ query เชิงวิเคราะห์เร็วขึ้นและประหยัด I/O/พื้นที่ดิสก์ได้อย่างไร
2. แยกความแตกต่างระหว่าง **Data Freshness** (ความสดของข้อมูล) กับ **Query Latency** (เวลาประมวลผล query) ได้ถูกต้อง
3. ตัดสินใจเลือกได้ว่างานลักษณะใดเหมาะกับ **ClickHouse (OLAP)** และงานลักษณะใดควรใช้ **OLTP** หรือระบบอื่น พร้อมให้เหตุผลเชิงสถาปัตยกรรม

---

## ตารางคุมเวลา (Run-of-Show · 45 นาที)

| เวลา | หัวข้อ / บนจอ | กิจกรรมและบทบาทผู้สอน |
|---|---|---|
| 09:00–09:05 | **Opening Hook:** ยอดซื้อรายนาทีแยกช่องทาง | ตั้งโจทย์สมมติเรื่อง dashboard 15 นาทีล่าสุด แยกคำว่า "ข้อมูลมาช้า" ออกจาก "query ช้า" |
| 09:05–09:10 | **Baseline Quiz (5 ข้อ)** | ให้ผู้เรียนตอบก่อนเฉลย เก็บสัญญาณว่าผู้เรียนคุ้น SQL และโครงสร้าง storage แค่ไหน |
| 09:10–09:20 | **L0 · First Contact & Inspection** | ทดสอบต่อ ClickHouse ผ่าน terminal, รัน query แรกบน `numbers(6)` และดู metadata |
| 09:20–09:30 | **Deep Dive:** ทำไม ClickHouse ถึงเร็ว? | วาด Row vs Column, อธิบาย Column Pruning, Compression (LZ4/ZSTD), 3-Layer Pruning และ Vectorized/SIMD |
| 09:30–09:40 | **Use Cases & Architecture Fit** | 4 กลุ่มงานหลักของ ClickHouse + เปรียบเทียบ OLTP vs OLAP ผ่าน 4 สถานการณ์จริง |
| 09:40–09:45 | **Misconceptions + Checkpoint + ส่งต่อ M01** | ล้างความเข้าใจผิดที่พบบ่อย, ตรวจ Checkpoint 2 ข้อ และตั้งคำถามนำเข้าสู่ M01 |

> **แผนสำรองหากเวลาขาด (เหลือ < 35 นาที):** ย่อช่วงสถานการณ์เหลือ 2 เคส (ยอดซื้อ vs ตัดสต็อก) และให้ผู้เรียนรัน L0 เฉพาะ query `numbers(6)` เพื่อเก็บเวลา 5 นาทีสุดท้ายไว้ทำ Checkpoint

---

## 1. Opening Hook · แยก "ความสด" ออกจาก "ความเร็ว" (09:00–09:05)

**ข้อความบนสไลด์:**
> *"ทีม Product ต้องการเห็นยอดซื้อแยกตามช่องทาง (`web` / `app`) ของ 15 นาทีล่าสุดบน Dashboard"*  
> 1. Query นี้ต้องอ่านคอลัมน์อะไรบ้างจากตารางที่มี 30 คอลัมน์?  
> 2. เรายอมให้ข้อมูลล่าสุดมาช้าได้กี่วินาที? และยอมให้หน้าเว็บหมุนรอกี่วินาที?

**บทพูดผู้สอน:**
> "เวลาคนพูดว่า 'อยากได้ Real-time Analytics' มักเหมารวมสองเรื่องเข้าด้วยกัน เรื่องแรกคือ **Data Freshness** — Event เกิดขึ้นที่ฝั่งผู้ใช้แล้วใช้เวลากี่วินาทีกว่าจะถูก ingest จน query มองเห็นได้ เรื่องที่สองคือ **Query Latency** — พอกดเปิด Dashboard แล้ว ClickHouse ใช้เวลากี่มิลลิวินาทีในการคำนวณผลลัพธ์  
> ในบริบทของ ClickHouse คำว่า Real-Time Analytics หมายถึงการที่คิวรีวิเคราะห์ตอบได้ต่ำกว่า 1 วินาที **ในขณะที่ข้อมูลใหม่กำลังไหลเข้าสู่ระบบอย่างต่อเนื่อง** ถ้า Dashboard โหลดเสร็จใน 100 ms แต่ข้อมูลเก่า 10 นาที ปัญหาอยู่ที่ท่อ Ingestion ไม่ใช่ Query Engine"

แหล่งอ้างอิง: [ClickHouse Docs · Real-time analytics](https://clickhouse.com/docs/get-started/use-cases/real-time-analytics)

---

## 2. แบบสำรวจก่อนเรียน · Baseline Quiz (09:05–09:10)

ให้ผู้เรียนตอบทั้ง 5 ข้อในใจหรือยกมือโหวตก่อนเฉลย **ไม่เก็บคะแนน** เพื่อใช้ปรับความลึกของการอธิบายในบทถัดไป

| ข้อ | คำถาม | เฉลยสำหรับผู้สอน | สัญญาณปรับแผนสอน |
|---|---|---|---|
| 1 | Query หา «ยอดซื้อแยกตามช่องทาง» ใช้ `GROUP BY channel` หรือ `ORDER BY channel` เพื่อสร้าง 1 แถวต่อ 1 ช่องทาง? | **`GROUP BY channel`** ใช้จัดกลุ่มเพื่อคำนวณ aggregate ส่วน `ORDER BY` ใช้เรียงลำดับผลลัพธ์เท่านั้น | ถ้าตอบผิดเยอะ ให้ย้ำความต่างระหว่างการจัดกลุ่มกับการเรียงก่อนเข้า M04 |
| 2 | ตารางมี 30 คอลัมน์ Query กรองช่วงเวลาและรวมยอดตามช่องทาง ต้องอ่าน `customer_email` ขึ้นมาด้วยไหม? | **ไม่ต้อง** อ่านเฉพาะ `ts`, `channel`, `amount` (ในระบบ columnar) | ใช้เป็นสะพานเชื่อมเข้าเรื่อง Column Pruning ทันที |
| 3 | Dashboard เปิดใน 100 ms แต่เห็นข้อมูลเก่า 10 นาที ตัวเลขไหนคือ "ความสดของข้อมูล (Freshness)"? | **10 นาที** คือ Data Freshness ส่วน 100 ms คือ Query Latency | ย้ำว่า ClickHouse ถูกออกแบบมาให้รับมือทั้งการเขียนต่อเนื่องและอ่านไว |
| 4 | ตัดสต็อก 1 ชิ้นพร้อมบันทึกคำสั่งซื้อแบบห้ามขายเกินสต็อก เป็นงานแบบไหน? | **OLTP** เพราะเป็นการเปลี่ยนสถานะแบบ transactional (ACID) ที่ต้องรักษาความถูกต้องระดับแถว | ปูทางไปสู่หัวข้อ "เมื่อไหร่ไม่ควรใช้ ClickHouse" |
| 5 | Query สรุปยอดขายทั้งวันต้องอ่านข้อมูลเพียง 1 แถวเสมอ หรืออาจอ่านหลายล้านแถว? | **อ่านหลายแถว** เพื่อนำมา aggregate (เว้นแต่มีตารางสรุปล่วงหน้าอย่าง Materialized View) | เชื่อมไปสู่เหตุผลที่ต้อง scan และ aggregate เร็ว + เกริ่น M07 (MV) |

---

## 3. Lab L0 · First Contact & Inspection (09:10–09:20)

ก่อนเริ่มคลาส ผู้สอนเปิด single-node จากรากโปรเจกต์ด้วย `make up-1` และรอให้ container พร้อมใช้งาน

### ขั้นที่ 1: ตรวจสอบการเชื่อมต่อและเวอร์ชัน
```bash
docker compose -f compose/single-node.yml exec -T clickhouse \
  clickhouse-client --query 'SELECT version(), currentDatabase()'
```
*ผลที่คาด:* แสดงเวอร์ชัน `26.8.x` และ database เริ่มต้น (`default`)

### ขั้นที่ 2: รัน Query แรกด้วย `numbers(6)`
```bash
docker compose -f compose/single-node.yml exec -T clickhouse \
  clickhouse-client --query "
    SELECT
        if(number % 2 = 0, 'web', 'app') AS channel,
        count() AS events,
        sum((number + 1) * 10) AS gross_amount
    FROM numbers(6)
    GROUP BY channel
    ORDER BY channel"
```

**วิธีไล่ผลลัพธ์บนกระดานร่วมกับผู้เรียน:**
- `numbers(6)` สร้างค่า `0, 1, 2, 3, 4, 5` (6 แถว)
- เลขคู่ (`0, 2, 4`) → `'web'`, ยอดเงินคือ `(1*10) + (3*10) + (5*10) = 10 + 30 + 50 = 90`
- เลขคี่ (`1, 3, 5`) → `'app'`, ยอดเงินคือ `(2*10) + (4*10) + (6*10) = 20 + 40 + 60 = 120`

**ผลที่คาด:**
```text
app	3	120
web	3	90
```

### ขั้นที่ 3: (Optional Demo บนจอผู้สอน) ส่องขนาดข้อมูลและการบีบอัด
หากมีตารางที่มีข้อมูลจริงอยู่แล้ว (หรือหลังจบ M01) ให้ผู้สอนเปิดดู `system.columns` เพื่อชี้ให้เห็นว่าแต่ละคอลัมน์ถูกบีบอัดแยกกัน:
```sql
SELECT
    column,
    type,
    formatReadableSize(data_uncompressed_bytes) AS raw_size,
    formatReadableSize(data_compressed_bytes) AS disk_size,
    round(data_uncompressed_bytes / nullIf(data_compressed_bytes, 0), 2) AS ratio
FROM system.columns
WHERE database = currentDatabase() AND table = 'events'
ORDER BY data_compressed_bytes DESC;
```

**Troubleshooting หากเครื่องผู้เรียนมีปัญหาใน L0:**
- *Docker ต่อไม่ได้ / permission denied:* ให้จับคู่ดูกับเพื่อนข้าง ๆ ชั่วคราว หรือดูผลบนจอผู้สอนเพื่อไม่ให้เสียจังหวะคลาส แล้วค่อยแก้สิทธิ์ Docker ช่วงพักเบรก

แหล่งอ้างอิง: [ClickHouse Docs · numbers](https://clickhouse.com/docs/sql-reference/table-functions/numbers), [system.columns](https://clickhouse.com/docs/reference/system-tables/columns), [system.parts](https://clickhouse.com/docs/reference/system-tables/parts)

---

## 4. Deep Dive · ทำไม ClickHouse ถึงเร็ว? (09:20–09:30)

ความเร็วของ ClickHouse ไม่ได้เกิดจากเรื่องเดียว แต่มาจากการออกแบบร่วมกันทั้ง **Storage Layer** และ **Query Processing Layer**:

### 4.1 Row-oriented vs Column-oriented Layout
วาดตารางตัวอย่าง 3 แถว 4 คอลัมน์ (`ts`, `channel`, `amount`, `customer_email`) แล้วเทียบการจัดเรียงข้อมูลจริงบนดิสก์:

```text
[Row-oriented (เช่น Postgres / MySQL)]
Block 1: [ts₁ | web | 10 | a@x.com] [ts₂ | app | 20 | b@x.com] [ts₃ | web | 30 | c@x.com]
→ อ่านเฉพาะ amount ต้องดึงทั้งแถว (รวม email ที่ไม่ได้ใช้) เข้ามาใน memory/cache ด้วย

[Column-oriented (ClickHouse)]
ts.bin:             [ts₁, ts₂, ts₃]
channel.bin:        [web, app, web]
amount.bin:         [10, 20, 30]
customer_email.bin: [a@x.com, b@x.com, c@x.com]
→ Query ถามแค่ channel กับ amount ก็เปิดอ่านเฉพาะ 2 ไฟล์นี้ ข้าม ts กับ email ไปเลย
```

```mermaid
flowchart LR
    Q["Query: SELECT channel, sum(amount) FROM events"] --> P1["ข้าม ts.bin"]
    Q --> P2["อ่าน channel.bin"]
    Q --> P3["อ่าน amount.bin"]
    Q --> P4["ข้าม customer_email.bin"]
    P2 --> V["Vectorized Engine (Blocks + SIMD + Multi-core)"]
    P3 --> V
    V --> R["ผลลัพธ์รวมยอด"]
```

### 4.2 กลไกฝั่ง Storage Layer
1. **Column Pruning (ลด Disk I/O และ Memory Bandwidth):**  
   ตาราง analytics ในงานจริงมักมี 30–200 คอลัมน์ แต่ dashboard มักใช้แค่ 3–5 คอลัมน์ การแยกเก็บตามคอลัมน์ทำให้ข้ามคอลัมน์ที่ไม่เกี่ยวไปเลย  
   - *คำถามชวนคิด:* "ถ้าผู้ใช้เขียน `SELECT * FROM events LIMIT 100` เรายังได้ประโยชน์จาก Column Pruning ไหม?" → *ไม่ครับ เพราะ `*` บังคับให้อ่านทุกคอลัมน์*
2. **Data Homogeneity & Compression:**  
   ค่าชนิดเดียวกันวางเรียงติดกันทำให้บีบอัดได้ดีมาก ค่าเริ่มต้นใน OSS คือ **LZ4** (แตกไฟล์เร็วมาก) และรองรับ **ZSTD** (บีบอัดแน่นกว่า) รวมถึง codec เฉพาะทาง (`Delta`, `DoubleDelta`, `Gorilla`, `ALP`, `T64`) ซึ่งจะลงรายละเอียดใน M01
3. **Lock-free Immutable Writes & 3-Layer Data Pruning:**  
   ทุก `INSERT` เขียนเป็น Data Part ใหม่ ไม่ล็อกข้อมูลเดิมและไม่บล็อก `SELECT` ขณะอ่านจะตัดข้อมูลทิ้งได้ 3 ชั้นคือ **Sparse Primary Index**, **Projections** และ **Data Skipping Indexes** รวมถึงผลักงานหนัก (dedup, pre-aggregation, TTL) ไปทำตอน Merge เบื้องหลัง

### 4.3 กลไกฝั่ง Query Processing Layer
1. **Vectorized Query Execution & Runtime SIMD:**  
   แทนที่จะประมวลผลทีละ 1 แถวแบบ Iterator Model (ซึ่งเกิด function-call overhead และ CPU cache miss สูง) ClickHouse ส่งข้อมูลเป็น **Blocks / Vectors** ขนาดหลายพันจนถึงหลักหมื่นแถว (เช่น `max_block_size` ~65,505 แถว) ทำให้ลูปคำนวณพอดีกับ L1/L2 CPU cache และเลือกชุดคำสั่ง **SIMD** ที่ดีที่สุดของ CPU ขณะรันไทม์
2. **Parallelism & Specialized Hash Tables:**  
   แตก Query Plan เป็นหลายเลนขนานตามจำนวนแกน CPU (แต่ละเลนอ่านช่วงข้อมูลไม่ซ้ำกัน) และเลือกใช้โครงสร้าง Hash Table ที่คอมไพล์ไว้เฉพาะชนิดข้อมูล/ขนาดของคีย์ (มากกว่า 30 รูปแบบ) เพื่อให้ `GROUP BY` ทำงานเร็วที่สุด

แหล่งอ้างอิง: [ClickHouse Docs · What is ClickHouse?](https://clickhouse.com/docs/get-started/about/intro), [Why is ClickHouse so fast?](https://clickhouse.com/docs/get-started/about/why-clickhouse-is-so-fast), [Distinctive Features](https://clickhouse.com/docs/get-started/about/distinctive-features), [Compression in ClickHouse](https://clickhouse.com/docs/data-compression/compression-in-clickhouse)

---

## 5. Use Cases & Architecture Fit · เลือกฐานข้อมูลให้ถูกงาน (09:30–09:40)

### 5.1 4 กลุ่มงานหลักตาม ClickHouse Documentation
- **Real-Time Analytics:** User-facing dashboards, live leaderboards, fraud/e-commerce ที่ต้องตอบ sub-second ขณะข้อมูลไหลเข้าต่อเนื่อง
- **Observability (ClickStack / OpenTelemetry):** เก็บ Logs, Metrics, Traces รวมในที่เดียว บีบอัดดีกว่า Inverted-index document store และลบตามอายุด้วย Native TTL
- **Modern Data Warehousing & Lakehouse:** อ่าน Parquet บน S3/GCS และคิวรี Apache Iceberg / Delta Lake ควบคู่ dbt
- **AI & Agentic Analytics:** รองรับ high-concurrency query จาก AI agents และ Vector Similarity Index (`HNSW`) ร่วมกับ SQL filter  
*(หมายเหตุสำหรับผู้สอน: ในคลาสนี้เราจะเน้น Self-Managed OSS เป็นหลัก และชี้ความต่างกับ ClickHouse Cloud เฉพาะจุดที่เกี่ยวข้อง เช่น `ReplicatedMergeTree` vs `SharedMergeTree`)*

### 5.2 เปรียบเทียบ OLTP vs OLAP (ClickHouse)
| มิติเปรียบเทียบ | OLTP (เช่น PostgreSQL / MySQL) | OLAP (ClickHouse) |
|---|---|---|
| **เป้าหมายหลัก** | บันทึก/แก้ไขสถานะธุรกิจให้ถูกต้อง (ACID) | วิเคราะห์/สรุปผลข้อมูลจำนวนมหาศาลอย่างรวดเร็ว |
| **ลักษณะ Query** | อ่าน/เขียนทีละ 1–10 แถว (Point Lookup, Short Tx) | Scan หลักล้าน–พันล้านแถว เพื่อ `GROUP BY` / `COUNT` / `SUM` |
| **รูปแบบการเขียน** | Insert/Update/Delete ทีละแถวความถี่สูง | Append-heavy แบบ Batch (หลายพัน–แสนแถวต่อครั้ง) |
| **Constraints & ACID** | มี Unique PK, Foreign Key, Full ACID Transaction | **ไม่มี** Foreign Key, **ไม่บังคับ** Unique, **ไม่มี** OLTP Multi-statement Transaction เต็มรูปแบบ |
| **จุดอ่อน** | Scan หลายร้อยล้านแถวเพื่อ aggregate ช้า | Update/Delete รายแถวถี่ ๆ แพง และ Sparse Index ไม่ได้ออกแบบมาเพื่อ single-row point lookup แข่ง B-Tree |

### กิจกรรมวิเคราะห์สถานการณ์ (ให้ผู้เรียนตอบก่อนเฉลย)
1. **Dashboard ยอดซื้อ 15 นาทีล่าสุดแยกตามช่องทาง:** → **ใช้ ClickHouse** (อ่านไม่กี่คอลัมน์, scan ช่วงเวลา, aggregate ไว)
2. **ระบบตัดสต็อกสินค้าและสร้าง Order:** → **ใช้ OLTP** (ต้อง lock/transaction ป้องกันสต็อกติดลบ, ใช้ FK/Unique)
3. **ระบบวิเคราะห์ Access Log หา Endpoint ที่ Error พุ่งหลัง Deploy:** → **ใช้ ClickHouse** (ข้อมูล append อย่างเดียว ปริมาณมหาศาล กรองเวลาและ group by)
4. **ระบบ CMS เก็บข้อมูลโปรไฟล์ผู้ใช้ 50,000 คน แก้ไขบ่อย:** → **ใช้ OLTP** (ข้อมูลน้อยมาก แก้ไขรายแถวบ่อย Postgres ตัวเดียวจบและดูแลง่ายกว่า)

แหล่งอ้างอิง: [ClickHouse Docs · Real-time analytics](https://clickhouse.com/docs/get-started/use-cases/real-time-analytics), [ClickHouse Engineering · What is OLAP?](https://clickhouse.com/resources/engineering/what-is-olap)

---

## 6. Misconceptions, Q&A และ Checkpoint (09:40–09:45)

### ความเข้าใจผิดที่พบบ่อย (Misconceptions)
- **เข้าใจผิด:** *"ClickHouse คือ MySQL/Postgres ที่เร็วกว่า เอามาแทนกันได้เลย"*  
  **ความจริง:** คนละงานกัน ClickHouse ไม่มี Foreign Key, ไม่บังคับ Unique และไม่เหมาะกับ transaction แก้ไขรายแถวถี่ ๆ
- **เข้าใจผิด:** *"Columnar store อ่านทั้งแถวไม่ได้"*  
  **ความจริง:** อ่านได้ แต่ถ้าตารางมี 100 คอลัมน์แล้วสั่ง `SELECT *` จะต้องประกอบข้อมูลจาก 100 สตรีมคอลัมน์ ทำให้สูญเสียจุดแข็งเรื่อง Column Pruning
- **เข้าใจผิด:** *"`COUNT(*)` ใน ClickHouse เร็วเพราะนับจาก cache"*  
  **ความจริง:** `MergeTree` เก็บจำนวนแถวของแต่ละ part ไว้ใน metadata (`count.txt`) อยู่แล้ว เมื่อ `SELECT count() FROM table` แบบไม่มี `WHERE` จึงตอบจาก metadata ได้แทบจะทันที

### คำถามที่ผู้เรียนมักถาม (Q&A สำรอง)
- **Q: ถ้ามีข้อมูลอยู่แล้วแต่อยากแก้สถานะบางแถว เช่น Order ถูก Cancel ทำอย่างไร?**  
  **A:** มีหลายวิธีใน ClickHouse เช่น `ReplacingMergeTree`, Lightweight `DELETE` (`_row_exists`), หรือ `Patch Parts` (Lightweight `UPDATE`) แต่มีต้นทุนฝั่งอ่าน/เขียนต่างกัน เราจะวัดและเทียบกันจริงใน **M06**
- **Q: ข้อมูลขนาดไหนถึงควรเริ่มใช้ ClickHouse?**  
  **A:** ถ้าข้อมูลหลักหมื่น–แสนแถวและ query ไม่ซับซ้อน OLTP เดิมมักเพียงพอ แต่ถ้าเริ่มแตะหลักสิบล้าน–พันล้านแถว หรือต้องการความเร็วระดับ sub-second บนข้อมูล log/event ที่โตตลอดเวลา ClickHouse จะเห็นความต่างชัดเจน

### Checkpoint · ท้ายบท (5 นาที)
1. **คำถาม:** ถ้า query ใช้แค่ `ts`, `channel`, `amount` จากตาราง 30 คอลัมน์ การเก็บแบบ columnar ช่วยประหยัดตรงไหนบ้าง?  
   *เกณฑ์ผ่าน:* อธิบายได้ว่าอ่านเฉพาะ 3 คอลัมน์ที่ต้องใช้ (ลด Disk I/O) และบีบอัดข้อมูลชนิดเดียวกันได้ดีกว่า
2. **คำถาม:** ยกตัวอย่าง 1 งานที่เหมาะกับ ClickHouse และ 1 งานที่ *ไม่ควร* ใช้ ClickHouse พร้อมเหตุผล  
   *เกณฑ์ผ่าน:* โยงเหตุผลเข้ากับ pattern การอ่าน/เขียนหรือความต้องการ transaction/consistency ได้ถูกต้อง

**คำถามส่งต่อ M01:**  
> *"เมื่อกี้เราเห็นว่า ClickHouse อ่านเร็วมากเวลา query — แต่พอเราส่ง event เข้าไปเขียนเรื่อย ๆ ClickHouse จัดเก็บข้อมูลเหล่านั้นลงดิสก์เป็นไฟล์หน้าตาแบบไหน และจัดการยังไงไม่ให้ไฟล์แตกเป็นเสี่ยง ๆ?"*

---

## รวมลิงก์อ้างอิง (ClickHouse Official Documentation)
- [What is ClickHouse?](https://clickhouse.com/docs/get-started/about/intro)
- [Why is ClickHouse so fast?](https://clickhouse.com/docs/get-started/about/why-clickhouse-is-so-fast)
- [Distinctive Features of ClickHouse](https://clickhouse.com/docs/get-started/about/distinctive-features)
- [Real-time analytics use case](https://clickhouse.com/docs/get-started/use-cases/real-time-analytics)
- [What is OLAP? (ClickHouse Engineering)](https://clickhouse.com/resources/engineering/what-is-olap)
- [Compression in ClickHouse](https://clickhouse.com/docs/data-compression/compression-in-clickhouse)
- [Table Function: numbers](https://clickhouse.com/docs/sql-reference/table-functions/numbers)
- [System Table: system.columns](https://clickhouse.com/docs/reference/system-tables/columns)
- [System Table: system.parts](https://clickhouse.com/docs/reference/system-tables/parts)

ถัดไป: [M01 · MergeTree, Parts และ Sparse Primary Index](M01-mergetree.md)
