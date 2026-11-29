# M11 · Deploying a ClickHouse Cluster (Lab 4)

**Day 2 · 10:20–11:15 · 55 นาที (Lab 4 — Deploy Cluster 2×2 + Keeper 3 โหนด)**  
**สภาพแวดล้อม Lab:** ClickHouse `26.8` (LTS) Cluster 2×2 + Keeper 3 โหนด (`make up-cluster`, `labs/04-cluster/`)  
เอกสารชุดนี้จัดทำสำหรับผู้สอน (ใช้เป็นบทพูด สไลด์ และคู่มือคุมคลาส) และผู้เรียน (ใช้อ่านทบทวนพร้อมลิงก์อ้างอิงทางการ)

---

## เป้าหมายการเรียนรู้ (Learning Objectives)

เมื่อจบ M11 (Lab 4) ผู้เรียนจะสามารถ:
1. อ่านและอธิบายโครงสร้างไฟล์ deploy คลัสเตอร์จริงได้ครบทั้ง `compose/cluster-2x2.yml`, `compose/config/cluster-2x2.xml` และ `compose/config/keeper-1..3.xml`
2. สั่ง `make up-cluster` แล้วยืนยันความพร้อมของ Raft Quorum, `system.clusters`, `system.zookeeper` และ `system.macros` ได้
3. สร้าง `ReplicatedMergeTree` และ `Distributed` ด้วย `ON CLUSTER`, โหลดข้อมูล 200,000 แถวพร้อมเข้าใจ `insert_distributed_sync = 1`, และทดสอบ Setting Precedence 3 ระดับของ M10 ได้
4. ทำ **Failover Drill (Live Demo #7)** โดยหยุด replica 1 โหนด, เขียนข้อมูลเพิ่ม, เปิดโหนดกลับมา และเฝ้าดู `system.replicas` catch-up จน `queue_size = 0` และ `is_readonly = 0` ได้

---

## ตารางคุมเวลา (Run-of-Show · 55 นาที)

| เวลา | หัวข้อ / บนจอ | กิจกรรมและบทบาทผู้สอน |
|---|---|---|
| 10:20–10:30 | **Walkthrough Config + `make up-cluster`** | พาอ่าน `cluster-2x2.yml`, `cluster-2x2.xml`, `keeper-1.xml` สั่ง `make up-cluster` และเช็กสุขภาพคลัสเตอร์ |
| 10:30–10:50 | **Lab 4 ส่วนที่ 1: `ON CLUSTER`, Insert 200k & Setting 3 ระดับ** | ผู้เรียนลงมือตาม `labs/04-cluster/starter.sql` (หรือรัน `make lab4`) ตรวจ shard distribution (~100k/shard) และ `max_threads` 3 ระดับ |
| 10:50–11:05 | **Live Demo #7 · Failover Drill** | `docker stop ch-s1-r2` → insert เพิ่ม → `docker start ch-s1-r2` → เฝ้าดู `system.replicas` queue drain จนเป็น `0` |
| 11:05–11:10 | **Production Deployment & OS Tuning Checklist** | สรุป Linux OS Tuning, Official Kubernetes Operator และ 5 สาเหตุที่มักพังตอน deploy จริง |
| 11:10–11:15 | **Misconceptions + Checkpoint (`checkpoint.sql`) + ส่งต่อ M07** | รัน `checkpoint.sql` ยืนยันครบ 200,000 แถวและ `is_readonly = 0` ก่อนเข้าสู่ M07 (Materialized Views) |

> **แผนสำรองหากเวลาขาด (หรือเครื่องผู้เรียน RAM ไม่พอรัน 7 containers):** ให้ผู้สอนเปิดคลัสเตอร์บนเครื่องกลางและแชร์จอทำ Live Demo #7 ร่วมกัน หรือให้ผู้เรียนที่เครื่องช้ารัน `make lab4` เพื่อยิง `solution.sql` + `checkpoint.sql` อัตโนมัติแล้วโฟกัสการสังเกตผลลัพธ์ช่วง Failover Drill

---

## 1. Walkthrough ของ `make up-cluster` และไฟล์ Config (10:20–10:30)

### 1.1 โครงสร้าง 7 Containers ใน `compose/cluster-2x2.yml`

| Container | Image | Host Ports | `SHARD` / `REPLICA` | บทบาท |
|---|---|---|---|---|
| `ch-keeper-1` | `clickhouse/clickhouse-keeper:26.8` | internal `9181`, `9234` | `server_id = 1` | Keeper Node 1 (Raft) |
| `ch-keeper-2` | `clickhouse/clickhouse-keeper:26.8` | internal `9181`, `9234` | `server_id = 2` | Keeper Node 2 (Raft) |
| `ch-keeper-3` | `clickhouse/clickhouse-keeper:26.8` | internal `9181`, `9234` | `server_id = 3` | Keeper Node 3 (Raft) |
| `ch-s1-r1` | `clickhouse/clickhouse-server:26.8` | `8123:8123`, `9000:9000` | `01` / `r1` | Shard 1 · Replica 1 (จุดหลักใน Lab) |
| `ch-s1-r2` | `clickhouse/clickhouse-server:26.8` | `8124:8123`, `9001:9000` | `01` / `r2` | Shard 1 · Replica 2 (ตัวทดสอบ Failover) |
| `ch-s2-r1` | `clickhouse/clickhouse-server:26.8` | `8125:8123`, `9002:9000` | `02` / `r1` | Shard 2 · Replica 1 |
| `ch-s2-r2` | `clickhouse/clickhouse-server:26.8` | `8126:8123`, `9003:9000` | `02` / `r2` | Shard 2 · Replica 2 |

**จุดสำคัญที่ให้ผู้เรียนสังเกตใน 3 ไฟล์:**
1. **`compose/cluster-2x2.yml`:**
   - ตั้ง `ulimits.nofile` = `262144` (ClickHouse เปิดไฟล์ต่อ part เยอะมาก)
   - ตั้ง `CLICKHOUSE_USER: default` และ `CLICKHOUSE_DEFAULT_ACCESS_MANAGEMENT: 1` (เลี่ยง Docker 26.8 gotcha จาก M10)
   - ส่ง `SHARD` และ `REPLICA` ผ่าน `environment` แล้ว mount `./config/cluster-2x2.xml` เข้าไปที่ `/etc/clickhouse-server/config.d/cluster.xml:ro` เหมือนกันทั้ง 4 โหนด
2. **`compose/config/cluster-2x2.xml`:**
   - `<remote_servers><cluster_2x2>` มี `<secret>cluster_2x2_secret</secret>` และ 2 `<shard>` ที่เปิด `<internal_replication>true</internal_replication>`
   - `<zookeeper>` ชี้ไปที่ `keeper-1`, `keeper-2`, `keeper-3` พอร์ต `9181` ครบทั้ง 3 ตัว
   - `<distributed_ddl><path>/clickhouse/task_queue/ddl</path></distributed_ddl>` สำหรับรองรับ `ON CLUSTER`
   - `<macros>` ดึงค่าจาก env ด้วย `<shard from_env="SHARD"/>` และ `<replica from_env="REPLICA"/>` (ไม่ต้องเขียนไฟล์ config แยก 4 ไฟล์!)
3. **`compose/config/keeper-1.xml` (และ `keeper-2.xml`, `keeper-3.xml`):**
   - `<tcp_port>9181</tcp_port>` สำหรับรับ client
   - `<server_id>1</server_id>` (เปลี่ยนเป็น `2` และ `3` ตามโหนด)
   - `<raft_configuration>` ระบุครบทั้ง 3 โหนด (`keeper-1..3` พอร์ต `9234`) **ต้องตรงกันทุกไฟล์** มิฉะนั้นจะรันแยกเป็น standalone 3 ตัวและไม่เกิด quorum

### 1.2 ลำดับการขึ้นระบบและตรวจสอบสุขภาพคลัสเตอร์

```bash
# 1) ปิด single-node เดิมก่อน (ถ้ายังเปิดอยู่ เพื่อไม่ให้ชนพอร์ต 8123/9000)
make down-1

# 2) เปิดคลัสเตอร์ 2x2 + Keeper 3 โหนด
make up-cluster

# 3) ตรวจว่า container ทั้ง 7 ตัว Up ครบ
docker compose -f compose/cluster-2x2.yml ps
```

```bash
# 4) ตรวจว่า ClickHouse เห็นคลัสเตอร์ cluster_2x2, ต่อ Keeper ได้ และ macros ตรง
docker exec ch-s1-r1 clickhouse-client --multiquery --query "
SELECT cluster, shard_num, replica_num, host_name, port
FROM system.clusters
WHERE cluster = 'cluster_2x2'
ORDER BY shard_num, replica_num;

SELECT name FROM system.zookeeper WHERE path = '/';
SELECT * FROM system.macros;
"
```
*ผลที่คาด:* `system.clusters` แสดง 4 แถว (2 shards × 2 replicas), `system.zookeeper` คืนรายการ root node (เช่น `clickhouse`) โดยไม่ error, และ `system.macros` บน `ch-s1-r1` แสดง `shard = 01`, `replica = r1`

---

## 2. Walkthrough ของ `labs/04-cluster/` (10:30–10:50)

ผู้สอนเปิด `labs/04-cluster/starter.sql` ให้ผู้เรียนเห็นโจทย์ทั้ง 6 TODO แล้วพาทำทีละขั้นบน `ch-s1-r1` (หรือใช้ `make lab4` เพื่อรัน `labs/04-cluster/solution.sql` + `checkpoint.sql`)

### ขั้นที่ 1: สร้าง Database, `events_local` และ `events_dist` ด้วย `ON CLUSTER`

```sql
CREATE DATABASE IF NOT EXISTS shopflow ON CLUSTER cluster_2x2;

CREATE TABLE shopflow.events_local ON CLUSTER cluster_2x2
(
    event_time DateTime,
    user_id    UInt32,
    product_id UInt32,
    event_type LowCardinality(String),
    device     LowCardinality(String),
    country    LowCardinality(String),
    amount     Decimal(10, 2)
)
ENGINE = ReplicatedMergeTree('/clickhouse/tables/{shard}/shopflow/events_local', '{replica}')
PARTITION BY toYYYYMM(event_time)
ORDER BY (event_type, toDate(event_time), user_id);

CREATE TABLE shopflow.events_dist ON CLUSTER cluster_2x2
AS shopflow.events_local
ENGINE = Distributed(cluster_2x2, shopflow, events_local, cityHash64(user_id));
```

**บทพูดผู้สอน:**
> "สังเกตนะครับว่าเรารันคำสั่งบน `ch-s1-r1` เครื่องเดียว แต่เพราะใส่ `ON CLUSTER cluster_2x2` ตัว ClickHouse จะส่งคำสั่งเข้า `/clickhouse/task_queue/ddl` ใน Keeper แล้วทั้ง 4 โหนดจะสร้างทั้ง `events_local` และ `events_dist` พร้อมกันโดยอัตโนมัติ โดยแต่ละโหนดแทน `{shard}` กับ `{replica}` ด้วย env ของตัวเองครับ"

### ขั้นที่ 2: Insert 200,000 แถวผ่าน `events_dist` และอธิบาย `insert_distributed_sync = 1`

```sql
INSERT INTO shopflow.events_dist
SETTINGS insert_distributed_sync = 1
SELECT
    toStartOfDay(now()) - INTERVAL 30 DAY + toIntervalSecond(cityHash64(number, 1) % 2592000),
    (cityHash64(number, 2) % 1000000) + 1,
    (cityHash64(number, 3) % 50000) + 1,
    multiIf(r < 70, 'page_view', r < 88, 'click', r < 96, 'add_to_cart', r < 99, 'checkout_start', 'purchase'),
    arrayElement(['mobile', 'desktop', 'tablet'], cityHash64(number, 5) % 3 + 1),
    arrayElement(['TH', 'TH', 'TH', 'TH', 'SG', 'MY', 'VN', 'ID', 'JP', 'US'], cityHash64(number, 6) % 10 + 1),
    if(r >= 99, toDecimal64(50 + ((cityHash64(number, 3) % 50000) % 950), 2), toDecimal64(0, 2))
FROM (SELECT number, cityHash64(number, 4) % 100 AS r FROM numbers(200000));
```

**ข้อความบนสไลด์ · ทำไมต้อง `SETTINGS insert_distributed_sync = 1`?**
> - **Default (`insert_distributed_sync = 0`) เป็น Async:** โหนด initiator (`ch-s1-r1`) จะแยกไฟล์ลง local buffer บนดิสก์ตัวเองก่อนแล้วตอบ `OK` ทันที จากนั้นค่อยทยอยส่งไป Shard 02 ใน background
> - **ข้อดีของ Async:** Write latency ต่ำและยังรับข้อมูลได้แม้ shard ปลายทางสะดุดชั่วคราว
> - **ข้อเสีย:** ถ้าสั่ง `SELECT count()` ทันทีอาจเห็นข้อมูลยังไม่ครบ 200,000 แถว และหากโหนด initiator พังถาวรก่อนส่งไฟล์หมดข้อมูลใน buffer อาจหายได้
> - **ใน Lab 4:** เราเปิด `insert_distributed_sync = 1` เพื่อให้รอส่งครบทั้ง 2 shards ก่อนตอบกลับ จึงตรวจจำนวนแถวได้ทันทีอย่างแม่นยำ

### ขั้นที่ 3: ตรวจสอบการกระจายข้อมูลข้าม Shard

```sql
SELECT shardNum() AS shard, hostName() AS host, count() AS rows
FROM shopflow.events_dist
GROUP BY shard, host
ORDER BY shard;
```
*ผลที่คาด:*
- `shard = 1` (~100,000 แถว — เช่น `99,xxx` หรือ `100,xxx` แถวบน `ch-s1-r1` หรือ `ch-s1-r2`)
- `shard = 2` (~100,000 แถว บน `ch-s2-r1` หรือ `ch-s2-r2`)
- รวมทั้งหมด **`200,000` แถว** เป๊ะ (ตรวจซ้ำด้วย `SELECT count() FROM shopflow.events_dist`)

### ขั้นที่ 4: วัดผล M10 — ทดสอบ Setting Precedence 3 ระดับ

```sql
SELECT 'default' AS level, value FROM system.settings WHERE name = 'max_threads';
SET max_threads = 2;
SELECT 'session_SET' AS level, value FROM system.settings WHERE name = 'max_threads';
SELECT 'query_SETTINGS' AS level, value FROM system.settings WHERE name = 'max_threads' SETTINGS max_threads = 1;
```
*ผลที่คาด (ตามเครื่อง 8 cores):*
- `default` → `auto(8)` (หรือ `auto(<จำนวน CPU cores ของเครื่อง>)`)
- `session_SET` → `2`
- `query_SETTINGS` → `1`

---

## 3. Live Demo #7 · Failover Drill (10:50–11:05)

**บทพูดผู้สอน:**
> "มาถึงไฮไลต์ของช่วงเช้าครับ เราจะพิสูจน์ให้เห็นกับตาว่า `ReplicatedMergeTree` + Keeper ทนโหนดล่มได้จริง และกลับมา sync เองโดยที่เราไม่ต้องก๊อปปี้ไฟล์อะไรเลย"

### ขั้นที่ 1: จำลอง Replica ล่ม (`ch-s1-r2`)
```bash
docker stop ch-s1-r2
```

### ขั้นที่ 2: Insert ข้อมูลใหม่ขณะ `ch-s1-r2` ดับอยู่ และยืนยันว่ายังอ่าน/เขียนได้ปกติ
```bash
# เขียนเพิ่ม 1,000 แถวตรงเข้า events_local บน ch-s1-r1 (Shard 01) เพื่อให้เห็น replica catch-up ชัดเจน
docker exec ch-s1-r1 clickhouse-client --query "
INSERT INTO shopflow.events_local
SELECT
    now(),
    number + 9000001,
    101,
    'purchase',
    'mobile',
    'TH',
    toDecimal64(199.00, 2)
FROM numbers(1000);"

# ยืนยันว่ายัง query ผ่าน Distributed table ได้ปกติ (ยอดรวมเพิ่มเป็น 201,000 แถว)
docker exec ch-s1-r1 clickhouse-client --query "
SELECT count() AS total_rows FROM shopflow.events_dist;"
```

### ขั้นที่ 3: เปิด `ch-s1-r2` กลับมาแล้วเฝ้าดู `system.replicas` Queue Drain
```bash
docker start ch-s1-r2
```

รอ ~3–5 วินาทีให้ `ch-s1-r2` ขึ้นพร้อม แล้วรันคำสั่งตรวจสถานะ replication และเปรียบเทียบจำนวนแถวระหว่าง `ch-s1-r1` กับ `ch-s1-r2`:

```bash
docker exec ch-s1-r2 clickhouse-client --query "
SELECT
    hostName() AS host,
    is_readonly,
    absolute_delay,
    queue_size,
    total_replicas,
    active_replicas
FROM system.replicas
WHERE database = 'shopflow' AND table = 'events_local';"

# เทียบจำนวนแถวใน events_local ของทั้ง 2 replica ใน Shard 01
docker exec ch-s1-r1 clickhouse-client --query "SELECT 'ch-s1-r1' AS node, count() FROM shopflow.events_local;"
docker exec ch-s1-r2 clickhouse-client --query "SELECT 'ch-s1-r2' AS node, count() FROM shopflow.events_local;"
```

**สิ่งที่ผู้เรียนต้องเห็น:**
- `ch-s1-r2` อ่าน replication log จาก Keeper รู้ว่ามี part ใหม่ 1,000 แถวที่ตกหล่น จึงดึง part จาก `ch-s1-r1` (พอร์ต `9009`) โดยอัตโนมัติ
- ใน `system.replicas` ของ `ch-s1-r2`: `is_readonly = 0`, `active_replicas = 2`, และ `queue_size` + `absolute_delay` ลดลงจนเป็น **`0`**
- จำนวนแถวใน `shopflow.events_local` บน `ch-s1-r1` และ `ch-s1-r2` **เท่ากันเป๊ะ 100%**

---

## 4. Production Deployment & OS Tuning Checklist (11:05–11:10)

### 4.1 ทางเลือก Deployment
- **Docker Compose:** เหมาะสำหรับ Workshop / Dev / CI (`26.8` LTS)
- **VM + Official Package (`apt`/`yum`):** ตรงไปตรงมา คุม I/O และ kernel ได้เต็มที่
- **Kubernetes:** ใช้ **Official ClickHouse Kubernetes Operator** (`ClickHouseCluster` และ `KeeperCluster` CRDs) หรือ Altinity Operator
- **ClickHouse Cloud:** Managed service บน `SharedMergeTree` (ไม่ต้องดูแล OS/Keeper เอง)

### 4.2 Linux OS Tuning Checklist (สำหรับ Production VM/Bare-metal)
- ปิด **Swap** (`swapoff -a`) และปิด **Transparent Huge Pages (THP)** (`never`) เพื่อลด latency spike
- Mount filesystem (NVMe + **XFS** หรือ **ext4**) ด้วย option `noatime`
- เพิ่ม file descriptor limit (`nofile >= 262144`)
- ตั้ง **TTL** ให้ system log tables (`system.query_log`, `system.part_log`, `system.trace_log`) กันดิสก์เต็มเงียบ ๆ

### 4.3 5 สาเหตุที่มักพังตอน Deploy คลัสเตอร์จริง
1. **Keeper ไม่มี `<raft_configuration>` ตรงกัน:** รันแยกเป็น standalone 3 ตัว ไม่เกิด quorum
2. **Macro `{shard}` / `{replica}` ซ้ำกัน:** เกิด error `Replica already exists` ตอน `CREATE TABLE`
3. **ลืม `<internal_replication>true</internal_replication>`:** Distributed เขียนซ้ำทุก replica เสี่ยงข้อมูลเพี้ยน
4. **Firewall บล็อกพอร์ตระหว่างโหนด:** ต้องเปิด `9000` (หรือ TLS `9440`), `9009` (`9010`), `9181` (`9281`), `9234` (`9444`)
5. **ไม่ตั้ง TTL ให้ `system.query_log`:** ดิสก์เต็มหลังรันไปไม่กี่สัปดาห์จนโหนดหยุดรับ write

---

## 5. Misconceptions และ Checkpoint (11:10–11:15)

### ความเข้าใจผิดที่พบบ่อย (Misconceptions)
- **เข้าใจผิด:** *"ต้องมี ClickHouse Keeper 1 ตัวต่อ 1 Shard"*  
  **ความจริง:** Keeper quorum 3 โหนดชุดเดียวดูแลได้ทั้งคลัสเตอร์ (หลายสิบ shards ก็ได้) และใน Production ควรแยกเครื่อง Keeper ออกจาก ClickHouse Server ที่มี workload หนัก
- **เข้าใจผิด:** *"ต้องเข้าไปรัน `CREATE TABLE` ทีละเครื่องให้ครบทุกโหนด"*  
  **ความจริง:** ใช้ `ON CLUSTER <cluster_name>` ครั้งเดียวบนโหนดใดก็ได้ Keeper จะกระจาย DDL ให้ครบทั้งคลัสเตอร์
- **เข้าใจผิด:** *"เมื่อ `INSERT` สำเร็จบน `r1` ข้อมูลจะอยู่บน `r2` ทันที 100%"*  
  **ความจริง:** Replication เป็น async (ปกติเร็วมากระดับมิลลิวินาที แต่ไม่รับประกันทันทีเว้นแต่ตั้ง `insert_quorum`)

### Checkpoint · ท้ายบท (`labs/04-cluster/checkpoint.sql`)
ให้ผู้เรียนรัน checkpoint บน `ch-s1-r1` (หากเพิ่งทำ Failover Drill จำนวนแถวจะเป็น `201,000` หรือหากรัน `make lab4` ใหม่จะเป็น `200,000`):

```bash
docker exec -i ch-s1-r1 clickhouse-client --multiquery < labs/04-cluster/checkpoint.sql
```

*เกณฑ์ผ่าน:*
1. `total_distributed_rows` = `200,000` (หรือ `201,000` หลังเพิ่ม 1,000 แถวใน Failover Drill)
2. `system.replicas` แสดง `is_readonly = 0`, `absolute_delay = 0`, `queue_size = 0`

**คำถามส่งต่อ M07 (Materialized Views & Aggregation Pipelines):**  
> *"ตอนนี้เรามีคลัสเตอร์ที่ทนโหนดล่มได้และขยายได้แล้ว แต่ถ้า Dashboard ต้องแสดงยอดขายรายนาทีจากตารางหลายร้อยล้านแถวทุก ๆ 5 วินาที เราจะทำอย่างไรให้ ClickHouse คำนวณผลรวมรอไว้ล่วงหน้าตั้งแต่ตอน `INSERT` โดยไม่ต้อง scan ตารางดิบซ้ำ ๆ?"*

---

## รวมลิงก์อ้างอิง (ClickHouse Official Documentation)
- [Deploying a ClickHouse Cluster](https://clickhouse.com/docs/architecture/cluster-deployment)
- [ClickHouse Keeper Configuration](https://clickhouse.com/docs/guides/sre/keeper/clickhouse-keeper)
- [Production Linux OS Tuning / Hardware & OS Recommendations](https://clickhouse.com/docs/operations/tips)
- [Official ClickHouse Kubernetes Operator](https://clickhouse.com/docs/clickhouse-operator)
- [`insert_distributed_sync` Setting](https://clickhouse.com/docs/operations/settings/settings#insert_distributed_sync)
- [System Table: `system.clusters`](https://clickhouse.com/docs/reference/system-tables/clusters)
- [System Table: `system.zookeeper`](https://clickhouse.com/docs/reference/system-tables/zookeeper)

ถัดไป: [M07 · Materialized Views & Aggregation Pipelines](M07-materialized-views.md)
