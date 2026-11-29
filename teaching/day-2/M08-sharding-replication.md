# M08 · Sharding & Replication

**Day 2 · 09:00–09:10 (Recap Day 1) · 09:10–09:50 · 40 นาที (บรรยาย + ออกแบบ Topology)**  
**สภาพแวดล้อม Lab:** ClickHouse `26.8` (LTS) Cluster 2×2 + Keeper 3 โหนด (`compose/cluster-2x2.yml` — ลงมือปฏิบัติจริงใน Lab 4 / M11)  
เอกสารชุดนี้จัดทำสำหรับผู้สอน (ใช้เป็นบทพูด สไลด์ และคู่มือคุมคลาส) และผู้เรียน (ใช้อ่านทบทวนพร้อมลิงก์อ้างอิงทางการ)

---

## เป้าหมายการเรียนรู้ (Learning Objectives)

เมื่อจบ M08 ผู้เรียนจะสามารถ:
1. แยกความแตกต่างระหว่าง **Cluster**, **Shard** และ **Replica** พร้อมอธิบายได้ว่าเมื่อไหร่ควรเพิ่ม shard และเมื่อไหร่ควรเพิ่ม replica
2. อธิบายเหตุผลที่ **ClickHouse Keeper** ต้องใช้จำนวนโหนดเป็นเลขคี่ (3 หรือ 5 โหนด) ตามหลัก **Raft Quorum** และระบุได้ว่า Keeper เก็บ metadata อะไรบ้าง
3. อธิบายการทำงานร่วมกันของ `ReplicatedMergeTree`, `Distributed` engine, `<internal_replication>true</internal_replication>` และคำสั่ง `ON CLUSTER` ได้อย่างถูกต้อง
4. ออกแบบ Topology แบบ 2 shards × 2 replicas และประเมิน trade-off ของ **Sharding Key** (`cityHash64(user_id)` vs `rand()`) รวมถึงข้อจำกัดเรื่อง **Resharding** และความต่างของ `SharedMergeTree` บน ClickHouse Cloud ได้

---

## ตารางคุมเวลา (Run-of-Show · 10 + 40 นาที)

| เวลา | หัวข้อ / บนจอ | กิจกรรมและบทบาทผู้สอน |
|---|---|---|
| 09:00–09:10 | **Recap Day 1 (10 นาที)** | ทบทวน 3 แกนหลักของ Day 1: Columnar + MergeTree Parts (`M01`), Sorting Key & Data Modeling (`M02`–`M04`), Batch Ingestion & Deduplication (`M05`–`M06`) เพื่อเชื่อมสู่คำถาม "ถ้าเครื่องเดียวไม่พอทำอย่างไร?" |
| 09:10–09:18 | **Cluster vs Shard vs Replica** | แยกเป้าหมายของ Sharding (Capacity/Write Scale-out) ออกจาก Replication (HA/Read Concurrency) |
| 09:18–09:25 | **ClickHouse Keeper & Raft Quorum** | พิสูจน์สูตร $\lfloor N/2 \rfloor + 1$ ทำไม 2 โหนดแย่กว่า 1 โหนด และ Keeper เก็บอะไรบ้าง |
| 09:25–09:35 | **`ReplicatedMergeTree`, `Distributed` และ `ON CLUSTER`** | ไล่เส้นทาง Write/Read บนแผนภาพ `cluster_2x2` + อธิบาย `<internal_replication>true</internal_replication>` |
| 09:35–09:42 | **Sharding Key, Query Patterns, Resharding & Cloud** | เทียบ `cityHash64(user_id)` vs `rand()`, `GLOBAL JOIN`, ความจริงเรื่อง Resharding และภาพรวม `SharedMergeTree` |
| 09:42–09:50 | **ออกแบบ Topology + Misconceptions + Checkpoint** | กิจกรรมออกแบบสั้น ๆ ล้างความเข้าใจผิด ตรวจ Checkpoint และส่งต่อ M10 |

