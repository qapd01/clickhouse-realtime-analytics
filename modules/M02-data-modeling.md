# M2 — Data Modeling for Analytics

**Session:** Day 1 · 11:35–12:15 (40 นาที) + Lab 2 (40 นาที)
**รูปแบบ:** talk + lab A/B benchmark

## Objective (วัดผลได้)
เลือก ORDER BY และ PARTITION BY ให้ 3 query pattern พร้อมเหตุผลด้าน cardinality/granule ได้

## Prerequisite
M1 (ต้องเข้าใจ granule และ sparse index ก่อน)

## เนื้อหา

1. **เลือกชนิดข้อมูลให้ถูก**
   - ตัวเลขเล็กใช้ `UInt8/16/32` ไม่ใช่ `Int64` ทั้งหมด
   - `LowCardinality(String)` สำหรับคอลัมน์ cardinality ต่ำ (< ~10k ค่า)
   - เลี่ยง `Nullable` — มีต้นทุน (null map แยกไฟล์) และใช้ใน `ORDER BY` ไม่ได้โดย default (ต้องเปิด `allow_nullable_key = 1` ซึ่งไม่แนะนำ)
   - เก็บ timestamp เป็น `DateTime`/`DateTime64` ไม่ใช่ String
   - **`JSON` data type รุ่นใหม่ (Production-ready ตั้งแต่ `25.3+`):** parse ตอน `INSERT` และแยกเก็บ subcolumn แบบ columnar แท้ รองรับ type hints และ query ด้วย dot-notation เร็วกว่าเก็บ JSON ใน `String`
2. **ORDER BY vs PRIMARY KEY (Sparse Primary Index)**
   - `PRIMARY KEY` ต้องเป็น prefix ของ `ORDER BY` (ปกติใช้ตัวเดียวกัน)
   - หลักการเรียง: คอลัมน์ที่กรองบ่อยที่สุด + cardinality ต่ำ→สูง หรือตามรูปแบบ filter จริง (คอลัมน์ equality ก่อน range scan มัก prune ได้ดีกว่า)
   - ORDER BY ไม่ unique — ถ้าต้อง dedupe ต้องเลือก engine เฉพาะทาง
3. **PARTITION BY**
   - ใช้เมื่อต้องการ TTL / DROP เร็ว / ย้าย tier — **ไม่ใช่**ตัวเร่ง query หลัก
   - **ห้าม** partition ด้วย cardinality สูง (เช่น `user_id`) → part ระเบิด
   - ปกติ partition รายเดือน (`toYYYYMM`) หรือรายวันสำหรับข้อมูลมหาศาล
4. **ตระกูล MergeTree เฉพาะทาง**
   - `ReplacingMergeTree(ver)` — dedupe เก็บแถวล่าสุดตาม sorting key
   - `SummingMergeTree` / `AggregatingMergeTree` — รวมค่าระหว่าง merge
   - *Optional / Reading:* `CoalescingMergeTree` (`25.6+`) — รวมค่าที่ไม่ใช่ `NULL` ล่าสุดของแต่ละคอลัมน์ (ข้อยกเว้น: คอลัมน์ที่ไม่ใช่ key **ต้องเป็น `Nullable`** และต้องอ่านด้วย `FINAL`)
5. **Compression Codecs** (สอนที่นี่ที่เดียว)
   - General-purpose: `LZ4` (default, เร็ว), `ZSTD(1..3)` (สมดุลขนาด vs CPU)
   - Specialized: `Delta`/`DoubleDelta` (timestamp/monotonic), `T64` (integer ช่วงแคบ), `Gorilla` / `ALP` (float); ใส่ codec ผิดคอลัมน์ → compression แย่ลง
   - *Optional:* `ZXC` (asymmetric)
6. **Denormalization vs Star Schema**
   - ClickHouse ถูกออกแบบให้เป็น wide table — join แพงกว่าเก็บซ้ำ
   - เก็บ dimension ซ้ำใน fact table ถ้า dimension เปลี่ยนช้า
   - เปลี่ยน ORDER BY ทีหลัง = rewrite ทั้งตาราง (เหตุผลที่ M2 ต้องมาก่อน M3)

## Lab 2 (40 นาที) — Schema A/B
dataset ชุดเดียวกับ Lab 1
1. ตาราง A (`events_naive`): `ORDER BY (event_time)` + `String` ปกติ
2. ตาราง B (`events_tuned`): `ORDER BY (event_type, user_id, event_time)` + `LowCardinality` + `CODEC`
3. query เดียวกัน 3 แบบ (filter by type+time / by user / aggregate ทั้งช่วง) โดยใส่ **`SETTINGS use_query_condition_cache = 0`** เพื่อไม่ให้ cache ใน `26.8` ทำให้ผลรอบ 2 เพี้ยน
4. วัด `read_rows`, `elapsed`, `memory_usage` จาก `system.query_log`
5. `EXPLAIN indexes = 1` ดู granule ที่ถูก prune

Checkpoint: อธิบายว่าทำไมแบบที่ชนะชนะ (อ้าง granule ที่อ่านจริง ไม่ใช่ความรู้สึก)

## Misconceptions
- ORDER BY ยิ่งใส่หลายคอลัมน์ยิ่งดี — จริงแค่เมื่อตรง query
- partition ยิ่งละเอียดยิ่งเร็ว — ตรงข้ามถ้า part เกิน limit
- Nullable "ปลอดภัยกว่า" — ต้นทุนจริงและใช้ใน `ORDER BY` ไม่ได้โดย default (ต้องเปิด `allow_nullable_key = 1`)

## สื่อที่ต้องเตรียม
- ตาราง A/B พร้อมข้อมูลโหลดไว้ล่วงหน้า (ประหยัดเวลา lab)
- query 3 แบบ + checkpoint SQL
- ตารางสรุป codec ที่ควรใช้กับ type ไหน

## ถ้าเวลาขาด
ตัด codec ออก (ยกไป M9), เหลือ ORDER BY + partition
