# M1 — Architecture: Part / Merge / Sparse Index

**Session:** Day 1 · 09:45–10:35 (50 นาที) + Lab 1 (45 นาที)
**รูปแบบ:** talk + diagram + lab

## Objective (วัดผลได้)
อธิบายวงจร INSERT → part → merge ได้ และคาดการณ์จำนวน part จากลำดับ insert ได้ก่อนรัน lab

## Prerequisite
M0

## เนื้อหา

1. **Anatomy ของตาราง MergeTree & โครงสร้างชื่อ Part**
   - Table = ชุดของ part ที่ immutable (ชื่อ part เช่น `202601_1_9_2_11` = `partition_minBlock_maxBlock_level_mutation`)
   - **Wide vs Compact Part:** ถ้า bytes/rows ต่ำกว่า `min_bytes_for_wide_part` (10 MB) / `min_rows_for_wide_part` (0) → **Compact** (`data.bin` รวมไฟล์เดียว + `.mrk3`); ใหญ่กว่านั้น → **Wide** (แยก `.bin` ต่อคอลัมน์ + `.mrk` / `.mrk2` เมื่อเปิด adaptive granularity)
   - 1 INSERT = 1 part (หรือมากกว่า ถ้า insert ใหญ่เกิน `max_insert_block_size`)
   - *Optional / Reading (1 สไลด์):* **Packed Storage (`25.10+`)** เป็น opt-in (`min_bytes/rows/level_for_full_part_storage` default `0` = Full) ช่วยลดจำนวนไฟล์ (ห้าม downgrade หลังเปิดใช้)
2. **Partition vs Part vs Granule (Adaptive Granularity)**
   - Partition = หน่วย logical (มักเป็นเดือน/วัน) สำหรับ TTL และ DROP
   - Part = หน่วย physical ที่เกิดจาก insert
   - Granule = block อ่านขั้นต่ำ (`index_granularity = 8192` แถว + **Adaptive Granularity** `index_granularity_bytes = 10485760` = 10 MiB; ใช้ mark file `.mrk2` สำหรับ Wide / `.mrk3` สำหรับ Compact)
3. **Sparse primary index**
   - เก็บ 1 entry ต่อ granule ใน `primary.idx` → index เล็กมาก อยู่บน RAM ตลอด
   - กลไกค้นหา: **Binary search** (คอลัมน์แรกของ `ORDER BY`) vs **Generic exclusion search** (คอลัมน์ถัดไป — อธิบายด้วยภาพสั้น ๆ)
   - ต้องโหลดทั้ง granule เข้า memory เวลาอ่าน → เลือก ORDER BY ให้ตรง query; ไม่ unique, ไม่ enforce constraint
   - หมายเหตุเดโม `EXPLAIN indexes = 1` บน `26.8`: ใส่ `SETTINGS use_query_condition_cache = 0, use_skip_indexes_on_data_read = 0` เพื่อให้เห็นผลของ primary index ล้วน ๆ
4. **Background merge**
   - Merge รวม part เล็กเป็นใหญ่, ลบ duplicate ตาม engine; ระหว่าง merge query ยังอ่านได้จาก snapshot
   - Merge ไม่ใช่ merge-on-read — INSERT แล้ว SELECT เห็นทันที
   - *Optional / Reading:* Horizontal vs Vertical Merge (`enable_vertical_merge_algorithm = 1`, ทำงานเมื่อ >= `131072` แถว เพื่อประหยัด RAM)
5. **Part explosion**
   - insert ทีละแถวถี่ ๆ → part สะสมจนเกิน limit → `Too many parts`
   - ค่า default: `parts_to_throw_insert = 3000`, `parts_to_delay_insert = 1000` (ต่อ partition); เช็คจะทำงานเมื่อ part เฉลี่ยเล็กกว่า `max_avg_part_size_for_too_many_parts` (1 GiB)
   - ใน Lab ใช้ `SYSTEM STOP MERGES` หรือปรับ `parts_to_throw_insert` ต่ำลงเพื่อให้เห็นอาการจริงในไม่กี่วินาที
   - แก้: multi-row insert, batch ใหญ่ขึ้น, `async_insert = 1` (**ห้ามแก้ด้วย `OPTIMIZE TABLE`**)
6. **อ่านสถานะจริงจาก system tables**
   - `system.parts` — จำนวน part, bytes, rows, `part_type`
   - `system.merges` — merge ที่กำลังทำ
   - `system.part_log` — ประวัติ insert/merge
   *(หมายเหตุ: Compression Codecs ย้ายไปสอนที่เดียวใน M02 เพื่อลดความซ้ำซ้อน)*

## Lab 1 (45 นาที)
dataset: generated events 5–10M แถว
1. สร้างตาราง `ENGINE = MergeTree ORDER BY (event_time, user_id) PARTITION BY toYYYYMM(event_time)`
2. insert 1 แถว × 200 ครั้ง → นับ part
3. insert 200 แถว × 1 ครั้ง → นับ part อีกครั้ง
4. เทียบ + ดู `system.merges` ระหว่าง compile

Checkpoint: **ทำนายจำนวน part ก่อนรัน** แล้วเทียบผลจริง

## Misconceptions
- merge เป็น background ไม่ใช่ merge-on-read
- ORDER BY ไม่ใช่ B-tree PK — เป็น sparse index และไม่ unique
- INSERT ไม่ใช่ transaction — ไม่มี rollback
- DELETE/UPDATE ต้อง rewrite part ทั้งก้อน (ต่อ M6)

## สื่อที่ต้องเตรียม
- diagram: part anatomy + granule
- script generate events (5–10M แถว, reproducible)
- checkpoint query สำเร็จรูป

## ถ้าเวลาขาด
ตัด `system.part_log` ออก, เหลือ `system.parts` + `system.merges`