> **แผนสำรองหากเวลาขาด (เหลือ < 30 นาที):** รวบช่วง Recap เหลือ 5 นาที และย่อส่วน `GLOBAL JOIN` กับ `SharedMergeTree` เป็นการสรุป 1 นาที เพื่อรักษาเวลาอธิบายแผนภาพ `cluster_2x2`, `internal_replication` และ Checkpoint ให้ครบก่อนเข้า M10

---

## 0. Recap Day 1 · เชื่อมจาก Single Node สู่ Cluster (09:00–09:10)

**ข้อความบนสไลด์:**
> **Day 1 Recap — 3 กฎเหล็กที่ติดตัวมาวันนี้**  
> 1. ข้อมูลเก็บเป็น **Immutable Parts** (เรียงตาม `ORDER BY`) แล้ว merge ใน background  
> 2. ความเร็ว query ขึ้นอยู่กับ **Sorting Key** และการอ่านคอลัมน์เท่าที่จำเป็น  
> 3. การเขียนต้องเป็น **Batch** (หลีกเลี่ยง Too many parts)  
> **คำถามเปิด Day 2:** *"ถ้าข้อมูลโตจน 1 เครื่องเก็บไม่ไหว หรือเครื่องเดียวล่มแล้ว Dashboard ดับทั้งบริษัท เราจะขยาย ClickHouse อย่างไร?"*

**บทพูดผู้สอน:**
> "เมื่อวานเราอยู่กับ ClickHouse 1 เครื่อง (`ch-single`) มาตลอดทั้งวัน ซึ่งในโลกจริงเครื่องเดียวรับได้หลายสิบล้านถึงร้อยล้านแถวสบาย ๆ แต่พอระบบโตขึ้น เราจะเจอ 2 โจทย์ใหญ่พร้อมกัน โจทย์แรกคือ **เครื่องเดียวล่มไม่ได้** (ต้องการ High Availability) โจทย์ที่สองคือ **ดิสก์หรือ CPU เครื่องเดียวไม่พอ** (ต้องการ Scale-out) วันนี้เราจะเปิดด้วย M08 เพื่อเข้าใจสถาปัตยกรรมคลัสเตอร์ให้ขาด ก่อนจะไปดูเรื่อง Config ใน M10 แล้วลงมือ deploy คลัสเตอร์ 7 container จริง ๆ ใน Lab 4 ครับ"

---

## 1. Cluster vs Shard vs Replica — คนละเรื่องกัน (09:10–09:18)

**ข้อความบนสไลด์:**
> - **Cluster** = กลุ่มของโหนด ClickHouse ที่รู้จักกันผ่าน `<remote_servers>`
> - **Shard** = การแบ่งข้อมูลตามแนวนอน (**Horizontal Partitioning**) → ขยาย **Storage / CPU / Write throughput**
> - **Replica** = สำเนา (**Copy**) ของข้อมูลใน Shard เดียวกัน → เพิ่ม **High Availability (HA)** และ **Read concurrency**
> - **Sharding ≠ Replication** — เลือกขยายแยกจากกันได้ตามคอขวดจริง

**บทพูดผู้สอน:**
> "คำถามแรกที่คนเพิ่งเริ่มทำคลัสเตอร์มักสับสนคือ 'มี 4 เครื่อง แปลว่าเก็บข้อมูลได้ 4 เท่าใช่ไหม?' คำตอบคือ **ไม่เสมอไป** ขึ้นอยู่กับว่าเราจัด 4 เครื่องนั้นเป็นกี่ Shard และกี่ Replica  
> - ถ้าจัดเป็น **2 Shards × 2 Replicas** (แบบ `cluster_2x2` ในคอร์สนี้) ข้อมูลจะถูกหั่นครึ่งออกเป็น 2 ส่วน (Shard 01 กับ Shard 02) ดังนั้นพื้นที่เก็บข้อมูลรวมเพิ่มเป็น **2 เท่า** (ไม่ใช่ 4 เท่า) เพราะอีก 2 เครื่องทำหน้าที่เป็นสำเนา (Replica) คอยรับมือเวลาเครื่องหลักล่มและช่วยแบ่งเบา query อ่านพร้อมกันหลาย ๆ คน  
> - จำง่าย ๆ ครับ: **Shard แก้ปัญหาจุไม่พอ/เขียนไม่ทัน/CPU ไม่พอ** ส่วน **Replica แก้ปัญหาเครื่องล่มแล้วระบบดับ/คนอ่านพร้อมกันเยอะเกิน**"

