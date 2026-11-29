# M12 · Operating, Incident Drill, Production Readiness & Capstone

**Day 2 · 13:30–16:00 · 135 นาทีสอนจริง** (Operating 35 นาที + Lab 6 Incident Drill 45 นาที + พัก 15 นาที + Production Readiness 25 นาที + Quiz & Capstone 30 นาที · + Buffer 16:00–16:30)  
**สภาพแวดล้อม Lab:** ClickHouse `26.8` (LTS) บน Docker Compose (`make up-1` สำหรับเคส 1–3 และ `make up-cluster` สำหรับเคส 4)  
เอกสารชุดนี้จัดทำสำหรับผู้สอน (ใช้เป็นบทพูด สไลด์ คู่มือคุม Incident Drill และเฉลยข้อสอบ) และผู้เรียน (ใช้เป็น Runbook และโจทย์ Take-home Capstone)

---

## เป้าหมายการเรียนรู้ (Learning Objectives)

เมื่อจบ M12 ผู้เรียนจะสามารถ:
1. ใช้ `system.*` tables และ Prometheus endpoint (`:9363/metrics`) เพื่อเฝ้าระวังสุขภาพของ ClickHouse และวาง Alert ขั้นต่ำที่จำเป็นใน Production ได้
2. วินิจฉัยและแก้ไข 4 อาการหลักที่พบบ่อยใน Production (**Too many parts**, **Memory limit exceeded**, **Stuck mutation**, **Replica lag**) ด้วยหลักฐานจาก system tables โดยไม่ทำซ้ำเติมระบบ
3. วางแผน Production Readiness ได้ครบวงจร: การประเมินขนาด (Sizing), การออกแบบ HA Topology (1 shard × 2–3 replicas ก่อน shard), ลำดับ **Zero-Downtime Rolling Upgrade** ที่ถูกต้อง (`clickhouse-server` ก่อน `clickhouse-keeper`) และ Production Checklist
4. ประเมิน trade-off เชิงสถาปัตยกรรมครอบคลุม M0–M12 ผ่าน Quiz 10 ข้อ และพร้อมลงมือทำ Take-home Capstone ตาม Rubric 4 ด้าน

---

## ตารางคุมเวลา (Run-of-Show · 135 นาทีสอนจริง + พัก 15 นาที)

| เวลา | นาที | หัวข้อ / บนจอ | กิจกรรมและบทบาทผู้สอน |
|---|---|---|---|
| 13:30–14:05 | 35 | **1. Observability & Incident Playbook** | `system.*` tables สำคัญ, เปิด Prometheus `:9363/metrics`, 5 alerts ขั้นต่ำ และแนวทางไล่ Triage |
| 14:05–14:50 | 45 | **2. Lab 6 · Incident Drill (4 เคส)** | รัน `seed-incidents.sh` → ให้ผู้เรียนจับคู่วินิจฉัยจาก `system.*` ก่อนเปิดใบ้ → สรุป 4 บรรทัดต่อเคส |
| 14:50–15:05 | 15 | *พักเบรกบ่าย* | — |
| 15:05–15:30 | 25 | **3. Production Readiness** | Sizing heuristics, HA topology, Rolling Upgrade Order, Official K8s Operator และ Go-Live Checklist |
| 15:30–15:50 | 20 | **4. Final Quiz (10 ข้อ Trade-off)** | ทำข้อสอบสถานการณ์ 10 ข้อ (10 นาที) + เฉลยและถกเหตุผลร่วมกัน (10 นาที) |
| 15:50–16:00 | 10 | **5. แนะนำ Take-home Capstone & ปิดคอร์ส** | อธิบายโจทย์ 90 นาที, สิ่งที่ต้องส่ง 6 อย่าง, Rubric 4 ด้าน + Q&A (มี Buffer 16:00–16:30) |

> **แผนสำรองหากเวลาขาด (เหลือ < 110 นาที):** ย่อ Lab 6 เหลือ 3 เคสบน single-node (ตัดเคส 4 `repl_lag` เป็น live demo 5 นาที) และคงเวลาทำ Quiz 10 ข้อท้ายคาบไว้ครบ 20 นาที เพราะเป็นหลักฐานวัดผลหลักของคอร์ส

---

## 1. Observability · `system.*` Tables และ Prometheus (13:30–14:05)

**ข้อความบนสไลด์:**
> **กฎข้อที่ 1 ของ ClickHouse Ops: อย่าเดา — ถาม `system.*` ก่อนเสมอ**
> ClickHouse เก็บทุกอย่างตั้งแต่ query history, active parts, merge backlog ไปจนถึง replication queue ไว้ใน `system.*` tables ที่คิวรีด้วย SQL ได้ทันที

### 1.1 ตาราง `system.*` ที่ต้องเปิดดูเป็นประจำ

