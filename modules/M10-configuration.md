# M10 — Configuring ClickHouse

**Session:** Day 2 · 09:50–10:05 (15 นาที — Config layers + precedence; ส่วนลงมือตั้ง setting 3 ระดับวัดผลใน Lab 4)
**รูปแบบ:** talk (RBAC/TLS เป็น reading)

## Objective (วัดผลได้)
แก้ setting ที่ระดับ query / user / profile และอธิบายลำดับ precedence ได้ พร้อมเข้าใจโครงสร้าง `config.d/` ก่อนลงมือ deploy cluster

## Prerequisite
M8 (เห็นบริบท cluster แล้ว และต้องเรียนก่อน M11)

## เนื้อหา

1. **ไฟล์ config สำคัญ**
   - `/etc/clickhouse-server/config.xml` — server-level (ports, paths, cluster topology, storage)
   - `/etc/clickhouse-server/users.xml` — user, profile, network
   - `config.d/*.xml` และ `users.d/*.xml` — override แบบไม่แก้ไฟล์หลัก (**แนะนำ**)
   - `<include_from>` สำหรับใช้ไฟล์ร่วมกันหลาย node
2. **ลำดับ precedence ของ setting**
   - Server Default → Profile → Default Roles → User → Session (`SET`) → Query (`SETTINGS` ในคำสั่ง)
   - หลังชนะหน้าเสมอ — debug ให้เริ่มจากระดับล่างสุด; ดูค่าปัจจุบันใน `system.settings`
3. **Profiles ที่ควรมี**
   - `default` — ผู้ใช้ทั่วไป
   - `readonly` — `readonly=1`, จำกัด `max_execution_time`
   - `etl` — `max_memory_usage` สูง, `async_insert`
   - `dashboard` — `max_threads` ต่ำ, `max_execution_time` สั้น
4. **Resource limits ที่ต้องตั้งจริง**
   - `max_memory_usage` (per query), `max_memory_usage_for_user`, `max_server_memory_usage`
   - **`max_server_memory_usage_to_ram_ratio = 0.9`** (Cgroup-aware สำคัญมากบน Docker/K8s) และ `max_threads_min_free_memory_per_thread` (`26.5+`)
   - `max_threads`, `max_execution_time`, `max_result_rows`, `max_concurrent_queries`
5. **SQL-Driven RBAC & Production Security (ระดับ pattern/checklist)**
   - **SQL-Driven Access Control:** `CREATE USER`, `CREATE ROLE`, `CREATE SETTINGS PROFILE`, `CREATE ROW POLICY` (multi-tenant isolation) — **ข้อควรระวัง: ห้ามจัดการ user เดียวกันทั้งใน `users.xml` และ SQL พร้อมกัน**
   - **TLS/SSL Ports บน Production:** HTTPS `8443`, Native TLS `9440`, Inter-server replication HTTPS **`9010`**, Keeper client TLS `9281`, Keeper Raft TLS **`9444`**
   - *Optional / Cut (ตาม `course-outline.md`):* `CREATE QUOTA` และ `CREATE WORKLOAD` / `CREATE RESOURCE`
6. **99% ของปัญหา config**
   - แก้ users.xml แต่ไม่ reload → `SYSTEM RELOAD CONFIG`
   - ตั้ง memory limit ต่ำกว่า memory ที่ join ต้องใช้
   - ตั้ง `max_threads` สูงเกิน CPU → context switch

## Demo (5 นาที)
`SET max_threads=1` ที่ระดับ query → วัดเวลาก่อน/หลัง บน query เดียวกัน
แล้วแก้ profile แล้ว `SYSTEM RELOAD CONFIG` ให้เห็นว่าไม่ต้อง restart

## Checkpoint
ให้ scenario 3 อัน ถามว่า setting ควรอยู่ระดับไหน (query / user / server)

## Misconceptions
- แก้ config.xml ต้อง restart เสมอ — ส่วนใหญ่ reload ได้
- setting ระดับ query ไม่มีผลจริง — มี และชนะทุกชั้น
- memory limit เป็น per server เท่านั้น — มีทั้ง per query / per user / server

## สื่อที่ต้องเตรียม
- ไฟล์ config ตัวอย่าง 3 profile
- สไลด์ precedence diagram
- demo script: reload + วัดผล

## ถ้าเวลาขาด
ย่อเหลือ precedence + memory limit (2 เรื่องที่ใช้จริงที่สุด)