| แนวคิด | หน้าที่หลัก | สิ่งที่ได้เพิ่มเมื่อขยาย | ต้นทุนที่ต้องแลก |
|---|---|---|---|
| **Shard** | แบ่งข้อมูลออกเป็นส่วน ๆ ไม่ซ้ำกัน | Storage capacity, CPU parallelism, Write scale-out | Query ข้าม shard ต้อง scatter-gather, `JOIN`/`GROUP BY` ซับซ้อนขึ้น, reshard ยาก |
| **Replica** | เก็บสำเนาข้อมูลชุดเดียวกันใน shard เดียวกัน | High Availability (ทนโหนดล่ม), Read concurrency | พื้นที่ดิสก์เพิ่มตามจำนวน replica, มี replication lag (async), ต้องมี Keeper |

---

## 2. ClickHouse Keeper และหลักการ Raft Quorum (09:18–09:25)

**ข้อความบนสไลด์:**
> **ClickHouse Keeper** (เขียนด้วย C++, แทน ZooKeeper, ใช้โปรโตคอล **Raft**)  
> - เก็บเฉพาะ **Metadata**: รายชื่อ Replica, Replication Log/Queue, DDL Queue (`/clickhouse/task_queue/ddl`), Block Hashes (Deduplication)  
> - **ไม่ได้เก็บข้อมูลตารางจริง!**  
> - สูตร Quorum: $\text{Quorum} = \lfloor N / 2 \rfloor + 1$

| จำนวน Keeper ($N$) | Quorum ที่ต้องการ | ทนโหนดล่มได้สูงสุด | หมายเหตุเชิงปฏิบัติ |
|---|---|---|---|
| 1 โหนด | 1 | 0 | ใช้ได้แค่ Dev/Test — ล่มเมื่อไหร่ทุก Replica กลายเป็น `readonly` |
| **2 โหนด** | **2** | **0** | **ห้ามใช้!** แย่กว่า 1 โหนด เพราะมี 2 จุดที่พังได้ แต่ล่มแค่ 1 ตัวก็เสีย quorum ทั้งคู่ |
| **3 โหนด** | **2** | **1** | **มาตรฐาน Production** (ใช้ใน `cluster_2x2` ของ Lab 4) |
| 5 โหนด | 3 | 2 | ใช้เมื่อต้องการทำ Rolling maintenance โดยยังทนโหนดล่มซ้อนได้อีก 1 ตัว |

**บทพูดผู้สอน:**
> "หลายทีมเคยสงสัยว่า 'งบจำกัด วาง Keeper แค่ 2 ตัวเพื่อทำ HA ได้ไหม?' คำตอบคือ **ห้ามเด็ดขาด** ครับ เพราะ Raft ต้องได้เสียงข้างมากเกินครึ่งคือ $\lfloor N/2 \rfloor + 1$ ถ้ามี 2 ตัว ครึ่งหนึ่งคือ 1 บวก 1 ได้ 2 แปลว่าต้องอยู่ครบทั้ง 2 ตัวถึงจะทำงานได้ ถ้าตัวใดตัวหนึ่งดับ อีกตัวจะไม่กล้าตัดสินใจเพราะไม่รู้ว่าอีกฝั่งดับจริงหรือแค่สายเน็ตขาด (ป้องกัน Split-Brain) ผลคือ 2 ตัวมีโอกาสพังสูงกว่า 1 ตัวเกือบสองเท่าแต่ทน failure ไม่ได้เลย ดังนั้น Production ขั้นต่ำคือ **3 โหนด** เสมอครับ  
> และอีกจุดที่ต้องจำคือ Keeper **ไม่เก็บข้อมูลตารางจริง** เก็บแค่ metadata เล็ก ๆ เช่น รายชื่อ part ใหม่ที่ replica อื่นต้องไปดึง และคิวคำสั่ง `ON CLUSTER` ดังนั้น Keeper 3 โหนดชุดเดียวดูแลคลัสเตอร์ ClickHouse ได้ทั้งคลัสเตอร์ ไม่ต้องตั้ง 1 ตัวต่อ 1 shard ครับ"

