# M6 — Mutations: Update & Delete อย่างปลอดภัย

**Session:** Day 1 · 15:20–15:35 (15 นาที — live demo อย่างเดียว)
**รูปแบบ:** live demo + debrief

## Objective (วัดผลได้)
แยกความต่างระหว่าง Heavy Mutation (`ALTER TABLE ... UPDATE/DELETE`) กับ Lightweight `UPDATE`/`DELETE` (Patch Parts / `_row_exists`) และเลือกทางเลือกที่เหมาะกับอัตราการอัปเดตจริงได้

## Prerequisite
M1 (must เข้าใจว่า part เป็น immutable)

## เนื้อหา

1. **ทำไม Heavy Mutation (`ALTER UPDATE/DELETE`) แพง**
   - part เป็น immutable → ต้อง rewrite part ทั้งก้อน
   - mutation เป็น **asynchronous**: คำสั่งตอบกลับทันที งานยังวิ่งอยู่เบื้องหลัง
   - ดูสถานะ: `system.mutations.is_done`, `parts_to_do`
2. **`mutations_sync`**
   - 0 = async (default), 1 = รอ current replica, 2 = รอทุก replica
   - ใช้ตอน test/backfill ที่ต้องการความแน่นอน
3. **Lightweight `DELETE` และ Lightweight `UPDATE` (Patch Parts)**
   - **Lightweight `DELETE`:** `DELETE FROM t WHERE ...` — เขียน mask `_row_exists` ไม่ rewrite ทุกคอลัมน์ (เร็วกว่า `ALTER DELETE`); ยังเป็น mutation และแถวที่ลบยังอยู่บนดิสก์จนกว่า merge จะเก็บกวาด (คุมการรอด้วย `lightweight_deletes_sync`)
   - **Lightweight `UPDATE` (Patch Parts, `enable_lightweight_update = 1` default ใน `26.8`):** `UPDATE t SET col = ... WHERE ...` — เขียน **patch parts** (delta เฉพาะแถวและคอลัมน์ที่แก้) เห็นผลทันทีใน `SELECT` โดยไม่ต้องรอ rewrite part ทั้งก้อน แล้วค่อยรวมตอน background merge (หรือสั่ง `ALTER TABLE t APPLY PATCHES`)
   - **Prerequisite & 3 Production Gotchas ของ Patch Parts:**
     1. ตารางต้องเปิด `enable_block_number_column = 1` และ `enable_block_offset_column = 1` ไว้ล่วงหน้า
     2. คุ้มเฉพาะแก้ **≤ ~10% ของตาราง** และ **Patch Parts ถูกนับรวมใน part limits** (ยิง update ทีละแถวถี่ ๆ → `Too many parts` ได้)
     3. **ขณะมี Patch Part ค้างอยู่ Skipping Index บนคอลัมน์นั้นและ Projections ทั้งหมดของตารางจะไม่ถูกใช้งาน** จนกว่าจะ merge/apply patches
4. **ทางเลือกที่ควรใช้แทนเมื่อต้องอัปเดตถี่**
   - `ReplacingMergeTree(ver)` — เก็บทุก version, อ่านด้วย `FINAL` หรือ `argMax`
   - `CollapsingMergeTree` / `VersionedCollapsingMergeTree` — เก็บ sign `+1`/`-1`
   - `ALTER TABLE ... DELETE WHERE` / `DROP PARTITION` สำหรับลบเป็นชุดใหญ่ครั้งคราว
   - *Optional / Reading:* `CoalescingMergeTree` (`25.6+`) — สำหรับ partial column update (คอลัมน์ที่ไม่ใช่ key ต้องเป็น `Nullable` + อ่านด้วย `FINAL`)
5. **ค่าใช้จ่ายจริง**
   - mutation บนตารางใหญ่ = อ่าน+เขียนใหม่ทั้ง part
   - หลาย mutation พร้อมกันจะ queue กัน
   - หลีกเลี่ยง mutation ถี่ต่อแถวเดียว — ออกแบบ schema ใหม่แทน

## Demo (5 นาที)
1. `ALTER TABLE ... UPDATE` แล้ว SELECT ทันที → ยังเห็นค่าเดิม
2. เปิด `system.mutations` ดู `is_done`
3. เทียบกับ `ReplacingMergeTree` + `FINAL` ที่ให้ผลถูกต้องทันทีหลัง merge

## Checkpoint
โจทย์: "ต้องอัปเดตสถานะ order ทุกนาที 10 ล้านแถว/วัน ควรทำอย่างไร" → คำตอบที่ต้องการ: ไม่ใช้ heavy mutation หรือ lightweight `UPDATE` ถี่ ๆ, ใช้ `ReplacingMergeTree` หรือ MV แทน

## Misconceptions
- `ALTER TABLE ... UPDATE` = `UPDATE` แบบ RDBMS — ไม่ใช่, เป็น async และ rewrite part ทั้งก้อน
- Lightweight `UPDATE` (Patch Parts) ใช้แทน OLTP update ถี่ ๆ ได้ — ไม่ได้, นับรวม part limit และปิด Skipping Index/Projections ระหว่างค้าง merge
- `ALTER DELETE` / Lightweight `DELETE` คืนพื้นที่ทันที — ไม่, รอ merge
- mutation เร็วถ้ามี index — index ไม่ช่วยเรื่อง rewrite

## สื่อที่ต้องเตรียม
- ตารางตัวอย่าง + mutation 2-3 อันให้รัน
- สไลด์ timeline: คำสั่งตอบกลับ vs งานเสร็จ

## ถ้าเวลาขาด
ย่อเป็น demo 10 นาที ตัด CollapsingMergeTree