| ตาราง | ใช้ดูอะไร? | คอลัมน์สำคัญที่ต้องจำ |
|---|---|---|
| `system.parts` | จำนวน Active Parts, ขนาดบีบอัด/ไม่บีบอัด ต่อตารางและ Partition | `database`, `table`, `partition`, `active`, `rows`, `bytes_on_disk` |
| `system.merges` | Background Merge ที่กำลังทำงานอยู่ตอนนี้ (ดูว่าติดคอขวดหรือเปล่า) | `table`, `progress`, `elapsed`, `num_parts`, `memory_usage`, `is_mutation` |
| `system.mutations` | สถานะ Heavy Mutation (`ALTER UPDATE`/`DELETE`) ที่ยังทำไม่เสร็จหรือพัง | `table`, `mutation_id`, `command`, `parts_to_do`, `is_done`, `latest_fail_reason` |
| `system.replicas` | สุขภาพของ `ReplicatedMergeTree` ทุกตารางบน Node นี้ | `is_readonly`, `absolute_delay`, `queue_size`, `inserts_in_queue`, `merges_in_queue` |
| `system.replication_queue` | รายการงาน (GET_PART, MERGE_PARTS, MUTATE_PART) ที่ค้างในคิวของ Replica | `table`, `type`, `num_tries`, `last_exception`, `postpone_reason` |
| `system.query_log` | ประวัติ Query ย้อนหลัง (ช้า, กิน RAM, เกิด Exception) | `type`, `event_time`, `query_duration_ms`, `read_rows`, `memory_usage`, `exception_code` |
| `system.processes` | Query ที่กำลังรันอยู่ *ณ วินาทีนี้* (ใช้ดูตอนระบบค้างหรือ RAM พุ่ง) | `query_id`, `user`, `elapsed`, `read_rows`, `memory_usage`, `query` |
| `system.metrics` | ตัวเลข Instantaneous Metrics ณ ปัจจุบัน (คู่กับ `system.asynchronous_metrics` และ `system.errors`) | `metric`, `value`, `description` |

### 1.2 แผนผังการไล่ Triage เมื่อเกิด Incident

```mermaid
flowchart TD
    S["ได้รับ Alert / ผู้ใช้แจ้งปัญหา"] --> Q1{"อาการหลักคืออะไร?"}
    Q1 -- "INSERT พัง / Too many parts" --> T1["เช็ค system.parts + system.merges<br/>ห้ามสั่ง OPTIMIZE FINAL!"]
    Q1 -- "Query พัง / OOM / ช้า" --> T2["เช็ค system.processes (สด)<br/>หรือ system.query_log (ย้อนหลัง, code 241)"]
    Q1 -- "UPDATE/DELETE ไม่เสร็จ" --> T3["เช็ค system.mutations (is_done = 0)<br/>+ system.merges"]
    Q1 -- "ข้อมูลระหว่าง Replica ไม่ตรง / Read-Only" --> T4["เช็ค system.replicas<br/>+ system.replication_queue + Keeper"]
```

### 1.3 Prometheus Endpoint (`:9363/metrics`)

**บทพูดผู้สอน:**
> "ใน Production เราไม่ได้มานั่งรัน SQL เฝ้าหน้าจอตลอดเวลาครับ ClickHouse มี Prometheus exporter มาให้ในตัวที่พอร์ต **`9363/metrics`** แต่มีจุดที่คนพลาดบ่อยมากคือ **ใน `config.xml` มาตรฐานของ ClickHouse มันถูกปิดไว้เป็น Default** เราต้องสร้างไฟล์ config เพิ่มเข้าไปใน `config.d/` แบบใน [`compose/config/prometheus.xml`](file:///home/i3oss/Projects/self_study/clickhouse-realtime-analytics/compose/config/prometheus.xml) ครับ"

```xml
<!-- compose/config/prometheus.xml -->
<clickhouse>
  <prometheus>
    <endpoint>/metrics</endpoint>
    <port>9363</port>
    <metrics>true</metrics>
    <events>true</events>
    <asynchronous_metrics>true</asynchronous_metrics>
  </prometheus>
</clickhouse>
```

**5 Alert ขั้นต่ำที่ควรตั้งตั้งแต่วันแรกบน Grafana / Alertmanager:**
1. **Replica Read-Only:** `ClickHouseMetrics_ReadonlyReplica > 0` (Severity: Critical — เขียนไม่ได้แล้ว มักเกิดจาก Keeper หลุดหรือดิสก์มีปัญหา)
2. **Part Count สูงผิดปกติ:** `ClickHouseAsyncMetrics_MaxPartCountForPartition > 300` (เตือนล่วงหน้าก่อนชน `parts_to_delay_insert = 1000` และ `parts_to_throw_insert = 3000`)
3. **Delayed / Rejected Inserts:** `ClickHouseMetrics_DelayedInserts > 0`
4. **Memory Pressure:** `ClickHouseMetrics_MemoryTracking` เข้าใกล้ 80% ของ `max_server_memory_usage`
5. **Disk Usage & Query Latency:** พื้นที่ดิสก์ > 75% (ต้องเผื่อ merge headroom) และ Query p99 พุ่งผิดปกติ (รวมถึง `ClickHouseMetrics_Query` ค้างสูง)

---

## 2. Lab 6 · Incident Drill — 4 เคสจริง (14:05–14:50 · 45 นาที)