---

## 3. สถาปัตยกรรม `cluster_2x2`: `ReplicatedMergeTree`, `Distributed` และ `ON CLUSTER` (09:25–09:35)

### แผนภาพ Topology ของ `cluster_2x2` (2 Shards × 2 Replicas + 3 Keepers)

```mermaid
flowchart TB
    Client["Client / App / Dashboard"]

    subgraph KeeperEnsemble["ClickHouse Keeper Ensemble (Raft Quorum = 2/3)"]
        K1["keeper-1 (id=1 · :9181 / Raft :9234)"]
        K2["keeper-2 (id=2 · :9181 / Raft :9234)"]
        K3["keeper-3 (id=3 · :9181 / Raft :9234)"]
        K1 <--> K2
        K2 <--> K3
        K1 <--> K3
    end

    subgraph Cluster["ClickHouse Cluster: cluster_2x2"]
        subgraph Shard1["Shard 01 (internal_replication = true)"]
            S1R1["ch-s1-r1\nDistributed: events_dist\nReplicatedMergeTree: events_local"]
            S1R2["ch-s1-r2\nDistributed: events_dist\nReplicatedMergeTree: events_local"]
            S1R1 <-->|"Fetch Parts (:9009 / TLS :9010)"| S1R2
        end

        subgraph Shard2["Shard 02 (internal_replication = true)"]
            S2R1["ch-s2-r1\nDistributed: events_dist\nReplicatedMergeTree: events_local"]
            S2R2["ch-s2-r2\nDistributed: events_dist\nReplicatedMergeTree: events_local"]
            S2R1 <-->|"Fetch Parts (:9009 / TLS :9010)"| S2R2
        end
    end

    Client -->|"INSERT / SELECT via events_dist"| S1R1
    S1R1 -.->|"Route Shard 02 data/query (:9000)"| S2R1
    Shard1 <-->|"Metadata / DDL Queue (:9181)"| KeeperEnsemble
    Shard2 <-->|"Metadata / DDL Queue (:9181)"| KeeperEnsemble
```

### 3.1 `ReplicatedMergeTree` vs `Distributed` Engine

**ข้อความบนสไลด์:**
> 1. **`ReplicatedMergeTree('/clickhouse/tables/{shard}/shopflow/events_local', '{replica}')`**
>    - เก็บข้อมูลจริงบน local disk ของแต่ละโหนด
>    - เขียน metadata/log ลง Keeper แล้วอีก replica ดึง data parts ไปตรง ๆ ระหว่างโหนด (`:9009` HTTP หรือ `:9010` HTTPS)
>    - ผสมได้กับ MergeTree ตระกูลอื่น เช่น `ReplicatedReplacingMergeTree`, `ReplicatedAggregatingMergeTree`
> 2. **`Distributed(cluster_2x2, shopflow, events_local, cityHash64(user_id))`**
>    - **ไม่เก็บข้อมูลจริง** เป็นเสมือน router/view
>    - ขา `SELECT`: กระจาย query ไปยัง 1 replica ของทุก shard (scatter) แล้วรวมผลกลับมาที่โหนด initiator (gather)
>    - ขา `INSERT`: คำนวณ sharding key แล้วส่งแถวไปยัง shard ปลายทาง

### 3.2 ทำไมต้อง `<internal_replication>true</internal_replication>`

