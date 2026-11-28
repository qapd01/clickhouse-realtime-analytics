# M5 — Joins & Enrichment

**Session:** Day 1 · 14:35–14:55 (20 นาที)
**รูปแบบ:** talk + demo gotcha

## Objective (วัดผลได้)
เลือก join vs dictionary vs denormalize ตามขนาด dimension และชี้ memory risk ได้

## Prerequisite
M1, M2, M4

## เนื้อหา

1. **กลไก JOIN & Disk Spilling**
   - ส่วนใหญ่เป็น hash join — ตารางฝั่งขวาถูกโหลดเข้า memory (ไม่มี index nested loop แบบ RDBMS)
   - ฝั่งขวาใหญ่เกิน RAM → เปลี่ยน `join_algorithm` เป็น **`grace_hash`** หรือ **`partial_merge`** เพื่อ spill ลงดิสก์ลดโอกาส OOM
   - *Optional / Reference:* `ASOF JOIN` (จับคู่ค่าใกล้เคียงบน time-series เช่น `t.time >= q.time`; มีข้อจำกัดไม่รองรับบาง spilling algorithm)
2. **`join_use_nulls` — gotcha ที่เจอบ่อยสุด**
   - default = `0` → ค่าที่ไม่ match ได้ `0` หรือ `''` ไม่ใช่ `NULL` ทำให้ `LEFT JOIN` ให้ผลผิดแบบเงียบ ๆ
   - แก้: `SET join_use_nulls = 1` ใน session/query
3. **Distributed join**
   - join กับ Distributed table ต้องใช้ `GLOBAL JOIN` ไม่งั้นจะ join เฉพาะ shard ท้องถิ่น (และระวัง query amplification)
   - ราคา: ส่งตารางขวาไปทุก shard
4. **Dictionary**
   - เหมาะ dimension เล็ก–กลางที่เปลี่ยนช้า (ประเทศ, SKU, mapping); โหลดเข้า RAM, ใช้ `dictGet()` เร็วกว่า join มาก (แหล่งข้อมูล: table, HTTP, file, Redis; มี `LIFETIME` auto-refresh)
   - *Optional / Reference:* `Join` Table Engine สำหรับเก็บ hash table พร้อม lookup ใน RAM
5. **Denormalize**
   - ทางที่ ClickHouse แนะนำที่สุดสำหรับ analytics
   - เก็บ dimension ซ้ำใน fact table เพื่อลดต้นทุน join ตอน query
6. **Memory risk**
   - join ที่ฝั่งขวาใหญ่ → `Memory limit exceeded`
   - ดู `system.query_log.memory_usage` และ `max_memory_usage`, ปรับ `join_algorithm` ให้ spill ลงดิสก์เมื่อจำเป็น

## Demo (2 นาที)
`LEFT JOIN` ที่ได้ `0` แทน `NULL` → เปิด `join_use_nulls=1` แล้วเห็นผลเปลี่ยน

## Checkpoint
ให้ 2 เคส (dimension 1 พันแถว vs 50 ล้านแถว) ถามว่าเลือกวิธีไหนและเพราะอะไร

## Misconceptions
- join ใน ClickHouse ช้าเสมอ — ไม่จริง แต่ช้ากว่า denormalize ในภาระส่วนใหญ่
- `LEFT JOIN` ให้ NULL เหมือน SQL ปกติ — ไม่ใช่ถ้าไม่ตั้ง `join_use_nulls`
- dictionary ต้องรีเฟรชเองเสมอ — มี `LIFETIME` ให้ auto-refresh

## สื่อที่ต้องเตรียม
- ตาราง dimension 2 ขนาด + query เทียบ 3 วิธี
- สไลด์ตารางเทียบ join / dictionary / denormalize

## ถ้าเวลาขาด
ตัด dictionary ออก เหลือ join + gotcha + denormalize