> **ไฟล์ที่เกี่ยวข้อง:** [`incidents/seed-incidents.sh`](file:///home/i3oss/Projects/self_study/clickhouse-realtime-analytics/incidents/seed-incidents.sh), [`labs/06-incident-drill/starter.sql`](file:///home/i3oss/Projects/self_study/clickhouse-realtime-analytics/labs/06-incident-drill/starter.sql), [`labs/06-incident-drill/solution.sql`](file:///home/i3oss/Projects/self_study/clickhouse-realtime-analytics/labs/06-incident-drill/solution.sql), [`labs/06-incident-drill/checkpoint.sql`](file:///home/i3oss/Projects/self_study/clickhouse-realtime-analytics/labs/06-incident-drill/checkpoint.sql)

### กติกาคุมคลาส (Mixed-Skill Pairing)
- ให้จับคู่ **Query Owner** + **Cluster Owner** (สลับบทบาทจาก Lab 5)
- **ห้ามเปิดเฉลยก่อน 10 นาที** — ให้ใช้ `labs/06-incident-drill/starter.sql` ไล่หาต้นเหตุเองก่อน
- ให้ผู้เรียนเขียนสรุปส่ง 4 บรรทัดต่อเคส: **`อาการ → ตารางที่เช็ค → ต้นเหตุ → วิธีแก้`**

### ขั้นเตรียมความพร้อม (Seed Incidents)
```bash
# เคส 1–3 บน single-node (ch-single)
make seed-incidents
# หรือรันตรง: bash incidents/seed-incidents.sh ch-single

# เคส 4 (Replica Lag) บน cluster-2x2
make seed-incidents-cluster
# หรือรันตรง: bash incidents/seed-incidents.sh ch-s1-r1 --with-replica-lag
```

---

### เคส 1: `incidents.too_many_parts` (60 Active Parts, Merges Stopped)
- **สิ่งที่ `seed-incidents.sh` ทำ:** สั่ง `SYSTEM STOP MERGES incidents.too_many_parts;` แล้ววนลูป `INSERT` ทีละ 1 แถวจำนวน 60 ครั้ง → เกิด **60 active parts** ค้างอยู่ในตาราง
- **Query วินิจฉัย:**
  ```sql
  SELECT database, table, count() AS active_parts, sum(rows) AS total_rows
  FROM system.parts
  WHERE active AND database = 'incidents'
  GROUP BY database, table
  ORDER BY active_parts DESC;
  ```
- **ต้นเหตุ:** Background merge ถูกหยุดไว้ และ/หรือ แอปพลิเคชันส่ง `INSERT` แถวเล็ก ๆ ถี่เกินไป
- **วิธีแก้ที่ถูกต้อง:**
  ```sql
  SYSTEM START MERGES incidents.too_many_parts;
  ```
  และใน Production ต้องแก้ที่ต้นทาง: **Batch insert (`10k–100k` แถว/ครั้ง)**, เปิด **`async_insert = 1`**, หรือตรวจ `PARTITION BY` ว่าแตกถี่เกินไปไหม
- **⚠️ คำเตือนระดับชีวิต (ต้องเน้นย้ำในห้อง!):**
  > **ห้ามรัน `OPTIMIZE TABLE ... FINAL` เพื่อแก้ปัญหา `Too many parts` เด็ดขาด!**  
  > เพราะ `OPTIMIZE ... FINAL` จะบังคับให้ merge ทุก part เข้าด้วยกันพร้อมกัน กิน Disk I/O และ RAM มหาศาล ซ้ำเติม merge backlog ให้ระบบล่มหนักกว่าเดิม ให้เปิด merge กลับมาทำงานตามปกติและลดอัตราการสร้าง part ใหม่แทน

---

### เคส 2: `MEMORY_LIMIT_EXCEEDED` (`exception_code = 241`)
- **สิ่งที่ `seed-incidents.sh` ทำ:** รัน query `GROUP BY` + `groupArray` บน `numbers(1000000)` โดยจำกัด `max_memory_usage = 10000000` (10 MB) จนพัง แล้วสั่ง `SYSTEM FLUSH LOGS;`
- **Query วินิจฉัย:**
  ```sql
  SELECT
      event_time,
      exception_code,
      formatReadableSize(memory_usage) AS mem,
      left(query, 120) AS query_preview
  FROM system.query_log
  WHERE type = 'ExceptionWhileProcessing' AND exception_code = 241
  ORDER BY event_time DESC
  LIMIT 5;
  ```
- **ต้นเหตุ:** Query ทำ High-cardinality `GROUP BY` + `groupArray` ทำให้ Hash Table / State ใน RAM โตเกิน `max_memory_usage` (`exception_code = 241`)
- **วิธีแก้ที่ถูกต้อง:**
  1. กรองข้อมูลให้แคบลงด้วย `WHERE` ที่ตรง `ORDER BY`
  2. ลด `max_threads` (ลด parallel memory footprint) หรือเปิด external aggregation (`max_bytes_before_external_group_by`)
  3. หากเป็นปัญหาจาก JOIN ให้เปลี่ยน `join_algorithm` เป็น **`grace_hash`** หรือ **`partial_merge`** (spill ลงดิสก์ได้)
  4. หลีกเลี่ยงการรีบอัด RAM เพิ่มโดยไม่ดู `system.query_log` ก่อน

---

### เคส 3: `incidents.stuck_mutation` (`is_done = 0`, `parts_to_do = 1`)
- **สิ่งที่ `seed-incidents.sh` ทำ:** แทรก 10,000 แถว → สั่ง `SYSTEM STOP MERGES incidents.stuck_mutation;` → สั่ง `ALTER TABLE incidents.stuck_mutation UPDATE status = 'done' WHERE id % 2 = 0 SETTINGS mutations_sync = 0;`
- **Query วินิจฉัย:**
  ```sql
  SELECT database, table, mutation_id, command, parts_to_do, is_done, latest_fail_reason
  FROM system.mutations
  WHERE is_done = 0;
  ```
  *ผลที่คาด:* เห็น 1 แถวของ `incidents.stuck_mutation` ที่ `is_done = 0` และ `parts_to_do = 1`
- **ต้นเหตุ:** Heavy Mutation (`ALTER UPDATE`) ต้องอาศัย Background Merge Pool ในการ rewrite part เมื่อ merge ถูกหยุด (หรือ pool เต็ม/mutation พัง) จึงค้างอยู่ที่ `is_done = 0`
- **วิธีแก้ที่ถูกต้อง:**
  - กรณี merge ถูกหยุด:
    ```sql
    SYSTEM START MERGES incidents.stuck_mutation;
    ```
  - กรณีใน Production ที่ mutation เขียนผิด/พังซ้ำ ๆ (ดู `latest_fail_reason`): ยกเลิกด้วย
    ```sql
    KILL MUTATION WHERE database = 'incidents' AND table = 'stuck_mutation' AND mutation_id = '...';
    ```

---

### เคส 4: `incidents.repl_lag` บน `cluster-2x2` (`ch-s1-r2`, `queue_size = 1`)
- **สิ่งที่ `seed-incidents.sh` ทำ:** สร้าง `ReplicatedMergeTree` ชื่อ `incidents.repl_lag ON CLUSTER cluster_2x2` → สั่ง `SYSTEM STOP FETCHES incidents.repl_lag;` บน **`ch-s1-r2`** → แล้ว `INSERT` 50,000 แถวเข้าฝั่ง `ch-s1-r1`
- **Query วินิจฉัย (รันบน `ch-s1-r2`):**
  ```sql
  SELECT database, table, is_readonly, absolute_delay, queue_size
  FROM system.replicas;
  ```
  *ผลที่คาด:* บน `ch-s1-r2` จะเห็น `incidents.repl_lag` มี **`queue_size = 1`** (และ `absolute_delay > 0`) เพราะดึง part จาก `ch-s1-r1` ไม่ได้ (ดูรายละเอียดเพิ่มได้ใน `system.replication_queue`)
- **ต้นเหตุ:** การ fetch part ระหว่าง replica ถูกหยุดไว้ (ใน Production อาจเกิดจาก network, disk I/O เต็ม, merge backlog, หรือ Keeper ช้า)
- **วิธีแก้ที่ถูกต้อง (รันบน `ch-s1-r2`):**
  ```sql
  SYSTEM START FETCHES incidents.repl_lag;
  ```
  จากนั้นรัน `SELECT database, table, is_readonly, absolute_delay, queue_size FROM system.replicas;` ซ้ำเพื่อยืนยันว่า `queue_size` ลดลงเหลือ `0`  
  *(หมายเหตุสำหรับ Production: หาก replica ขึ้น `is_readonly = 1` ให้ตรวจ Keeper ก่อน แล้วใช้ `SYSTEM RESTART REPLICA` หรือกรณี Keeper metadata หายทั้งหมดจึงใช้ `SYSTEM RESTORE REPLICA`)*

---

### Checkpoint · Lab 6 (`labs/06-incident-drill/checkpoint.sql`)
```sql
-- หลังแก้เคส 1 และ 3 แล้วต้องไม่มี mutation ค้าง และ active_parts ลดลงเมื่อ merge ทำงาน
SELECT database, table, count() AS active_parts
FROM system.parts
WHERE active AND database = 'incidents'
GROUP BY database, table;

SELECT count() AS stuck_mutations
FROM system.mutations
WHERE is_done = 0;
```
**เกณฑ์ผ่าน:** `stuck_mutations = 0`, `incidents.too_many_parts` กลับมา merge รวม part ได้ปกติ และบน `ch-s1-r2` ของเคส 4 มี `queue_size = 0`

---

## 3. Production Readiness (15:05–15:30 · 25 นาที)

### 3.1 Sizing Heuristics (หลักประเมินทรัพยากรเบื้องต้น)
*(หมายเหตุสำหรับผู้สอน: ย้ำผู้เรียนว่าตัวเลขด้านล่างเป็น **Heuristic สำหรับตั้งต้น** ไม่ใช่ค่าคงที่ ควร benchmark ด้วยข้อมูลจริงเสมอ)*
- **Disk:** `Raw Uncompressed Data × Compression Ratio (~0.1–0.3)` + **Merge Headroom ~2×** (เผื่อพื้นที่ตอน merge part ขนาดใหญ่) + ตั้ง TTL ให้ `system.query_log` / `system.part_log` เพื่อไม่ให้ system log กินดิสก์เต็ม!
- **RAM:** เผื่อสำหรับ Working Set ของ `GROUP BY` / `JOIN` + `mark_cache` + OS Page Cache
- **CPU:** รองรับทั้ง Parallel Query Threads (`max_threads`) และ Background Merge Pool พร้อมกัน
- **กฎเหล็ก:** เตรียม **Headroom ≥ 30%** ก่อนวางแผน Scale Up / Scale Out

### 3.2 HA Topology · อย่าเพิ่ง Shard เร็วเกินไป!

**ข้อความบนสไลด์:**
> **กฎทองของ HA Topology:** เริ่มที่ **1 Shard × 2–3 Replicas** (+ ClickHouse Keeper 3 โหนดแยก) ก่อนเสมอ!
> - **ทำไม?** Sharding เพิ่มความซับซ้อน (`Distributed` table, `GLOBAL JOIN`, resharding ที่ย้ายข้อมูลยาก)
> - **เมื่อไหร่ค่อยเพิ่ม Shard?** เมื่อข้อมูลหรืออัตราการเขียน/คิวรีทะลุขีดจำกัดของเครื่องเดี่ยวขนาดใหญ่แล้วจริง ๆ (Vertical Scale ก่อน Horizontal Shard)

**Production Network & TLS Ports ที่ควรรู้จัก (อ้างอิง ClickHouse SRE Docs):**
| พอร์ต (TLS) | หน้าที่ |
|---|---|
| `8443` | HTTPS Interface (แทน `8123`) |
| `9440` | Native Client TLS (แทน `9000`) |
| `9010` | Inter-server Replication HTTPS (แทน `9009`) |
| `9281` | Keeper Client TLS (แทน `2181`/`9181`) |
| `9444` | Keeper Raft Inter-node TLS (แทน `9234`) |

### 3.3 Zero-Downtime Rolling Upgrade Order

**ข้อความบนสไลด์:**
> **ลำดับ Rolling Upgrade ที่ถูกต้องตาม Official Docs:**
> 1. **อัปเกรด `clickhouse-server` ทีละ Replica จนครบทั้ง Cluster ก่อน** (Drain traffic → Stop → Upgrade → Start → ตรวจ `system.replicas.is_readonly = 0` และ `queue_size = 0`)
> 2. **ค่อยพิจารณาอัปเกรด `clickhouse-keeper` ทีหลัง** (ไม่จำเป็นต้องอัปพร้อม Server ในรอบเดียวกัน)
> 3. **กฎ Compatibility 1 ปี (2 LTS):** ห้ามรัน Node ที่ต่างรุ่นกันเกิน 1 ปี (2 รุ่น LTS) ในคลัสเตอร์เดียวกัน

```mermaid
flowchart LR
    A["1. Drain & Upgrade<br/>Replica 1 (ch-s1-r1)"] --> B["ตรวจ is_readonly = 0<br/>queue_size = 0"]
    B --> C["2. Drain & Upgrade<br/>Replica 2 (ch-s1-r2)"]
    C --> D["ตรวจครบทุก Shard/Replica<br/>ใน Cluster"]
    D --> E["3. ค่อยพิจารณาอัปเกรด<br/>ClickHouse Keeper (ทีละโหนด)"]
```

### 3.4 Official ClickHouse Kubernetes Operator
- หากองค์กรรันบน Kubernetes ปัจจุบันมี **Official ClickHouse Kubernetes Operator** (`clickhouse-operator` ของ ClickHouse เอง ควบคู่กับ Altinity Operator ที่เป็นที่นิยมมายาวนาน)
- รองรับ Custom Resource Definitions (CRDs) ทั้ง **`ClickHouseCluster`** และ **`KeeperCluster`** ช่วยจัดการ Rolling Upgrade, Storage Volume และ Configuration อัตโนมัติ

### 3.5 Production Go-Live Checklist
- [ ] **Schema & Retention:** `ORDER BY` ตรงกับ Query หลัก, `PARTITION BY` สอดคล้องกับ TTL, เปิด `ttl_only_drop_parts = 1`
- [ ] **Ingestion:** Batch ≥ `10k–100k` แถว หรือเปิด `async_insert`, มี Deduplication Strategy (`insert_deduplication_token` / `ReplacingMergeTree`)
- [ ] **System Logs TTL:** ตั้ง TTL ลบ `system.query_log`, `system.part_log`, `system.trace_log` (เช่น 14–30 วัน) กันดิสก์เต็ม
- [ ] **Observability:** เปิด Prometheus `:9363/metrics` และตั้ง 5 Alerts ขั้นต่ำพร้อมส่งเข้า PagerDuty/Slack
- [ ] **Backup & DR:** ทดสอบ `BACKUP` → `RESTORE` ลงตาราง/คลัสเตอร์ทดสอบจริงแล้ว (ใช้ Named Collection, ไม่ใช้ `.zip` บน S3 ใน `26.8`)
- [ ] **Security:** เปิด TLS (`8443`/`9440`/`9010`), ปิด user `default` แบบไม่มีรหัสผ่าน, แยก RBAC Role (Read-only Analyst vs Ingest Writer vs Admin)

---

## 4. Final Assessment · Quiz 10 ข้อ (Trade-off Questions) (15:30–15:50 · 20 นาที)

**คำแนะนำผู้สอน:** แจกโจทย์ให้ผู้เรียนทำ 10 นาที จากนั้นเฉลยพร้อมกัน 10 นาที เน้นถาม *"ทำไมถึงไม่เลือกอีกข้อ?"* เพราะข้อสอบชุดนี้ออกแบบเป็น **Scenario-based Trade-off** ครอบคลุม M0–M12 ไม่ใช่ข้อสอบท่องจำ

### ข้อสอบ 10 ข้อ

1. **[M0 · Architecture Fit]** ทีม Product ขอใช้ ClickHouse เก็บตาราง `inventory` (50,000 SKU) เพื่อตัดสต็อกแบบห้ามติดลบและอัปเดตสถานะ 500 ครั้ง/วินาที พร้อมออกรายงานยอดขายย้อนหลัง 2 ปี คุณจะแนะนำอย่างไร?
   - A) ใช้ ClickHouse ตัวเดียวจบ โดยใช้ `ReplacingMergeTree` ตัดสต็อก
   - B) ใช้ OLTP (เช่น PostgreSQL) ตัดสต็อกแบบ ACID แล้ว stream/sync ข้อมูล order เข้ารายงานใน ClickHouse
   - C) ใช้ ClickHouse ร่วมกับ Lightweight `UPDATE` (Patch Parts) เพราะเห็นผลทันที