**บทพูดผู้สอน:**
> "ในไฟล์ `compose/config/cluster-2x2.xml` ของเรา ใต้ `<shard>` ทุกอันจะตั้ง `<internal_replication>true</internal_replication>` ไว้เสมอ ทำไมสำคัญมาก?  
> - เมื่อเป็น **`true`**: เวลา client ส่ง `INSERT` เข้าตาราง `Distributed` โหนด initiator จะส่งข้อมูลของ Shard 01 ไปให้แค่ **1 replica** (เช่น `ch-s1-r1`) จากนั้น `ReplicatedMergeTree` จะจดลง Keeper แล้วให้ `ch-s1-r2` ดึงไปเอง ถ้า `ch-s1-r2` กำลังดับอยู่ พอกลับมาออนไลน์มันก็จะดึงของที่ตกหล่นไปเองครบถ้วน แถมมี block deduplication ด้วย  
> - ถ้าเผลอปล่อยเป็น **`false`**: ตาราง `Distributed` จะพยายามส่งข้อมูลไปเขียนเองลงทั้ง `r1` และ `r2` ถ้าตอนนั้น `r2` ล่ม ข้อมูลสองเครื่องจะไม่เท่ากันทันที (split-brain) หรือถ้าเป็น `ReplicatedMergeTree` อยู่แล้วจะยิ่งซ้ำซ้อนและสร้างภาระโดยไม่จำเป็นครับ"

### 3.3 `ON CLUSTER` และ Macros (`{shard}`, `{replica}`)

```sql
CREATE TABLE shopflow.events_local ON CLUSTER cluster_2x2
(
    event_time DateTime,
    user_id    UInt32,
    ...
)
ENGINE = ReplicatedMergeTree('/clickhouse/tables/{shard}/shopflow/events_local', '{replica}')
PARTITION BY toYYYYMM(event_time)
ORDER BY (event_type, toDate(event_time), user_id);
```

- คำสั่ง `ON CLUSTER cluster_2x2` จะเขียน DDL เข้า Keeper ที่ `/clickhouse/task_queue/ddl` แล้วทุกโหนดในคลัสเตอร์จะหยิบไปรันพร้อมแทนค่า `{shard}` (`01`/`02`) และ `{replica}` (`r1`/`r2`) จาก `<macros>` ใน config ของตัวเอง
- ทำให้โหนด `ch-s1-r1` และ `ch-s1-r2` ชี้ไป Keeper path เดียวกัน (`/clickhouse/tables/01/...`) แต่คนละชื่อ replica (`r1` vs `r2`) จึงรู้ทันทีว่าต้อง replicate ข้อมูลกันเอง

---

## 4. Sharding Key, Query Patterns, Resharding & Cloud (09:35–09:42)

### 4.1 Sharding Key Trade-offs: `cityHash64(user_id)` vs `rand()`

| เกณฑ์พิจารณา | `cityHash64(user_id)` | `rand()` |
|---|---|---|
| **การกระจายข้อมูล (Balance)** | กระจายดีถ้า cardinality สูง แต่เสี่ยง **Hot Shard / Data Skew** หากมี user รายใหญ่/bot ยิง event มหาศาล | กระจายเท่ากันทุก shard แน่นอน 100% (ไม่มี skew) |
| **`GROUP BY` Efficiency** | ถ้า `GROUP BY user_id` สามารถเปิด `distributed_group_by_no_merge = 1` เพื่อไม่ต้องรวม state ซ้ำที่ initiator (ประหยัด RAM มาก) | ทำไม่ได้ ต้องส่ง state มารวมที่ initiator เสมอ |
| **Colocated `JOIN`** | Join 2 ตารางที่ shard ด้วย `user_id` เหมือนกันแบบ local บนแต่ละ shard ได้ | ไม่สามารถ colocate ตาม entity ได้ |
| **เหมาะกับงานแบบไหน** | วิเคราะห์ระดับ user/tenant, funnel, retention (แบบ ShopFlow ใน Lab 4) | Log/Telemetry ที่ query กรองตามเวลาและ aggregate ระดับภาพรวมเป็นหลัก |

### 4.2 Distributed Query Patterns ที่ต้องระวัง
- **`GROUP BY` รวมที่ Initiator:** ขา `SELECT` จากตาราง `Distributed` โหนดที่รับ query (initiator) จะรับผลลัพธ์ขั้นกลางจากทุก shard มารวมใน RAM ของตัวเอง — ถ้า high-cardinality `GROUP BY` อาจกิน RAM โหนด initiator จน OOM (ยกเว้น group by sharding key แล้วเปิด `distributed_group_by_no_merge = 1`)
- **`GLOBAL JOIN`:** เมื่อ `JOIN` ตาราง `Distributed` กับตาราง `Distributed` อีกตัว ถ้าใช้ `JOIN` ปกติ ทุก shard จะไป query ตารางฝั่งขวาครบทุก shard (เกิด $N^2$ query amplification) ต้องใช้ `GLOBAL JOIN` เพื่อคำนวณตารางฝั่งขวาครั้งเดียวที่ initiator แล้ว broadcast ผลลัพธ์ไปทุก shard

