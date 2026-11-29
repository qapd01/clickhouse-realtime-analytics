# M7 — Views & Materialized Views

**Session:** Day 1 · 15:35–16:00 (25 นาที — MV + `-State`/`-Merge` + demo "MV เงียบ") + Day 2 · 11:45–12:45 Lab 5 (60 นาที)
**รูปแบบ:** talk + demo + lab (lab หลักอยู่ Day 2 ก่อนพักกลางวัน)

## Objective (วัดผลได้)
ออกแบบ Incremental MV ด้วย `-State`/`-Merge` ได้ และอธิบายข้อจำกัดเรื่อง trigger/backfill/delete ได้

## Prerequisite
M2 + M4 (MV = query + target table จึงต้องมี modeling และ SQL แล้ว)

## เนื้อหา (โฟกัส 25 นาทีท้าย Day 1 เฉพาะข้อ 1–4)

1. **View vs Materialized View**
   - Normal View / Parameterized View (`{param:Type}`) = query ที่บันทึกไว้ ไม่เก็บข้อมูล
   - Incremental MV = **insert trigger** ไม่ใช่ cache และไม่ refresh ตอน SELECT
2. **สองรูปแบบของ Incremental MV**
   - `MV TO target_table` — เขียนลงตารางปลายทาง (**แนะนำ**)
   - `MV (engine)` — เก็บผลในตัวเอง (เก่ากว่า, จำกัดกว่า)
3. **State functions**
   - `AggregatingMergeTree` + `sumState/sumMerge`, `uniqState/uniqMerge`
   - `SimpleAggregateFunction(sum, UInt64)` — ง่ายกว่า ใช้เมื่อ aggregate เป็น idempotent (sum, min, max)
   - อ่านต้องใช้ `-Merge`: `SELECT sumMerge(s) FROM ... GROUP BY ...`
4. **ข้อจำกัดที่ทำให้เจ็บ (Production Traps)**
   - MV ทำงานเฉพาะเมื่อ insert ผ่าน **source table** — insert ข้าม source MV ไม่ทำงาน (บั๊กที่เจอบ่อยใน prod)
   - **MV ไม่ propagate `UPDATE` / `DELETE` / `DROP PARTITION`** จาก source table ไปยัง target table
   - ไม่ backfill อัตโนมัติ — ต้อง `INSERT SELECT` เอง; และ `POPULATE` มี race (ข้อมูลที่ insert ระหว่างสร้าง MV หายได้)
   - Cascading MV (MV ซ้อน MV) = debug ยากมาก
5. **Reading / Reference (ไม่สอนใน 25 นาทีนี้ แจกเป็นเอกสารอ่านเพิ่ม)**
   - **Projections vs MV:** Projection อยู่ในตารางเดียวกัน ให้ optimizer เลือกใช้เอง (เหมาะกับตารางเดียว ไม่ต้องดูแลตารางแยก)
   - **Data Skipping Indexes & `text` Inverted Index:** `minmax`, `set`, `bloom_filter` และ `TYPE text(tokenizer = splitByNonAlpha)` + `hasToken`/`hasPhrase`
   - **Optional / Cut (ตาม `course-outline.md`):** Refreshable Materialized Views (`REFRESH EVERY`, `system.view_refreshes`) และ Caching Layers (Mark/Query/Query Condition Cache)

## Lab 5 (60 นาที, Day 2 · 11:45–12:45 — เตรียม compose/producer สำเร็จรูป, TTL/backfill เป็น stretch)
source → raw MergeTree → MV `TO` agg table → dashboard query *(stretch: TTL + backfill)*
1. recap สั้น ๆ โครงสร้าง `-State`/`-Merge` (5–10 นาที)
2. สร้าง raw + MV + `AggregatingMergeTree`
3. insert ผ่าน raw → เห็นผลใน agg
4. insert ตรงเข้า agg (ข้าม raw) → พิสูจน์ว่า MV ไม่ทำงาน
5. *Stretch:* เพิ่ม TTL + backfill ด้วย `INSERT SELECT` (ผู้เรียนที่เสร็จก่อนสามารถไปพักกลางวันก่อนได้)

Checkpoint: ผล MV ตรงกับ query ตรงหรือไม่ เพราะอะไร และถ้าลบแถวใน raw แล้ว agg เปลี่ยนไหม

## Misconceptions
- MV คือ cache ที่ refresh เอง — ไม่ใช่
- MV backfill ให้อัตโนมัติ — ไม่
- ลบ/แก้แถวใน source table แล้ว MV อัปเดตตาม — ไม่ propagate `UPDATE`/`DELETE`/`DROP PARTITION`
- `POPULATE` ปลอดภัย — มี race
- อ่าน agg table ได้เลยไม่ต้อง `-Merge` — ได้ตัวเลขผิด

## สื่อที่ต้องเตรียม
- SQL ตัวอย่าง MV ครบชุด (raw / mv / agg / query)
- demo "MV เงียบ" — insert ข้าม source

## ถ้าเวลาขาด
สอน concept 15 นาที + demo, ให้ Lab 5 เป็น homework