2. **[M1 · Ingestion & Parts]** แอป IoT ส่งข้อมูล 200 requests/วินาที ครั้งละ 5 แถวตรงเข้า `MergeTree` ไม่นานนักระบบฟ้อง `Too many parts` ทางแก้ที่ **ยั่งยืนที่สุด** คือข้อใด?
   - A) ตั้ง cron รัน `OPTIMIZE TABLE ... FINAL` ทุก 5 นาที
   - B) เพิ่ม `parts_to_throw_insert` จาก `3000` เป็น `30000`
   - C) รวม batch ฝั่ง client/buffer (10k–100k แถว) หรือเปิด `async_insert = 1` เพื่อลดจำนวน part ที่สร้างใหม่

3. **[M2 · Schema Modeling]** Dashboard หลักกรอง `WHERE tenant_id = ? AND event_time BETWEEN ...` (`tenant_id` มี 500 ค่า, `event_time` ละเอียดระดับวินาที, `user_id` มี 10 ล้านค่า) ควรตั้ง `ORDER BY` แบบใด?
   - A) `ORDER BY (event_time, tenant_id, user_id)`
   - B) `ORDER BY (tenant_id, toStartOfHour(event_time), event_time)` หรือ `(tenant_id, event_time)`
   - C) `ORDER BY (user_id, event_time, tenant_id)`

