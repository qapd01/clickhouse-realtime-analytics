# M10 · Configuring ClickHouse

**Day 2 · 09:50–10:05 · 15 นาที (บรรยาย · ลงมือทำใน Lab 4)**  
**สภาพแวดล้อม Lab:** ClickHouse `26.8` (LTS) Cluster 2×2 (`compose/cluster-2x2.yml`, `compose/config/cluster-2x2.xml` — ทดสอบ setting 3 ระดับใน Lab 4)  
เอกสารชุดนี้จัดทำสำหรับผู้สอน (ใช้เป็นบทพูด สไลด์ และคู่มือคุมคลาส) และผู้เรียน (ใช้อ่านทบทวนพร้อมลิงก์อ้างอิงทางการ)

---

## เป้าหมายการเรียนรู้ (Learning Objectives)

เมื่อจบ M10 ผู้เรียนจะสามารถ:
1. แยกบทบาทของ `config.xml` + `config.d/*.xml` ออกจาก `users.xml` + `users.d/*.xml` และเข้าใจแนวทาง override โดยไม่แก้ไฟล์หลัก
2. อธิบายลำดับความสำคัญ (**Precedence**) ของ Setting ตั้งแต่ระดับ Default → Profile/User → Session (`SET`) → Query (`SETTINGS`) และตรวจสอบค่าจริงผ่าน `system.settings` ได้
3. ระบุข้อควรระวังเฉพาะของ **ClickHouse 26.8 บน Docker** (`default-user.xml`, `CLICKHOUSE_USER`, `CLICKHOUSE_DEFAULT_ACCESS_MANAGEMENT=1`, `<secret>`) และรายการ **TLS Ports** สำหรับ Production ได้

---

## ตารางคุมเวลา (Run-of-Show · 15 นาที)

| เวลา | หัวข้อ / บนจอ | กิจกรรมและบทบาทผู้สอน |
|---|---|---|
| 09:50–09:54 | **โครงสร้าง Config (`config.d/` vs `users.d/`) + SQL RBAC** | แยก Server config vs User config, Hot reload ด้วย `SYSTEM RELOAD CONFIG` และกฎห้ามผสม `users.xml` กับ SQL user เดียวกัน |
| 09:54–09:58 | **Setting Precedence 3 ระดับ + Resource Limits** | ไล่แผนภาพ Precedence, preview ผลลัพธ์ `max_threads` (`auto(8)` → `2` → `1`) ใน Lab 4 และชี้ memory limits สำคัญ |
| 09:58–10:02 | **ClickHouse 26.8 Docker Gotcha + Production TLS Ports** | อธิบายปัญหา `default-user.xml` ที่ล็อก `127.0.0.1`, การใส่ `<secret>` และตาราง TLS Ports 5 พอร์ต |
| 10:02–10:05 | **Misconceptions + Checkpoint (3 สถานการณ์) + พักเบรก** | ทดสอบตัดสินใจเลือกชั้นของ setting 3 เคส ก่อนเบรก 10:05–10:20 แล้วเข้า Lab 4 (M11) |

> **แผนสำรองหากเวลาขาด (เหลือ < 10 นาที):** เน้นเฉพาะ 2 เรื่องที่ใช้ใน Lab 4 ทันที คือ (1) ลำดับ Precedence (`default` → `SET` → `SETTINGS`) และ (2) Docker 26.8 gotcha (`CLICKHOUSE_USER` + `<secret>`) ส่วนตาราง TLS Ports และ Profiles ให้ผู้เรียนใช้อ้างอิงจากเอกสารนี้

---

## 1. โครงสร้างไฟล์ Config และ SQL-Driven Access Control (09:50–09:54)

**ข้อความบนสไลด์:**
> - **`/etc/clickhouse-server/config.xml` + `config.d/*.xml`**  
>   ระดับ **Server**: ports, paths, `<remote_servers>`, `<zookeeper>`, `<macros>`, storage, `<prometheus>` (`:9363/metrics`)  
> - **`/etc/clickhouse-server/users.xml` + `users.d/*.xml`**  
>   ระดับ **Access**: users, settings profiles, quotas, network ACL  
> - **กฎเหล็ก:** อย่าแก้ `config.xml`/`users.xml` ตรง ๆ → วางไฟล์ override ใน `config.d/` และ `users.d/` (และใช้ `<include_from>` เมื่อแชร์ค่าข้ามหลายโหนด)  
> - **Hot Reload:** การแก้ config ส่วนใหญ่ไม่ต้อง restart แค่รัน `SYSTEM RELOAD CONFIG`