### 4.3 Consistency & Resharding Reality
- **Async Replication โดย default:** หลัง `INSERT` เสร็จที่ `r1` ตัว `r2` อาจตามหลังอยู่เสี้ยววินาที (ตรวจด้วย `system.replicas` ดูคอลัมน์ `absolute_delay` และ `queue_size`) หากต้องการการันตีว่าเขียนลงครบหลาย replica ก่อนตอบกลับ สามารถตั้ง `insert_quorum` ได้แต่ต้องแลกกับ write latency ที่สูงขึ้น
- **Resharding Reality:** ClickHouse **ไม่ auto-rebalance** เมื่อคุณเพิ่ม Shard 03 เข้ามาในคลัสเตอร์ ข้อมูลเก่าใน Shard 01 และ 02 จะอยู่ที่เดิมทั้งหมด แนวทางจัดการในโลกจริงคือ:
  1. ปรับ `<weight>` ใน `<remote_servers>` ให้ traffic การเขียนใหม่เทไปที่ shard ใหม่มากขึ้น (รอข้อมูลเก่าหมดอายุตาม TTL)
  2. หากต้องการย้ายข้อมูลเก่าทันที ต้องย้ายแบบ manual ด้วย `DETACH`/`ATTACH PARTITION` หรือ `INSERT INTO ... SELECT` (หรือเครื่องมืออย่าง `clickhouse-copier`)

### 4.4 ภาพรวม 1 สไลด์: Self-Managed (`ReplicatedMergeTree`) vs ClickHouse Cloud (`SharedMergeTree`)
- **Self-Managed OSS (ที่เรียนในคอร์สนี้):** ใช้ `ReplicatedMergeTree` — ข้อมูลอยู่บน local disk (NVMe/EBS) ของแต่ละโหนด, replica ส่ง parts ให้กันโดยตรง, การเพิ่มลดโหนดต้องวางแผนเรื่อง shard/replica และ storage เอง
- **ClickHouse Cloud:** ใช้ **`SharedMergeTree`** — แยก Storage (Object Storage อย่าง S3/GCS/Azure Blob) ออกจาก Compute, ทำ leaderless replication ผ่าน Keeper ทำให้ขยายหรือลดจำนวน Compute node ได้ทันทีโดยไม่ต้องก๊อปปี้ข้อมูลข้ามเครื่อง

---

## 5. กิจกรรมออกแบบ Topology + Misconceptions + Checkpoint (09:42–09:50)

### กิจกรรมสั้น (3 นาที): เลือก Topology ให้ ShopFlow
**โจทย์:** ทีม ShopFlow มีข้อมูลวันละ 200 GB เก็บย้อนหลัง 90 วัน (หลังบีบอัด ~4 TB) มี dashboard ผู้บริหารที่ห้ามล่ม และ query หลักคือ `GROUP BY user_id` เพื่อทำ cohort/funnel
- **คำถาม 1:** ถ้าแต่ละเครื่องใส่ดิสก์ใช้งานได้จริง 3 TB ควรใช้กี่ Shard และกี่ Replica?
  - *เฉลย:* อย่างน้อย **2 Shards** (เก็บได้ ~6 TB พอสำหรับ 4 TB + headroom สำหรับ merge) × **2 Replicas** (เพื่อ HA) + **Keeper 3 โหนด**
- **คำถาม 2:** ควรเลือก Sharding Key เป็น `cityHash64(user_id)` หรือ `rand()`?
  - *เฉลย:* `cityHash64(user_id)` เพราะ query หลัก `GROUP BY user_id` ทำให้เปิด `distributed_group_by_no_merge = 1` ได้ แต่ต้อง monitor data skew ของ user รายใหญ่