4. **[M3 · Delivery Semantics & Dedupe]** Pipeline ส่งข้อมูลเข้า `ReplicatedMergeTree` แล้วเกิด network timeout ฝั่ง client จึง retry batch เดิมที่มีคอลัมน์ `ingested_at = now()` ทำอย่างไรให้ retry เป็น idempotent?
   - A) พึ่ง block deduplication อัตโนมัติโดยไม่ต้องแก้อะไร เพราะข้อมูลเหมือนเดิม
   - B) ส่ง `SETTINGS insert_deduplication_token = '<batch_id>'` กำกับทุก batch (หรือสร้าง deterministic timestamp ก่อนส่ง)
   - C) เปลี่ยนไปใช้ `MergeTree` ธรรมดาแทน `ReplicatedMergeTree`

5. **[M5 · Joins & Memory]** Query `fact_events` (500M แถว) `LEFT JOIN dim_products` (20M แถว) พังด้วย `MEMORY_LIMIT_EXCEEDED` และสินค้าที่หาไม่เจอแสดงค่า `0` แทน `NULL` ข้อใดแก้ปัญหาได้ตรงจุดทั้ง 2 เรื่อง?
   - A) เปลี่ยน `join_algorithm = 'grace_hash'` (หรือ denormalize/ใช้ Dictionary) และตั้ง `join_use_nulls = 1` หากต้องการ `NULL`
   - B) สลับตารางใหญ่ไปไว้ด้านขวา (Right Table) ของ JOIN
   - C) ใส่ `FINAL` ต่อท้ายทั้งสองตาราง

