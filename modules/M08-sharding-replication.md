# M8 — Sharding & Replication

**Session:** Day 2 · 09:10–09:50 (40 นาที) + Lab 4 10:20–11:15 (55 นาที, ร่วมกับ M10/M11)
**รูปแบบ:** talk + diagram + lab

## Objective (วัดผลได้)
อธิบายการกระจาย query บน Distributed table ได้ และออกแบบ topology 2 shard × 2 replica พร้อมเหตุผลการเลือก shard key

## Prerequisite
M1 (part), แนะนำ M7 ก่อนเล็กน้อย

## เนื้อหา

1. **Shard vs Replica — คนละเรื่อง**
   - shard = แบ่งข้อมูล (horizontal partition) → เพิ่ม capacity
   - replica = สำเนา (copy) → เพิ่ม availability + read throughput
   - replication ≠ sharding
2. **Engines ที่ต้องรู้**
   - `Distributed` — **ไม่เก็บข้อมูล** เป็น view ที่ route query ไป shard
   - `ReplicatedMergeTree` — replication ผ่าน Keeper (Raft)
   - `ReplicatedReplacingMergeTree` ฯลฯ — ผสมกันได้
3. **ClickHouse Keeper**
   - แทน ZooKeeper, ต้องมี quorum (แนะนำ 3 node)
   - เก็บ metadata: replica list, part log, DDL queue
4. **DDL บน cluster**
   - `CREATE TABLE ... ON CLUSTER cluster_name`
   - `ReplicatedMergeTree('/clickhouse/tables/{shard}/name', '{replica}')` — macro จาก config
   - `internal_replication = true` ใน Distributed — เขียนลง replica เดียวต่อ shard
5. **Distributed query pattern**
   - `GLOBAL JOIN` เมื่อ join กับตาราง distributed
   - `GROUP BY` รวมที่ initiator — ระวัง memory
   - `distributed_group_by_no_merge = 1` เมื่อ group by shard key
6. **Consistency & Resharding Reality**
   - replication เป็น async — replica ตามหลังได้; ดู `system.replicas`: `absolute_delay`, `queue_size`; `insert_quorum` สำหรับ strong-ish consistency (แลกกับ latency)
   - **Resharding Reality:** ClickHouse **ไม่ auto-rebalance** เมื่อเพิ่ม shard ใหม่ — ต้องคุมการเขียนใหม่ด้วย `<weight>` ใน `remote_servers` หรือย้ายข้อมูลเก่าด้วย `DETACH`/`ATTACH PARTITION`
7. **OSS Self-Managed vs ClickHouse Cloud (1 สไลด์ภาพรวม 2–3 นาที)**
   - Self-managed ใช้ `ReplicatedMergeTree` (replica คุยกันตรง + local disk) vs ClickHouse Cloud ใช้ `SharedMergeTree` (แยก Object Storage กับ Compute) — แค่เทียบภาพรวมเพื่อตอบคำถาม ไม่ลงลึก

## Lab 4 (50 นาที)
2 shard × 2 replica + Keeper × 3 ด้วย docker-compose
1. `ON CLUSTER` สร้างตารางและ Distributed
2. insert ที่ shard 1 → query ผ่าน Distributed เห็นครบ
3. `GLOBAL JOIN` เทียบกับ join ปกติ
4. `docker stop` replica 1 ตัว → insert → start → ดู queue drain

Checkpoint: insert ที่ shard 1 แล้วอ่านเจอจาก node อื่นได้ (พร้อมอธิบายว่าทำไม)

## Misconceptions
- Distributed table เก็บข้อมูล — ไม่
- shard key เปลี่ยนทีหลังได้ง่าย — ต้อง redistrib ข้อมูล
- replica เงียบ = ข้อมูลครบแล้ว — ต้องดู `absolute_delay`
- Keeper ตัวเดียวพอ — ไม่มี quorum เมื่อ node ล่ม

## สื่อที่ต้องเตรียม
- compose 2×2 + keeper ×3 (ทดสอบแล้วบนเครื่องผู้เรียนจริง)
- diagram: query routing + replication path
- cluster สำรองที่เตรียมไว้สำหรับคนที่ Docker มีปัญหา

## ถ้าเวลาขาด
ย่อ Lab 4 เป็น cluster ที่เตรียมไว้ให้ต่อ (`make up-cluster`), ตัด GLOBAL JOIN demo
