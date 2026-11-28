# M7 — Views & Materialized Views

**Session:** Day 1 · 15:45–16:00 (Incremental MV preview 15 นาที) + Day 2 · 13:05–13:50 Lab 5 (รวม 10-min recap)
**รูปแบบ:** talk + lab (lab หลักอยู่ Day 2)

## Objective (วัดผลได้)
ออกแบบ Incremental MV ด้วย `-State`/`-Merge` ได้, อธิบายข้อจำกัดเรื่อง trigger/backfill/delete ได้ และรู้ว่าเมื่อไหร่ควรดูทางเลือกอื่น (Projection / Skip Index)

## Prerequisite
M2 + M4 (MV = query + target table จึงต้องมี modeling และ SQL แล้ว)

## เนื้อหา (โฟกัส 15 นาทีท้าย Day 1 เฉพาะข้อ 1–4)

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
   - MV ทำงานเฉพาะเมื่อ insert ผ่าน **source table** — insert ข้าม source MV ไม่ทำงาน (บั๊กที่พบบ่อยสุดใน prod)
   - **MV ไม่ propagate `UPDATE` / `DELETE` / `DROP PARTITION`** จาก source table ไปยัง target table
   - ไม่ backfill อัตโนมัติ — ต้อง `INSERT SELECT` เอง; และ `POPULATE` มี race (ข้อมูลที่ insert ระหว่างสร้าง MV หายได้)
   - Cascading MV (MV ซ้อน MV) = debug ยากมาก
5. **Nice-to-have / Reference (แจก handout หรือสรุป 2 นาที ไม่ลงลึกใน 15 นาทีนี้)**
   - **Projections vs MV:** Projection อยู่ในตารางเดียวกัน ให้ optimizer เลือกใช้เอง (เหมาะกับตารางเดียว ไม่ต้องดูแลตารางแยก)
   - **Data Skipping Indexes & `text` Inverted Index:** `minmax`, `set`, `bloom_filter` และ `TYPE text(tokenizer = splitByNonAlpha)` + `hasToken`/`hasPhrase`
   - **Optional / Cut (ตาม `course-outline.md`):** Refreshable Materialized Views (`REFRESH EVERY`, `system.view_refreshes`) และ Caching Layers (Mark/Query/Query Condition Cache)

## Lab 5 (45 นาที, Day 2 — กัน 10 นาทีแรกทำ Live Recap `raw → MV TO agg`)
source → raw MergeTree → MV `TO` agg table → dashboard query + TTL
1. 10-min live recap โครงสร้าง `-State`/`-Merge` (เชื่อมช่วงห่างจาก Day 1)
2. สร้าง raw + MV + AggregatingMergeTree + TTL
3. insert ผ่าน raw → เห็นผลใน agg
4. insert ตรงเข้า agg (ข้าม raw) → พิสูจน์ว่า MV ไม่ทำงาน
5. backfill ด้วย `INSERT SELECT`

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