6. **[M6 · Mutations vs Lightweight Update]** ต้องการแก้ไขคอลัมน์ `status` เพียง 0.5% ของแถวในตาราง 100M แถวแบบครั้งคราว (ไม่บ่อย) เทียบระหว่าง `ALTER TABLE ... UPDATE` (Heavy Mutation) กับ `UPDATE ... SET ...` (Lightweight Update / Patch Parts) ข้อใดถูกต้อง?
   - A) Heavy Mutation เร็วกว่าเพราะไม่สร้าง part ใหม่
   - B) Lightweight `UPDATE` เขียนเฉพาะ Patch Parts และเห็นผลทันทีใน `SELECT` แต่ต้องระวังว่านับรวม part limit และปิด Skipping Index/Projections ระหว่างรอ merge
   - C) Lightweight `UPDATE` เหมาะกับการยิงอัปเดต 1,000 ครั้ง/วินาทีแทน PostgreSQL ได้เลย

7. **[M7 · Materialized Views]** สร้าง Materialized View `mv_hourly_sales` ลงตาราง `AggregatingMergeTree` ที่มีคอลัมน์ `uniq_users AggregateFunction(uniq, UInt32)` เมื่อต้องการคิวรีดูจำนวนผู้ใช้ไม่ซ้ำและมีข้อมูลเก่าก่อนสร้าง MV อยู่ 10M แถว ข้อใดถูกต้อง?
   - A) คิวรีด้วย `SELECT uniq(uniq_users)` และ MV จะ backfill ข้อมูลเก่า 10M แถวให้อัตโนมัติ
   - B) คิวรีด้วย `SELECT uniqMerge(uniq_users)` และต้องทำ manual backfill ข้อมูลเก่า (ไม่ควรพึ่ง `POPULATE` บนตารางที่มี traffic เขียนเข้าตลอดเพราะมี race condition)
   - C) MV ทำหน้าที่เป็น Query Cache ดังนั้นเมื่อลบข้อมูลในตารางต้นทาง MV จะลบตามทันที

8. **[M8/M11 · Sharding vs Replication]** ระบบมีข้อมูล 2 TB (หลังบีบอัด), ใช้เครื่อง 16 vCPU / 64 GB RAM แล้วยังเหลือ headroom 50% แต่อยากได้ High Availability (เครื่องพัง 1 ตัวระบบไม่ล่ม) ควรเลือก Topology ใด?
   - A) 4 Shards × 1 Replica (กระจายโหลดให้เยอะที่สุด)
   - B) 1 Shard × 2–3 Replicas + ClickHouse Keeper 3 โหนด
   - C) 1 Shard × 2 Replicas + ClickHouse Keeper 2 โหนด

9. **[M9 · TTL & Backup]** ตารางเก็บข้อมูล 30 วัน ต้องการลบข้อมูลเก่าเกิน 30 วันทุกวันโดยไม่ให้ Disk I/O พุ่ง และต้องการ Backup ลง S3 บน ClickHouse `26.8` ข้อใดถูกต้อง?
   - A) `PARTITION BY toYYYYMM(ts)`, `TTL ts + INTERVAL 30 DAY DELETE`, `ttl_only_drop_parts = 0`, `BACKUP ... TO S3('.../b.zip', 'key', 'secret')`
   - B) `PARTITION BY toYYYYMMDD(ts)`, `TTL ts + INTERVAL 30 DAY DELETE SETTINGS ttl_only_drop_parts = 1`, `BACKUP ... TO S3(named_collection, 'prefix/')`
   - C) ตั้ง S3 Object Lifecycle Expiration 30 วันบน Data Bucket ของ ClickHouse โดยตรง

