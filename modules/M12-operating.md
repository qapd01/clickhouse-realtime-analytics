# M12 — Operating & Maintaining

**Session:** Day 2 · 13:30–14:05 (35 นาที) + Lab 6 Incident drill 14:05–14:50 (45 นาที) + Production readiness 15:05–15:30 (25 นาที) + Quiz 10 ข้อ/Q&A/Capstone 15:30–16:00 (30 นาที)
**รูปแบบ:** talk + incident drill + quiz

## Objective (วัดผลได้)
วินิจฉัย 4 อาการจาก system table ได้: too many parts, replica lag, memory limit, stuck mutation

## Prerequisite
M1, M8, M10

## เนื้อหา

1. **Observability — system tables ที่ต้องรู้**
   - `system.query_log` — query ที่ช้า, read_rows, memory_usage, exception
   - `system.processes` — query ที่กำลังรัน (ดูตอนระบบค้าง)
   - `system.parts` / `system.part_log` — part count, merge activity
   - `system.replicas` — `absolute_delay`, `queue_size`, `is_readonly`
   - `system.mutations` — `is_done`, `latest_fail_reason`
   - `system.merges`, `system.errors`, `system.asynchronous_metrics`
2. **Prometheus / Grafana**
   - endpoint `:9363/metrics` — ต้องเปิด block `<prometheus>` ใน config.xml ก่อน (ปิดไว้เป็น default)
   - metric ที่ต้องเฝ้า: `ClickHouseMetrics_Query`, `ReadonlyReplica`, `MaxPartCountForPartition`, `DelayedInserts`, `MemoryTracking`
   - alert ขั้นต่ำ 5 ตัว: replica readonly, part count สูง, merge lag, disk %, query p99
3. **Incident playbook — 3 อาการหลัก (+ Handout Runbook)**
   - **Too many parts** → `system.parts` นับต่อ partition → ลด insert rate / เพิ่ม batch / เปิด `async_insert` / ตรวจ partition key ที่ cardinality สูง (**ห้ามแก้ด้วย `OPTIMIZE TABLE ... FINAL`** เพราะซ้ำเติม merge/I/O)
   - **Replication lag / Replica Read-Only** → `system.replicas` (`absolute_delay`, `is_readonly`) → ตรวจ network, disk IO, Keeper health, merge backlog; กู้คืนด้วย `SYSTEM RESTART REPLICA` หรือ `SYSTEM RESTORE REPLICA` (กรณี Keeper metadata หาย)
   - **Memory limit exceeded** → `system.query_log.memory_usage` หา query ต้นเหตุ → ลด `max_threads`, ใช้ `grace_hash`/`partial_merge` join, เพิ่ม limit หรือแตก query
   - *แจกเป็น Handout / Cheat sheet:* Production Troubleshooting SQL Cookbook (top memory/CPU queries, active merges, stuck mutations, detached parts)
4. **Capacity planning**
   - disk: uncompressed × compression ratio (~0.1–0.3) + merge headroom (~2×)
   - RAM: join/aggregation working set, mark cache
   - CPU: parallel merge + query threads
   - กติกา: เตรียม headroom 30% ก่อน scale
5. **Maintenance & Zero-Downtime Rolling Upgrade (แจกเป็น Runbook Handout)**
   - TTL สำหรับ `system.query_log` / `system.part_log`
   - ตรวจ part count และ merge backlog รายสัปดาห์
   - **Zero-Downtime Rolling Upgrade (ลำดับที่ถูกต้องตาม Docs):** อัปเกรด **`clickhouse-server` ทีละ replica จนครบทั้งคลัสเตอร์ก่อน** (drain traffic → upgrade → ยืนยัน `is_readonly = 0`) แล้วค่อยพิจารณาอัปเกรด `clickhouse-keeper` ทีหลัง (ไม่จำเป็นต้องอัปพร้อมกัน) + **กฎความเข้ากันได้ 1 ปี (2 LTS):** ห้ามรัน node ต่างรุ่นเกิน 1 ปีในคลัสเตอร์เดียวกัน

## Lab 6 (40 นาที) — incident drill
seed 4 เคส (`incidents/seed-incidents.sh`), ผู้เรียนวินิจฉัยจาก system table ก่อนเปิดใบ้
1. **Too many parts** (`incidents.too_many_parts` — merges stopped + 60 single-row inserts)
2. **Memory limit exceeded** (query ที่กิน RAM เกิน `max_memory_usage` — ดูใน `system.query_log`)
3. **Stuck mutation** (`incidents.stuck_mutation` — mutation ค้างเพราะ `SYSTEM STOP MERGES` ดูใน `system.mutations`)
4. **Replica lag** (รันบน `cluster-2x2`: stop `ch-s1-r2` + insert ฝั่ง `ch-s1-r1` → ดู `system.replicas`)

Checkpoint: เขียน "symptom → system table → root cause → fix" 4 บรรทัดต่อเคส

## Misconceptions
- ระบบช้า = ต้องเพิ่ม RAM — ต้องหา query ต้นเหตุก่อน
- `OPTIMIZE TABLE ... FINAL` แก้ `Too many parts` ได้ — ผิด, ซ้ำเติม I/O และ merge backlog
- replica lag เกิดจาก network เท่านั้น — มักมาจาก merge/IO
- restart แก้ได้ทุกอย่าง — ซ่อน root cause และทำให้ queue ยิ่งค้าง

## สื่อที่ต้องเตรียม
- incident cards 4 ใบ (symptom + hint 2 ระดับ + เฉลย)
- seed scripts ที่ reproducible
- dashboard ตัวอย่าง (Grafana JSON) ถ้ามี

## ถ้าเวลาขาด
เหลือ 2 เคส (too many parts + memory) — ครอบ misconception หลักได้