**บทพูดผู้สอน:**
> "ใน ClickHouse ไฟล์ตั้งค่าถูกแบ่งชัดเจนเป็น 2 ฝั่งครับ ฝั่ง `config.xml` คุมตัวเครื่องและคลัสเตอร์ เช่น พอร์ตอะไร รู้จัก shard ไหน ต่อ Keeper ตัวไหน ส่วนฝั่ง `users.xml` คุมเรื่องคนใช้ เช่น user นี้ได้ profile อะไร ใช้ RAM สูงสุดเท่าไหร่  
> สิ่งที่ห้ามทำใน Production คือการไปแก้ไฟล์หลักตรง ๆ เพราะเวลาอัปเกรด package ไฟล์อาจถูกทับหรือ conflict ให้สร้างไฟล์ย่อยใน `config.d/*.xml` (เหมือนที่เรา mount `cluster-2x2.xml` เข้าไปที่ `/etc/clickhouse-server/config.d/cluster.xml` ใน Lab 4) ซึ่ง ClickHouse จะ merge ตามลำดับชื่อไฟล์ครับ"

### SQL-Driven Access Control (`CLICKHOUSE_DEFAULT_ACCESS_MANAGEMENT=1`)
- เมื่อเปิด `CLICKHOUSE_DEFAULT_ACCESS_MANAGEMENT=1` (ใน Docker env) หรือ `<access_management>1</access_management>` ใน XML เราสามารถจัดการสิทธิ์ผ่าน SQL ได้ทันที:
  ```sql
  CREATE SETTINGS PROFILE dashboard_profile SETTINGS max_threads = 4, max_execution_time = 10;
  CREATE ROLE bi_reader;
  GRANT SELECT ON shopflow.* TO bi_reader;
  CREATE USER metabase IDENTIFIED WITH sha256_password BY 'strong_pass'
      DEFAULT ROLE bi_reader SETTINGS PROFILE 'dashboard_profile';
  CREATE ROW POLICY tenant_th ON shopflow.events_dist FOR SELECT USING country = 'TH' TO bi_reader;
  ```
- **ข้อควรระวังสำคัญ:** **ห้ามจัดการ user เดียวกันทั้งใน `users.xml` และผ่านคำสั่ง SQL พร้อมกัน** ให้เลือกใช้ SQL-Driven RBAC เป็นมาตรฐานสำหรับ user ทีม/แอป และเก็บ `users.xml` ไว้เฉพาะ bootstrap/admin ขั้นต่ำ

---

## 2. ลำดับความสำคัญของ Setting (Precedence) และ Resource Limits (09:54–09:58)

### แผนภาพลำดับ Precedence ("หลังชนะหน้าเสมอ")

```mermaid
flowchart LR
    L1["1. Server Default"] --> L2["2. Settings Profile"]
    L2 --> L3["3. Default Roles"]
    L3 --> L4["4. User"]
    L4 --> L5["5. Session (SET ...)"]
    L5 --> L6["6. Query (SETTINGS ...)"]
```

### ตัวอย่างการทดสอบ 3 ระดับ (ตรงกับ Lab 4 · `labs/04-cluster/solution.sql`)

```sql
-- 1) ค่า Default จาก Server / Profile
SELECT 'default' AS level, value FROM system.settings WHERE name = 'max_threads';
-- ผลลัพธ์ที่ตรวจสอบแล้ว (บนเครื่อง 8 cores): auto(8)

-- 2) ทับค่าระดับ Session (มีผลกับทุก query ถัดไปใน connection นี้)
SET max_threads = 2;
SELECT 'session_SET' AS level, value FROM system.settings WHERE name = 'max_threads';
-- ผลลัพธ์: 2

-- 3) ทับค่าระดับ Query (ชนะทุกชั้น และมีผลเฉพาะคำสั่งนี้เท่านั้น)
SELECT 'query_SETTINGS' AS level, value
FROM system.settings WHERE name = 'max_threads'
SETTINGS max_threads = 1;
-- ผลลัพธ์: 1
```

**บทพูดผู้สอน:**
> "เวลา debug ว่าทำไม query นี้โดนตัด memory หรือวิ่งช้า ให้ไล่จากปลายทางย้อนกลับครับ เพราะ **ชั้นหลังชนะชั้นหน้าเสมอ** Query-level `SETTINGS` ชนะ Session-level `SET` และ Session ชนะ Profile/User เวลาไม่แน่ใจว่าค่าที่ active อยู่คืออะไร ให้คิวรี `system.settings` ดูได้ทันที เดี๋ยวใน Lab 4 เราจะได้รัน 3 คำสั่งนี้จริง ๆ เพื่อเห็น `max_threads` เปลี่ยนจาก `auto(8)` เป็น `2` และ `1` ครับ"