10. **[M12 · Rolling Upgrade & Incident Ops]** ต้องการอัปเกรด Cluster จาก ClickHouse `26.3` → `26.8` แบบ Zero-Downtime และระหว่างใช้งานพบ `incidents.too_many_parts` ข้อใดปฏิบัติถูกต้อง?
    - A) อัปเกรด `clickhouse-keeper` ก่อนทั้งหมด แล้วค่อยอัปเกรด `clickhouse-server`; ถ้าเจอ `too_many_parts` ให้รัน `OPTIMIZE TABLE ... FINAL`
    - B) อัปเกรด `clickhouse-server` ทีละ replica จนครบทั้ง cluster ก่อน (ตรวจ `is_readonly = 0` ทุกครั้ง) แล้วค่อยพิจารณาอัปเกรด `clickhouse-keeper`; ถ้าเจอ `too_many_parts` ให้ตรวจ `system.parts`/`system.merges` และแก้ที่ต้นเหตุการเขียน
    - C) ปิดทุกโหนดพร้อมกันแล้วอัปเกรดทีเดียวเพื่อป้องกัน version mismatch

---

### เฉลยละเอียดสำหรับผู้สอน (Answer Key)

| ข้อ | คำตอบ | เหตุผลเชิงสถาปัตยกรรม (จุดที่ต้องขยี้ตอนเฉลย) |
|---|---|---|
| **1** | **B** | ClickHouse ไม่มี ACID transaction/unique constraint สำหรับตัดสต็อก แยก OLTP (Postgres) กับ OLAP (ClickHouse) คือสถาปัตยกรรมมาตรฐาน |
| **2** | **C** | `OPTIMIZE ... FINAL` ซ้ำเติม I/O; การขยาย `parts_to_throw_insert` แค่ซ่อนปัญหา ต้องลดอัตราการสร้าง part ด้วย batching หรือ `async_insert` |
| **3** | **B** | กฎ `ORDER BY`: เอาคอลัมน์ที่กรอง `=` และ cardinality ต่ำกว่า (`tenant_id`) ไว้หน้าคอลัมน์ช่วงเวลา (`event_time`) เพื่อ prune granule ได้สูงสุด |
| **4** | **B** | `now()` เปลี่ยนทุกครั้งที่ retry ทำให้ block hash เปลี่ยน (dedupe อัตโนมัติไม่ทำงาน) ต้องใช้ `insert_deduplication_token` หรือส่ง timestamp คงที่จากต้นทาง |
| **5** | **A** | Default Hash Join โหลด Right Table เข้า RAM (สลับตารางใหญ่ไปขวายิ่ง OOM); `grace_hash` ช่วย spill ลงดิสก์ได้ และ `join_use_nulls = 0` (default) ทำให้ค่าหายกลายเป็น `0`/`''` |
| **6** | **B** | Lightweight `UPDATE` (Patch Parts) คุ้มเฉพาะแก้ ≤ ~10% และไม่ถี่ เพราะ patch parts นับรวม part limit และปิด skipping index/projections ระหว่างค้าง merge |
| **7** | **B** | `AggregatingMergeTree` เก็บ binary state (`-State`) จึงต้องอ่านด้วย `-Merge`; MV เป็น insert trigger ไม่ backfill อัตโนมัติ และ `POPULATE` มี race condition |
| **8** | **B** | 2 TB ยังอยู่บนโหนดเดียวได้สบาย ควรเริ่มที่ 1 Shard × 2–3 Replicas เพื่อ HA ก่อน (ส่วน Keeper ต้องเป็นเลขคี่ ≥ 3 โหนดเพื่อให้ได้ Raft quorum; 2 โหนดพัง 1 ตัวล่มทั้งคู่) |
| **9** | **B** | `toYYYYMMDD` + `ttl_only_drop_parts = 1` ลบทั้ง part ไม่ rewrite; ใน `26.8` S3 ปฏิเสธ `.zip` และควรใช้ Named Collection กัน secret รั่วลง `system.query_log` (ห้ามตั้ง S3 Lifecycle บน data bucket!) |
| **10** | **B** | ตาม Official Docs ต้องอัปเกรด `clickhouse-server` ให้ครบก่อนแล้วค่อยพิจารณา `clickhouse-keeper` (และต่างรุ่นไม่เกิน 1 ปี / 2 LTS); ห้ามใช้ `OPTIMIZE ... FINAL` แก้ `too_many_parts` |

---

## 5. Take-home Capstone (90 นาที) · โจทย์และ Rubric (15:50–16:00)

### โจทย์ธุรกิจ (ทำเดี่ยวหรือจับคู่)
**สถานการณ์:** ทีม **ShopFlow** ต้องการขึ้นระบบ Real-time Analytics Production สำหรับ E-commerce Events (อัตราเขียน 50,000 events/วินาที, ขนาดดิบ ~400 GB/วัน, เก็บข้อมูลดิบ 30 วัน และเก็บยอดสรุปรายชั่วโมง 1 ปี, ต้องการ Dashboard ตอบ < 500 ms และรองรับ HA เมื่อเครื่องพัง 1 โหนด)

