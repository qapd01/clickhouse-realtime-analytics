# M4 — SQL for Analytics

**Session:** Day 1 · 14:45–15:20 (รวมกับ M05: talk 20 นาที + exercise 15 นาที)
**รูปแบบ:** talk + live query + in-class exercise

## Objective (วัดผลได้)
เขียน aggregate/window ตอบโจทย์ธุรกิจได้ และอ่าน `EXPLAIN` หา `read_rows`/granules ได้

## Prerequisite
M1, M2

## เนื้อหา

1. **SQL dialect & Idioms ที่ต่างจาก RDBMS**
   - `LIMIT n BY` — top-N ต่อกลุ่มใน query เดียว
   - Array functions: `groupArray`, `arrayJoin`, `arrayMap`
   - `WITH TOTALS`, `WITH ROLLUP`/`CUBE`
   - **Aggregate Function Combinators:** `-If` (`countIf`, `sumIf`), `-State` / `-Merge` (ปูทางไป M7), `-Array`, `-Distinct`
2. **Approximate & Behavioral Analytics Functions**
   - `uniq()` / `uniqCombined()` vs `uniqExact()` — ต่างกันที่ memory และความแม่น
   - `quantile(0.95)(x)`, `topK(n)(x)`
   - Behavioral analytics ในตัว: `windowFunnel()`, `retention()`, `sequenceMatch()`
3. **Window functions**
   - รองรับ `OVER (PARTITION BY ... ORDER BY ...)`
   - ระวัง memory: sort ทั้ง partition
4. **อ่าน EXPLAIN & Query Condition Cache**
   - `EXPLAIN indexes = 1` → ดู granule ที่ถูก prune (ระวัง `use_query_condition_cache = 1` ซึ่งเป็น default ใน `25.3+` ที่อาจทำให้ผล benchmark รอบ 2 เร็วขึ้นจาก cache — ตรวจได้ใน `system.query_condition_cache`)
   - `system.query_log` → `read_rows`, `read_bytes`, `memory_usage`, `ProfileEvents`
   - ตัวชี้วัดหลัก: `read_rows` ควรใกล้จำนวนแถวที่ต้องใช้จริง
5. **Pattern ที่พบบ่อยในงานจริง**
   - Funnel / retention ด้วย `windowFunnel` / `retention`
   - Time-bucketed rollup (`toStartOfHour`)
   - Sessionization ด้วย `runningDifference` / window

## Lab
ต่อยอด Lab 2 — เขียน 3 query ธุรกิจบน schema ที่ชนะ แล้วดู EXPLAIN ก่อน/หลังปรับ

Checkpoint: ชี้บรรทัดที่บอกว่า query อ่านเกินจำเป็น

## Misconceptions
- `uniq` ให้ผลไม่แม่นจึงใช้ไม่ได้ — ผิดในงาน analytics ส่วนใหญ่
- window function เร็วเท่า RDBMS — มักกิน memory มากกว่า
- `SELECT *` ไม่มีผลถ้ามี LIMIT — ยังอ่านทุกคอลัมน์
- รัน query รอบ 2 เร็วขึ้นแปลว่า schema ดี — บน `26.8` อาจเป็นผลจาก **`Query Condition Cache`** (`use_query_condition_cache = 1` default) ต้องปิดก่อน benchmark เสมอ

## สื่อที่ต้องเตรียม
- 3 query โจทย์ธุรกิจ + เฉลย
- ตารางเทียบ uniq variants (memory vs error)

## ถ้าเวลาขาด
รวมเข้า M5 (สอนพร้อม join) — 20 นาทีนี้ยืดหยุ่นที่สุดใน Day 1