### ความเข้าใจผิดที่พบบ่อย (Misconceptions)
- **เข้าใจผิด:** *"ตาราง `Distributed` เก็บข้อมูลไว้ข้างในเหมือนตารางปกติ"*  
  **ความจริง:** `Distributed` ไม่เก็บข้อมูลเลย เป็นแค่ชั้น routing ไปยัง local table (`events_local`) บนแต่ละ shard (ยกเว้นไฟล์ buffer ชั่วคราวตอน async distributed insert)
- **เข้าใจผิด:** *"เปลี่ยน Sharding Key ทีหลังได้ง่ายแค่แก้ `CREATE TABLE`"*  
  **ความจริง:** ข้อมูลที่ถูกเขียนลง shard ไปแล้วไม่ถูกย้ายตาม ต้องทำ data migration/re-ingest ใหม่ทั้งหมด
- **เข้าใจผิด:** *"Keeper 2 ตัวทำ HA ได้แล้ว"*  
  **ความจริง:** 2 ตัวต้องการ quorum 2 ตัว ล่มแค่ 1 ตัวระบบก็หยุดรับ write ทันที — ต้องใช้ 3 (หรือ 5) โหนดเสมอ
- **เข้าใจผิด:** *"Replica ไม่ขึ้น error แปลว่าข้อมูลตรงกับอีกฝั่งแล้ว 100%"*  
  **ความจริง:** Replication เป็น async อาจมี lag ค้างอยู่ ต้องตรวจ `absolute_delay` และ `queue_size` ใน `system.replicas`

### Checkpoint · ท้ายบท
1. **คำถาม:** ใน `cluster_2x2` หาก Client ส่ง `INSERT` เข้า `events_dist` บน `ch-s1-r1` และแถวนั้นถูก hash ไปลง Shard 02 ข้อมูลจะเดินทางผ่านโหนดไหนบ้างเมื่อ `<internal_replication>true</internal_replication>`?  
   *เกณฑ์ผ่าน:* ตอบได้ว่า `ch-s1-r1` ส่งไปแค่ 1 replica ของ Shard 02 (เช่น `ch-s2-r1`) จากนั้น `ch-s2-r1` บันทึก metadata ลง Keeper แล้ว `ch-s2-r2` ดึง part ไปเอง
2. **คำถาม:** ทำไม ClickHouse Keeper ถึงต้องมี 3 โหนดแทนที่จะเป็น 2 โหนด?  
   *เกณฑ์ผ่าน:* อธิบายสูตร Raft quorum ($\lfloor N/2 \rfloor + 1$) ได้ว่า $N=2$ ทน failure ได้ 0 โหนด ส่วน $N=3$ ทนได้ 1 โหนด

**คำถามส่งต่อ M10:**  
> *"ตอนนี้เราเห็นภาพรวมของคลัสเตอร์ 2×2 แล้ว แต่ก่อนจะสั่ง `make up-cluster` ใน Lab 4 เราจะตั้งค่า `<remote_servers>`, `<macros>`, `max_threads` และสิทธิ์ผู้ใช้ใน ClickHouse 26.8 อย่างไรโดยไม่ให้ไฟล์ config ชนกัน?"*

---

## รวมลิงก์อ้างอิง (ClickHouse Official Documentation)
- [Replication & `ReplicatedMergeTree`](https://clickhouse.com/docs/engines/table-engines/mergetree-family/replication)
- [`Distributed` Table Engine](https://clickhouse.com/docs/engines/table-engines/special/distributed)
- [ClickHouse Keeper](https://clickhouse.com/docs/guides/sre/keeper/clickhouse-keeper)
- [Distributed DDL Queries (`ON CLUSTER`)](https://clickhouse.com/docs/sql-reference/distributed-ddl)
- [`GLOBAL` in `IN` / `JOIN` Clauses](https://clickhouse.com/docs/sql-reference/operators/in#distributed-subqueries)
- [`SharedMergeTree` (ClickHouse Cloud)](https://clickhouse.com/docs/cloud/reference/shared-merge-tree)
- [System Table: `system.replicas`](https://clickhouse.com/docs/reference/system-tables/replicas)

ถัดไป: [M10 · Configuring ClickHouse](M10-configuration.md)