### สิ่งที่ต้องส่ง (6 รายการ)
1. **Schema DDL + เหตุผล (1–2 ตาราง):** เลือก Engine, Data Types/Codecs, `ORDER BY`, `PARTITION BY`, และ `TTL` พร้อมอธิบายเหตุผลด้าน cardinality และ granule pruning
2. **Ingestion Pipeline (Batch + Streaming):** ออกแบบการโหลดข้อมูลย้อนหลัง + การรับ event แบบต่อเนื่อง พร้อมระบุจุดที่อาจเกิด duplicate และกลไก deduplication
3. **Analytical Queries 3 ข้อ + `EXPLAIN indexes = 1`:** เขียนคิวรีตอบโจทย์ธุรกิจ (เช่น ยอดขายรายชั่วโมง, Top Products, Conversion Funnel) พร้อมผล `EXPLAIN` (ปิด `use_query_condition_cache = 0`) ยืนยันว่า prune granule ได้จริง
4. **Materialized View 1 ตัว (`AggregatingMergeTree`):** สร้าง MV สรุปรายชั่วโมงด้วย `-State`/`-Merge` พร้อมคิวรีเทียบผลว่าตรงกับตารางดิบ
5. **Ops Plan (1 หน้า):** Topology (Shard/Replica/Keeper), Sizing คร่าว ๆ, 5 Prometheus Alerts, แผน Backup/Restore และแผน Rolling Upgrade
6. **Trade-off Memo (1 หน้า):** ระบุ 3 การตัดสินใจเชิงสถาปัตยกรรมที่เลือก (เช่น Denormalize vs JOIN, 1 Shard vs 2 Shards, TTL drop parts vs row rewrite) พร้อมข้อดี-ข้อเสียและเงื่อนไขที่จะเปลี่ยนใจในอนาคต

### เกณฑ์การประเมิน (4-Dimension Rubric)

| มิติ | น้ำหนัก | ผ่าน (Pass) | ดี (Good) | ดีมาก (Excellent) |
|---|---|---|---|---|
| **1. Correctness** | **40%** | Schema, SQL, MV รันผ่านและได้คำตอบถูกต้องตามโจทย์ | ผลลัพธ์จาก MV ตรงกับ raw table และจัดการ edge case (`join_use_nulls`, dedupe) ถูก | มี checkpoint query ยืนยันความถูกต้องครบทุกส่วนและทดสอบซ้ำได้ (reproducible) |
| **2. Performance Reasoning** | **25%** | เลือก `ORDER BY` และ Data Type สมเหตุสมผล | แนบ `EXPLAIN indexes = 1` แสดงการ prune granule และอธิบายเหตุผลได้ | เปรียบเทียบ A/B หรือวัด `read_rows`/`memory_usage` จาก `system.query_log` ประกอบการตัดสินใจ |
| **3. Operability** | **20%** | มี HA topology, TTL และ Backup พื้นฐาน | ระบุ `ttl_only_drop_parts = 1`, system log TTL, 5 Alerts และลำดับ Rolling Upgrade ถูก | มี Runbook รับมือ Incident หลัก + แผน DR/Restore testing + Security (TLS/Named Collection) |
| **4. Communication** | **15%** | ส่งครบ 6 รายการ อ่านเข้าใจได้ | Trade-off Memo ชัดเจน เชื่อมโยงข้อจำกัดทางธุรกิจกับเทคนิคได้ดี | กระชับ ชัดเจนระดับนำเสนอทีมวิศวกรรม/ผู้บริหารได้จริง มีเงื่อนไข trigger สำหรับการ scale ในอนาคต |

---

## 6. Misconceptions และ Checkpoint ปิดคอร์ส

### ความเข้าใจผิดที่พบบ่อย (Misconceptions)
- **เข้าใจผิด:** *"ระบบช้าหรือ Query พังเพราะ RAM เต็ม = ต้องรีบเพิ่ม RAM ให้เครื่อง"*  
  **ความจริง:** ต้องเปิด `system.query_log` หา query ต้นเหตุก่อนเสมอ หลายครั้งแค่แก้ `ORDER BY`, ลด `max_threads` หรือเปลี่ยน `join_algorithm` ก็ลด RAM ลงได้ 10×
- **เข้าใจผิด:** *"`OPTIMIZE TABLE ... FINAL` ช่วยแก้ `Too many parts` ได้เร็วที่สุด"*  
  **ความจริง:** ผิดร้ายแรง! มันซ้ำเติม I/O และ merge backlog ให้หนักกว่าเดิม
- **เข้าใจผิด:** *"Replica lag เกิดจาก Network ช้าเท่านั้น"*  
  **ความจริง:** บ่อยครั้งเกิดจาก Disk I/O อิ่มตัว, Merge backlog หรือ Keeper หน่วง
- **เข้าใจผิด:** *"Restart ClickHouse แก้ได้ทุกปัญหา"*  
  **ความจริง:** การ restart ซ่อน root cause และอาจทำให้ replication queue / recovery ยิ่งค้างนานขึ้น

### Checkpoint ปิดคอร์ส
- ผู้เรียนทุกคนสามารถเขียน 4 บรรทัด (`อาการ → ตารางที่เช็ค → ต้นเหตุ → วิธีแก้`) จาก Lab 6 ได้ครบอย่างน้อย 3 เคส
- ผู้เรียนทำ Quiz 10 ข้อและเข้าใจเหตุผลเชิง trade-off ของทุกข้อที่ตอบพลาด

---

## รวมลิงก์อ้างอิง (ClickHouse Official Documentation)
- [System Tables Reference (`query_log`, `parts`, `merges`, `mutations`, `replicas`)](https://clickhouse.com/docs/operations/system-tables/overview)
- [Monitoring with Prometheus](https://clickhouse.com/docs/operations/monitoring)
- [Troubleshooting: Too Many Parts](https://clickhouse.com/docs/knowledgebase/too-many-parts)
- [Upgrade Guide (Rolling Upgrade & Compatibility)](https://clickhouse.com/docs/operations/upgrade)
- [Network Ports (SRE Guide · TLS Ports)](https://clickhouse.com/docs/guides/sre/network-ports)
- [Official ClickHouse Kubernetes Operator](https://clickhouse.com/docs/clickhouse-operator)
- [SYSTEM Statements (`STOP/START MERGES`, `STOP/START FETCHES`, `RESTART/RESTORE REPLICA`)](https://clickhouse.com/docs/sql-reference/statements/system)
