# M0 — Orientation & Mental Model

**Session:** Day 1 · 09:00–09:45 (45 นาที)
**รูปแบบ:** talk + baseline quiz + lab L0 (first contact)

## Objective (วัดผลได้)
อธิบายได้ว่าทำไม columnar + scan/aggregate เร็ว และระบุงานที่ไม่เหมาะกับ ClickHouse ได้ 1 อย่าง

## Prerequisite
ไม่มี — ต้องผ่าน env check (Docker ต่อ ClickHouse ได้) ก่อนเข้าเนื้อหา

## เนื้อหา

1. **ClickHouse คืออะไร (รุ่นอ้างอิง: `26.8` LTS)** — column-oriented OLAP database, C++, เน้น scan + aggregate บนข้อมูลปริมาณมาก
2. **Columnar vs row-based & Engine Layers**
   - Row store อ่านทั้งแถว → เหมาะ OLTP point lookup
   - Column store อ่านเฉพาะคอลัมน์ที่ query ใช้ (Column Pruning) → เหมาะ scan/aggregate
   - Storage layer: Lock-free writes, Data Homogeneity → compression สูง (`LZ4`/`ZSTD`), 3-layer Data Pruning
   - Query layer: Vectorized block execution, Runtime SIMD, Parallel lanes, 30+ Hash Table implementations
3. **Real-time analytics use cases (4 กลุ่มหลักทางการ)**
   - Real-time Analytics & Product/User-facing dashboards
   - Observability: logs, metrics, traces
   - Data Warehousing & BI
   - Machine Learning / GenAI & Feature Store (เสริมภาพรวม)
4. **เมื่อไหร่ *ไม่ควร* ใช้**
   - OLTP: transaction หลาย statement, row update ถี่, point lookup ความถี่สูง
   - ต้อง strong consistency / foreign key / unique constraint
   - ข้อมูลน้อยมาก (หลักแสนแถว) — Postgres พอ
5. **baseline quiz 5 ข้อ** — วัดพื้น prior knowledge ก่อนสอน (ไม่เก็บคะแนน)

## Lab
**L0 first contact (15 นาที)** — query snapshot ที่เตรียมไว้, ดู `system.parts`, `system.columns`, compression ratio
Checkpoint: "ทำไม `COUNT(*)` ถูกกว่า `SELECT *`"

## Misconceptions
- ClickHouse ไม่ใช่ "MySQL ที่เร็วกว่า" — ไม่มี transaction, ไม่มี FK
- columnar ไม่ได้แปลว่าอ่านช้าเวลาต้องการทั้งแถว — แค่ไม่ใช่จุดแข็ง

## สื่อที่ต้องเตรียม
- สไลด์เปรียบเทียบ row vs column layout (ภาพ block diagram)
- dataset snapshot + query ตัวอย่าง 5 ข้อ
- baseline quiz 5 ข้อ (multiple choice, ไม่เก็บคะแนน)

## ถ้าเวลาขาด
ย่อ use case เหลือ 3 ตัวอย่าง, ตัด IoT/ad-tech ออก

## ถัดไป
M1 — Architecture: part / merge / sparse index (ต้องมี M0 ก่อนทุกเรื่อง)