### Profiles และ Resource Limits ที่ควรตั้งจริงใน Production

| Profile แนะนำ | แนวทางการตั้งค่า |
|---|---|
| `default` | ค่ามาตรฐานสำหรับ engineer ทั่วไป |
| `readonly` | `readonly = 1`, จำกัด `max_execution_time` เพื่อกัน ad-hoc query หลุด |
| `etl` | `max_memory_usage` สูงขึ้น, เปิด `async_insert` ตามความเหมาะสม |
| `dashboard` | `max_threads` ต่ำ (กันแย่ง CPU), `max_execution_time` สั้น (เช่น 10–30 วินาที), `max_result_rows` |

**Memory & Concurrency Limits ที่ต้องรู้:**
- `max_memory_usage` (ต่อ 1 query), `max_memory_usage_for_user` (รวมทุก query ของ user นั้น), `max_server_memory_usage` (ทั้ง server)
- **`max_server_memory_usage_to_ram_ratio = 0.9`** — สำคัญมากบน **Docker / Kubernetes** เพราะ ClickHouse อ่าน cgroup memory limit แล้วกัน RAM ไว้ 10% เพื่อลดโอกาสโดน Linux OOM Killer สั่ง kill container
- `max_threads` (อย่าตั้งสูงกว่าจำนวน CPU core มิฉะนั้นจะเสียเวลา context switch), `max_execution_time`, `max_concurrent_queries`

---

## 3. ClickHouse 26.8 Docker Gotcha และ Production TLS Ports (09:58–10:02)

### 3.1 Gotcha ที่พบบ่อยบน ClickHouse 26.8 Docker Image

**ข้อความบนสไลด์:**
> **ระวังบน ClickHouse `26.8` Docker!**  
> 1. หาก **ไม่ระบุ `CLICKHOUSE_USER`** ใน Docker environment → entrypoint จะสร้าง `users.d/default-user.xml` ที่จำกัด user `default` ให้เชื่อมต่อได้เฉพาะ **`127.0.0.1` / `::1`** เท่านั้น!  
>    - ผลกระทบ: คลัสเตอร์พังตอนทำ `Distributed` query หรือ `ON CLUSTER` เพราะโหนด `ch-s1-r1` ต่อข้ามไป `ch-s2-r1` ไม่ได้  
> 2. ใน `compose/cluster-2x2.xml` ต้องตั้ง **`<secret>`** ใต้ `<remote_servers><cluster_2x2>` เพื่อทำ inter-node authentication ระหว่างโหนดในคลัสเตอร์ให้ปลอดภัยและสม่ำเสมอ

```yaml
# compose/cluster-2x2.yml (ตัวอย่างส่วน environment ของทุกโหนด)
environment:
  CLICKHOUSE_USER: default
  CLICKHOUSE_DEFAULT_ACCESS_MANAGEMENT: 1
  SHARD: "01"
  REPLICA: "r1"
```

```xml
<!-- compose/config/cluster-2x2.xml -->
<remote_servers>
  <cluster_2x2>
    <secret>cluster_2x2_secret</secret>
    ...
  </cluster_2x2>
</remote_servers>
```

**บทพูดผู้สอน:**
> "จุดนี้ช่วยประหยัดเวลา debug ได้เป็นชั่วโมงเลยครับ ใน Docker image รุ่นใหม่รวมถึง `26.8` ถ้าเราไม่ใส่ `CLICKHOUSE_USER: default` ตัว container จะล็อก user `default` ไว้แค่ localhost ทำให้เวลาทำ single-node เหมือนจะไม่มีปัญหา แต่พอทำคลัสเตอร์ปุ๊บ โหนดหนึ่งจะต่ออีกโหนดไม่ได้ทันที และใน `cluster-2x2.xml` เราใส่ `<secret>cluster_2x2_secret</secret>` ไว้ด้วย เพื่อให้โหนดในคลัสเตอร์ยืนยันตัวตนกันเองเวลาส่ง distributed query ครับ"

### 3.2 ตารางพอร์ต Production (Plaintext vs TLS)

