# M11 — Deploying a ClickHouse Cluster

**Session:** Day 2 · 10:20–11:15 (55 นาที — Lab 4: ใช้ compose สำเร็จรูป, ผู้เรียนทำ `ON CLUSTER` + ตั้ง setting 3 ระดับของ M10 + kill replica)
**รูปแบบ:** lab-driven + checklist

## Objective (วัดผลได้)
deploy 2 shard × 2 replica + Keeper × 3 ได้ และยืนยันว่า replication ทำงานจริง

## Prerequisite
M8 (topology), M10 (config precedence และ `config.d/` — เรียนก่อนหน้านี้แล้ว)

## เนื้อหา

1. **โครงสร้าง node**
   - แต่ละ node: `clickhouse-server` + `clickhouse-keeper` (หรือแยกเครื่อง)
   - Keeper ต้องเป็นเลขคี่ (3 หรือ 5) เพื่อ quorum พร้อม `server_id` และ `raft_configuration` ที่ตรงกันทุกโหนด
   - ไม่ควร colocate Keeper กับ server ที่ workload หนักมาก
2. **ไฟล์ที่ต้องเตรียมต่อ node**
   - `compose/config/cluster-2x2.xml` — `remote_servers` (cluster topology), `zookeeper` endpoints (3 ตัว), `distributed_ddl`, และ `macros` (`{shard}`, `{replica}` จาก env)
   - `compose/config/keeper-1..3.xml` — `server_id` (1/2/3) + `raft_configuration` สำหรับ Raft quorum
   - `users.d/` — profile
3. **ลำดับการขึ้นระบบ**
   1. Keeper 3 โหนดขึ้นก่อนและมี Raft quorum (`mntr` / `ruok`)
   2. server ทุกตัวต่อ Keeper ได้ (`system.zookeeper` ทดสอบ)
   3. `ON CLUSTER` สร้าง database/table
   4. Distributed table ชี้ไป local tables
   5. ทดสอบ write/read/failover
4. **ทางเลือก deployment & OS Production Tuning**
   - Docker Compose — สำหรับ workshop และ dev (ใช้รุ่น `26.8` LTS)
   - VM + package — ตรงไปตรงมา พร้อม **Linux OS Tuning Checklist** (disable swap/THP, ตั้ง `noatime`, file descriptor limits, NVMe/XFS หรือ ext4)
   - *1 สไลด์ภาพรวม / Reading:* **Official ClickHouse Kubernetes Operator** (`ClickHouseCluster`/`KeeperCluster` CRDs), Altinity Operator, และ ClickHouse Cloud (`SharedMergeTree`)
5. **สิ่งที่มักพังตอน deploy**
   - Keeper ไม่มี `raft_configuration` → รันแยกเป็น 3 standalone ไม่เกิด quorum
   - macro ไม่ตรง → replica path ชนกัน → `Replica already exists`
   - `internal_replication` ไม่ตั้ง → เขียนซ้ำทุก replica
   - firewall ปิด port `9000`/`9009` (inter-server replication HTTP) หรือ `9010` (HTTPS) / `9234` (Keeper Raft)
   - disk เต็มจาก `system.query_log` ที่ไม่ตั้ง TTL

## Lab 4 (55 นาที) — deploy checklist
1. ตรวจไฟล์ config สำเร็จรูปใน `compose/config/` (`cluster-2x2.xml`, `keeper-1..3.xml`)
2. `make up-cluster` → ตรวจ `system.clusters`, `system.replicas`, `system.zookeeper`
3. `ON CLUSTER` สร้างตาราง + Distributed (`make lab4`)
4. **วัดผล M10:** ทดลองตั้ง setting 3 ระดับ (`config/profile`, `SET` ระดับ session, `SETTINGS` ระดับ query) แล้วตรวจผลใน `system.settings`
5. insert → query ข้าม shard → kill replica → ตรวจ catch-up

Checkpoint: `system.replicas` แสดง `is_readonly = 0` และ queue drain จนเป็น 0

## Misconceptions
- ต้องมี Keeper 1 ตัวต่อ shard — ไม่, quorum 3 ตัวรับได้ทั้ง cluster
- Distributed table ต้องสร้างทุก node ด้วยมือ — ใช้ `ON CLUSTER`
- replication sync ทันทีที่ insert — async

## สื่อที่ต้องเตรียม
- `compose/cluster-2x2.yml` + `compose/config/cluster-2x2.xml` + `compose/config/keeper-1..3.xml`
- checklist 1 หน้า: up → verify → test failover

## ถ้าเวลาขาด
แจก cluster ที่รันไว้แล้ว ให้ผู้เรียนแค่ verify + query (ข้ามการสร้าง config)