| บริการ / เส้นทาง | Plaintext (Lab / Dev) | **TLS (Production)** | หมายเหตุ |
|---|---|---|---|
| HTTP Interface (REST / Play UI) | `8123` | **`8443`** | HTTPS สำหรับแอป, BI tool, curl |
| Native TCP Client (`clickhouse-client`) | `9000` | **`9440`** | ใช้สำหรับ client และ Distributed inter-shard query |
| Inter-server Replication (ดึง Data Parts) | `9009` | **`9010`** | Replica ดึง parts ข้ามเครื่อง (ห้าม firewall บล็อก!) |
| ClickHouse Keeper Client | `9181` | **`9281`** | ClickHouse Server เชื่อมต่อหา Keeper |
| ClickHouse Keeper Raft Inter-node | `9234` | **`9444`** | Keeper คุยกันเองเพื่อทำ Raft consensus |
| Prometheus Metrics | `9363` | — | **ปิดไว้โดย default** ใน `config.xml` ต้องเปิด `<prometheus>` เอง |

---

## 4. Misconceptions และ Checkpoint (10:02–10:05)

### ความเข้าใจผิดที่พบบ่อย (Misconceptions)
- **เข้าใจผิด:** *"แก้ไฟล์ใน `config.d/` หรือ `users.d/` ต้อง restart server เสมอ"*  
  **ความจริง:** ค่าส่วนใหญ่ (เช่น profiles, users, remote_servers) โหลดใหม่ได้ทันทีโดยไม่ตัด connection ด้วย `SYSTEM RELOAD CONFIG` (ยกเว้นบางค่าอย่าง listen port หรือ storage disk path ที่ต้อง restart)
- **เข้าใจผิด:** *"ตั้ง `SETTINGS` ท้าย query เป็นแค่คำแนะนำ Server อาจไม่ทำตาม"*  
  **ความจริง:** มีผลจริงและ **ชนะทุกชั้น** (เว้นแต่ profile ฝั่ง server ใส่ constraint `<readonly>1</readonly>` หรือ `<min>`/`<max>` ล็อกไว้ไม่ให้ user เปลี่ยนค่า)
- **เข้าใจผิด:** *"Memory limit ตั้งได้แค่ระดับทั้ง Server"*  
  **ความจริง:** ตั้งแยกได้ทั้ง per-query (`max_memory_usage`), per-user (`max_memory_usage_for_user`) และ per-server (`max_server_memory_usage` / `max_server_memory_usage_to_ram_ratio`)

### Checkpoint · ท้ายบท (3 สถานการณ์)
ให้ผู้เรียนตอบว่าแต่ละกรณีควรตั้ง setting ที่ระดับไหน (**Server / Profile-User / Query**):
1. **สถานการณ์ 1:** ต้องการให้ BI Dashboard ทุกคนรัน query ได้ไม่เกิน 15 วินาที และห้ามแก้ข้อมูล  
   *เฉลย:* **Profile / User** (`readonly = 1`, `max_execution_time = 15`)
2. **สถานการณ์ 2:** Engineer ต้องการรัน query วิเคราะห์เฉพาะกิจ 1 ครั้งโดยบังคับ `max_threads = 1` เพื่อวัดผล benchmark  
   *เฉลย:* **Query** (`SETTINGS max_threads = 1`) หรือ **Session** (`SET max_threads = 1`)
3. **สถานการณ์ 3:** ต้องการเพิ่มโหนดใน `<remote_servers>` และกัน RAM ของ container ไว้ 90% ไม่ให้โดน OOM Killer  
   *เฉลย:* **Server** (`config.d/*.xml` และ `max_server_memory_usage_to_ram_ratio = 0.9`)

**คำถามส่งต่อ M11 (Lab 4 · หลังพักเบรก 10:05–10:20):**  
> *"พักเบรก 15 นาทีครับ กลับมา 10:20 เราจะเปิดคลัสเตอร์ 2×2 + Keeper 3 โหนดด้วย `make up-cluster` แล้วลงมือทำ Lab 4 ทั้ง `ON CLUSTER`, ทดสอบ Setting 3 ระดับ และจำลองโหนดล่มจริงกันครับ!"*

---

## รวมลิงก์อ้างอิง (ClickHouse Official Documentation)
- [Configuration Files (`config.xml`, `config.d/`)](https://clickhouse.com/docs/operations/configuration-files)
- [Settings Profiles & Precedence](https://clickhouse.com/docs/operations/settings/settings-profiles)
- [SQL-Driven Access Control (RBAC)](https://clickhouse.com/docs/operations/access-rights)
- [Network Ports & TLS Reference](https://clickhouse.com/docs/guides/sre/network-ports)
- [System Table: `system.settings`](https://clickhouse.com/docs/reference/system-tables/settings)
- [ClickHouse Server Docker Image](https://hub.docker.com/r/clickhouse/clickhouse-server)

ถัดไป: [M11 · Deploying a ClickHouse Cluster (Lab 4)](M11-deploy-cluster.md)
