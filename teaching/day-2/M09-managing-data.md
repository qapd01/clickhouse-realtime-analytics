# M09 · Managing Data — Partition Lifecycle, TTL, Tiered Storage และ Native Backup

**Day 2 · 11:15–11:45 · 30 นาที (บรรยาย + Demo · Lab 7 เป็น Homework)**  
**สภาพแวดล้อม Lab:** ClickHouse `26.8` (LTS) บน Docker Compose (`make up-1`)  
เอกสารชุดนี้จัดทำสำหรับผู้สอน (ใช้เป็นบทพูด สไลด์ และคู่มือคุมคลาส) และผู้เรียน (ใช้อ่านทบทวนและทำ Lab 7 เป็นการบ้านพร้อมลิงก์อ้างอิงทางการ)

---

## เป้าหมายการเรียนรู้ (Learning Objectives)

เมื่อจบ M09 ผู้เรียนจะสามารถ:
1. จัดการวงจรชีวิตของข้อมูลระดับ Partition (`DROP`, `DETACH`, `ATTACH`, `FREEZE`) และเลือกความละเอียดของ `PARTITION BY` (รายวัน/รายเดือน) ให้สอดคล้องกับนโยบาย Retention ได้
2. ตั้งค่า **TTL** พร้อมเปิด `ttl_only_drop_parts = 1` เพื่อลบทั้ง Part แทนการ rewrite รายแถว และอธิบายความเชื่อมโยงระหว่าง TTL กับ Background Merge ได้
3. อธิบายแนวคิด **Tiered Storage** (Hot/Cold volumes) รวมถึงข้อควรระวังระดับ Production (ห้ามตั้ง S3 Object Lifecycle บน Data Bucket ของ ClickHouse)
4. ใช้คำสั่ง Native **`BACKUP` / `RESTORE`** (`File`, `Disk`, `S3`) ใน ClickHouse `26.8` ได้อย่างปลอดภัย (ไม่ใช้ `.zip` บน S3 และเก็บ credentials ใน Named Collection)

---

## ตารางคุมเวลา (Run-of-Show · 30 นาที)

| เวลา | หัวข้อ / บนจอ | กิจกรรมและบทบาทผู้สอน |
|---|---|---|
| 11:15–11:22 | **1. Partition Lifecycle** | อธิบาย `DROP` / `DETACH` / `ATTACH` / `FREEZE` + เหตุผลที่ต้องเลือก `toYYYYMM` vs `toYYYYMMDD` ให้พอดี |
| 11:22–11:32 | **2. TTL & `ttl_only_drop_parts = 1`** | เทียบ TTL 3 แบบ (`DELETE`, `TO VOLUME`, `GROUP BY`) + วาดวงจร Merge vs Drop Part |
| 11:32–11:37 | **3. Tiered Storage (Concept/Demo)** | อธิบาย Hot Local Disk → Cold S3/MinIO, `move_factor` และคำเตือนห้ามเปิด S3 Lifecycle |
| 11:37–11:42 | **4. Native Backup/Restore & Schema Evolution** | เดโม/โชว์ syntax `BACKUP`/`RESTORE` ใน `26.8`, ข้อควรระวัง `.zip` บน S3, `ADD COLUMN` vs `MODIFY COLUMN` |
| 11:42–11:45 | **5. แนะนำ Lab 7 (Homework) + Checkpoint** | แนะนำโจทย์ `shopflow.events_ttl` → `shopflow.events_restored` + ตรวจ Checkpoint 2 ข้อ แล้วส่งต่อ Lab 5 |

> **แผนสำรองหากเวลาขาด (เหลือ < 20 นาที):** สอนเฉพาะ `DROP PARTITION` + `TTL DELETE` กับ `ttl_only_drop_parts = 1` และสรุป Native `BACKUP`/`RESTORE` สั้น ๆ 3 นาที ส่วน Tiered Storage และ Schema Evolution ยกไปเป็นเอกสารอ่านเสริมคู่กับ Lab 7 (Homework)

---

## 1. Partition Lifecycle · ลบและย้ายข้อมูลแบบระดับไฟล์ (11:15–11:22)

**ข้อความบนสไลด์:**
> **Partition คือหน่วยของการจัดการ Data Lifecycle — ไม่ใช่เครื่องมือเร่ง Query หลัก**
> - `ALTER TABLE t DROP PARTITION '202601'` → ลบข้อมูลเก่าเร็วที่สุด (ลบ directory ของ part ทิ้ง ไม่ต้อง rewrite)
> - `DETACH PARTITION` / `ATTACH PARTITION` → ถอดออกชั่วคราว (ย้ายไป `detached/`) หรือนำกลับเข้ามาโดยไม่กระทบ query อื่น
> - `FREEZE PARTITION` → สร้าง Hard-link Snapshot แบบ Zero-copy สำหรับ backup ภายนอก
> - **เลือก Granularity ให้เหมาะ:** รายเดือน (`toYYYYMM`) หรือ รายวัน (`toYYYYMMDD`) ต้องบาลานซ์ระหว่าง **รอบการลบ (Retention)** กับ **จำนวน Partition/Part**

**บทพูดผู้สอน:**
> "ใน M02 เราคุยกันไปแล้วว่า `ORDER BY` มีไว้เร่ง query ส่วน `PARTITION BY` มีไว้จัดการชีวิตของข้อมูลครับ เวลาข้อมูลโตไปเรื่อย ๆ จนดิสก์จะเต็ม วิธีลบข้อมูลที่ถูกและเร็วที่สุดใน ClickHouse ไม่ใช่ `DELETE WHERE event_time < ...` เพราะนั่นจะไปสร้าง mutation หรือ mask ทีละแถว แต่วิธีที่เร็วที่สุดคือ **`DROP PARTITION`** เพราะมันแค่ลบโฟลเดอร์ของ Part ใน Partition นั้นทิ้งไปเลย  
> คำถามสำคัญคือจะแบ่ง Partition รายเดือน (`toYYYYMM`) หรือรายวัน (`toYYYYMMDD`) ดี? ถ้า Policy ของบริษัทคือเก็บข้อมูล 15 วันแล้วลบ หากเราแบ่งรายเดือน เราจะลบไม่ได้จนกว่าจะครบทั้งเดือน แต่ถ้าแบ่งรายวัน เราสามารถลบทีละวันได้สะอาดพอดี อย่างไรก็ตาม **อย่าแบ่งละเอียดเกินไป** เช่น แบ่งรายชั่วโมงหรือตาม `user_id` เพราะ 1 Partition แยกการ merge ออกจากกัน จะทำให้จำนวน Active Parts พุ่งจนชน `parts_to_throw_insert` ได้ง่าย ๆ ครับ"

### คำสั่งจัดการ Partition ที่ใช้บ่อยใน Production

```sql
-- 1) ถอด Partition ออกชั่วคราว (ย้ายไฟล์ไปเก็บในโฟลเดอร์ detached/ ยังไม่ลบจริง)
ALTER TABLE shopflow.events_ttl DETACH PARTITION '20261115';

-- 2) นำ Partition กลับเข้ามาใช้งาน
ALTER TABLE shopflow.events_ttl ATTACH PARTITION '20261115';

-- 3) ลบ Partition ถาวร (เร็วมาก, ไม่มี mutation rewrite)
ALTER TABLE shopflow.events_ttl DROP PARTITION '20261115';

-- 4) สร้าง Hard-link Snapshot แบบ Zero-copy (ใช้พื้นที่เพิ่มแทบเป็น 0)
ALTER TABLE shopflow.events_ttl FREEZE PARTITION '20261115' WITH NAME 'snap_20261115';
```

---

## 2. TTL (Time-To-Live) และ `ttl_only_drop_parts = 1` (11:22–11:32)

**ข้อความบนสไลด์:**
> **TTL 3 รูปแบบใน ClickHouse:**
> 1. **ลบข้อมูลเก่า:** `TTL event_time + INTERVAL 15 DAY DELETE`
> 2. **ย้าย Storage Tier:** `TTL event_time + INTERVAL 7 DAY TO VOLUME 'cold'` (หรือ `TO DISK 's3_disk'`)
> 3. **ยุบความละเอียด (Rollup):** `TTL event_time + INTERVAL 1 DAY GROUP BY ... SET ...`
>
> **Production Essential:** ตั้ง `SETTINGS ttl_only_drop_parts = 1` เสมอเมื่อใช้ `TTL ... DELETE` คู่กับ `PARTITION BY` ที่สอดคล้องกัน!

```mermaid
flowchart LR
    A["Part ครบกำหนด TTL"] --> B{"ttl_only_drop_parts = 1 ?"}
    B -- "0 (Default: Row-level)" --> C["Rewrite ทั้ง Part<br/>คัดเฉพาะแถวที่ยังไม่หมดอายุ"]
    C --> D["กิน CPU + Disk I/O สูง<br/>(คล้าย Heavy Mutation)"]
    B -- "1 (Recommended)" --> E{"ทุกแถวใน Part<br/>หมดอายุแล้วหรือยัง?"}
    E -- "ยัง (มีแถวใหม่ปนอยู่)" --> F["รอจนกว่าทุกแถวใน Part<br/>จะหมดอายุพร้อมกัน"]
    E -- "หมดอายุทั้ง Part แล้ว" --> G["Drop ทั้ง Part ทิ้งทันที<br/>O(1) Metadata / ลบไฟล์ · I/O ต่ำมาก"]
```

**บทพูดผู้สอน:**
> "หลายคนเข้าใจผิดว่าพอตั้ง `TTL event_time + INTERVAL 15 DAY DELETE` แล้ว พอถึงวินาทีที่ครบ 15 วัน ข้อมูลจะหายวับทันที — ความจริงคือ **TTL ผูกกับรอบ Background Merge** ครับ (ควบคุมความถี่ด้วย `merge_with_ttl_timeout`)  
> และกับดัก Production ที่คนโดนบ่อยมากคือค่า Default ของ **`ttl_only_drop_parts` เป็น `0`** แปลว่าถ้าใน Part หนึ่งมี 10 ล้านแถว แล้วมีแค่ 1 แถวหมดอายุ ClickHouse จะต้องอ่าน Part นั้นขึ้นมา **rewrite ใหม่ทั้งก้อน** เพื่อตัดแถวที่หมดอายุออก กินทั้ง CPU และ Disk I/O มหาศาล  
> วิธีแก้ที่ต้องจำขึ้นใจคือ **ออกแบบ `PARTITION BY` ให้ตรงกับรอบ TTL** (เช่น TTL 15 วัน → แบ่ง `PARTITION BY toYYYYMMDD(event_time)`) แล้วเปิด **`SETTINGS ttl_only_drop_parts = 1`** เพื่อบังคับให้ ClickHouse รอจนทุกแถวใน Part หมดอายุครบแล้วค่อย **Drop ทิ้งทั้ง Part** แทนการ rewrite ครับ"

---

## 3. Tiered Storage — Hot Local Disk → Cold S3/MinIO (11:32–11:37)

**ข้อความบนสไลด์:**
> **Tiered Storage (Hot / Cold Volumes):**
> - กำหนด `<storage_configuration>` ใน `config.xml`: แยก `hot` volume (NVMe/SSD) กับ `cold` volume (S3 / MinIO)
> - ย้ายข้อมูลอัตโนมัติได้ 2 ทาง:
>   1. ตามพื้นที่ดิสก์: **`move_factor`** (เช่น `0.1` → เหลือพื้นที่ว่าง < 10% ให้เริ่มย้าย part เก่าลง cold)
>   2. ตามเวลา: **`TTL event_time + INTERVAL 7 DAY TO VOLUME 'cold'`**
> - **Production Warning:** **ห้ามตั้ง S3 Object Lifecycle / Expiration Rule** บน Data Bucket ของ ClickHouse เด็ดขาด!

```xml
<!-- ตัวอย่างโครงสร้าง <storage_configuration> ใน config.xml -->
<clickhouse>
  <storage_configuration>
    <disks>
      <s3_cold>
        <type>s3</type>
        <endpoint>http://minio:9000/clickhouse-cold/</endpoint>
        <access_key_id>...</access_key_id>
        <secret_access_key>...</secret_access_key>
      </s3_cold>
    </disks>
    <policies>
      <hot_cold>
        <volumes>
          <hot>
            <disk>default</disk>
          </hot>
          <cold>
            <disk>s3_cold</disk>
          </cold>
        </volumes>
        <move_factor>0.1</move_factor>
      </hot_cold>
    </policies>
  </storage_configuration>
</clickhouse>
```

**บทพูดผู้สอน:**
> "Tiered Storage ช่วยลดค่าพื้นที่ดิสก์ได้เยอะมากครับ ข้อมูล 7 วันล่าสุดที่ Dashboard ยิงถามบ่อย ๆ อยู่บน NVMe (`hot`) ส่วนข้อมูลย้อนหลัง 1 ปีที่นาน ๆ ทีจะมีคนเปิดดู ให้ย้ายไปเก็บใน S3 (`cold`)  
> แต่มี 2 เรื่องที่ต้องเตือนดัง ๆ ก่อนเอาไปใช้จริง:  
> 1. **Tiered Storage ไม่ได้ทำให้ Query เร็วขึ้น** — Query ที่วิ่งไปอ่าน Cold Tier บน S3 จะช้ากว่า Local SSD อย่างเห็นได้ชัด (แลก Latency เพื่อลด Cost)  
> 2. **ห้ามไปตั้ง S3 Bucket Lifecycle Expiration ให้ลบไฟล์อัตโนมัติบน Data Bucket ของ ClickHouse เด็ดขาด** เพราะ ClickHouse เก็บ Metadata ของ Part ไว้ในตัวมันเอง ถ้า S3 แอบลบไฟล์ข้างหลัง ClickHouse จะพังและเปิดตารางไม่ได้ การลบข้อมูลต้องสั่งผ่าน ClickHouse TTL หรือ `DROP PARTITION` เท่านั้นครับ"

---

## 4. Native `BACKUP` / `RESTORE` และ Schema Evolution (11:37–11:42)

**ข้อความบนสไลด์:**
> **Native `BACKUP` / `RESTORE` (รองรับตั้งแต่ v22.8, ปรับปรุงต่อเนื่องถึง v26.8):**
> - Destination: `File(...)`, `Disk('backups', ...)`, `S3(...)`
> - **ClickHouse `26.8` Gotcha:** บน Local Disk ใช้ `.tar.gz` หรือ `.zip` ได้ แต่ **บน S3 ปฏิเสธ `.zip`/`.zipx`** → ให้ใช้ directory prefix หรือ `.tar.gz` แทน
> - **Security:** เก็บ S3 credentials ใน **Named Collection** เพื่อไม่ให้ Access Key/Secret รั่วลง `system.query_log`
> - **Incremental Backup:** ใช้ `SETTINGS base_backup = ...` (**ห้ามลบ Full Base Backup** ก่อนที่ Incremental Chain ทั้งชุดจะหมดอายุ)

### ตัวอย่าง Syntax Native Backup / Restore

```sql
-- 1) Backup ลง Local File (ใช้ใน Lab 7)
BACKUP TABLE shopflow.events_ttl TO File('shopflow_events_backup.tar.gz');

-- 2) Backup ลง Disk ที่ตั้งชื่อไว้ใน config.xml
BACKUP TABLE shopflow.events_ttl TO Disk('backups', 'events_20261129.tar.gz');

-- 3) Backup ลง S3 ด้วย Named Collection (แนะนำสำหรับ Production)
BACKUP TABLE shopflow.events_ttl
TO S3(s3_backup_conn, 'backups/events/20261129/');

-- 4) Incremental Backup (อ้างอิง base_backup)
BACKUP TABLE shopflow.events_ttl
TO S3(s3_backup_conn, 'backups/events/20261130_inc/')
SETTINGS base_backup = S3(s3_backup_conn, 'backups/events/20261129/');

-- 5) Restore ลงตารางใหม่เพื่อทดสอบ (Backup ที่ไม่เคย Restore = ไม่มี Backup!)
RESTORE TABLE shopflow.events_ttl AS shopflow.events_restored
FROM File('shopflow_events_backup.tar.gz');
```

### Schema Evolution (สรุป 1 นาที)
- **`ALTER TABLE ... ADD COLUMN`:** เร็วมาก เป็น **Metadata-only** (ไม่เขียนทับไฟล์เก่า ค่า Default จะถูกคำนวณตอน `SELECT` และเขียนลงไฟล์จริงตอน merge รอบถัดไป)
- **`ALTER TABLE ... MODIFY COLUMN` (เปลี่ยน Type):** แพง ต้องแปลงข้อมูลจริงในทุก Part (เป็น Mutation)
- **`RENAME` / `DROP COLUMN`:** ระวัง Dependency กับ Materialized View ที่อ้างอิงคอลัมน์นั้นอยู่
- **Best Practice:** ใช้ Migration Tool (`golang-migrate`, `dbt`, `Liquibase`) คุม Schema ผ่าน Git แทนการรัน manual

---

## 5. Lab 7 (Homework) Walkthrough · Partition, TTL & Native Backup (11:42–11:45)

> **ไฟล์ที่เกี่ยวข้อง:** [`labs/07-ttl-backup/starter.sql`](file:///home/i3oss/Projects/self_study/clickhouse-realtime-analytics/labs/07-ttl-backup/starter.sql), [`labs/07-ttl-backup/solution.sql`](file:///home/i3oss/Projects/self_study/clickhouse-realtime-analytics/labs/07-ttl-backup/solution.sql), [`labs/07-ttl-backup/checkpoint.sql`](file:///home/i3oss/Projects/self_study/clickhouse-realtime-analytics/labs/07-ttl-backup/checkpoint.sql)

ผู้เรียนกลับไปทดลองทำเป็นการบ้านบน single-node (`make up-1`) โดยใช้ข้อมูล `shopflow.gen_events` ที่สร้างไว้ตั้งแต่ Day 1:

### ขั้นที่ 1: สร้าง `shopflow.events_ttl` (Daily Partition + TTL 15 วัน + `ttl_only_drop_parts = 1`)
```sql
DROP TABLE IF EXISTS shopflow.events_ttl;
DROP TABLE IF EXISTS shopflow.events_restored;

CREATE TABLE shopflow.events_ttl
(
    event_time DateTime,
    user_id    UInt32,
    product_id UInt32,
    event_type LowCardinality(String),
    device     LowCardinality(String),
    country    LowCardinality(String),
    amount     Decimal(10, 2)
)
ENGINE = MergeTree
PARTITION BY toYYYYMMDD(event_time)
ORDER BY (event_type, event_time)
TTL event_time + INTERVAL 15 DAY DELETE
SETTINGS ttl_only_drop_parts = 1;

-- โหลด 200,000 แถว (ครอบคลุม 30 วันย้อนหลัง -> ประมาณครึ่งหนึ่งจะเข้าเกณฑ์ TTL)
INSERT INTO shopflow.events_ttl
SELECT * FROM shopflow.gen_events LIMIT 200000;
```

### ขั้นที่ 2: ตรวจสอบ Partition ที่เหลือหลัง TTL ทำงาน (และลอง `DETACH` / `ATTACH`)
```sql
SELECT
    partition,
    count() AS parts,
    sum(rows) AS rows
FROM system.parts
WHERE database = 'shopflow' AND table = 'events_ttl' AND active
GROUP BY partition
ORDER BY partition;
```
*ผลที่คาด:* จากข้อมูล 30 วัน (`200,000` แถว) Partition ที่เก่าเกิน 15 วันจะถูก Drop ทิ้งทั้ง Part เหลือเฉพาะ 15 วันล่าสุดรวม **`99,698` แถว** (ลองทดลอง `DETACH PARTITION` แล้ว `ATTACH PARTITION` ของวันแรกที่เหลือเพื่อดูการเปลี่ยนแปลงใน `system.parts`)

### ขั้นที่ 3: Native `BACKUP` และ `RESTORE` ลงตารางใหม่
```sql
BACKUP TABLE shopflow.events_ttl TO File('shopflow_events_backup.tar.gz');

RESTORE TABLE shopflow.events_ttl AS shopflow.events_restored
FROM File('shopflow_events_backup.tar.gz');
```

### ขั้นที่ 4: Checkpoint ตรวจความถูกต้อง (`labs/07-ttl-backup/checkpoint.sql`)
```sql
SELECT 'events_ttl' AS table_name, count() AS rows FROM shopflow.events_ttl
UNION ALL
SELECT 'events_restored', count() FROM shopflow.events_restored;
```
**เกณฑ์ผ่าน (Verified Result):** ทั้ง `events_ttl` และ `events_restored` ต้องได้จำนวนแถวตรงกันเป๊ะที่ **`99,698` แถว**

---

## 6. Misconceptions และ Checkpoint

### ความเข้าใจผิดที่พบบ่อย (Misconceptions)
- **เข้าใจผิด:** *"ตั้ง TTL แล้วข้อมูลจะหายไปทันทีวินาทีที่ครบกำหนด"*  
  **ความจริง:** TTL ทำงานผูกกับ Background Merge ไม่ได้ลบแบบ real-time ณ วินาทีที่หมดอายุ หากต้องการไม่ให้ query เห็นข้อมูลเก่าเป๊ะ ๆ ต้องใส่เงื่อนไข `WHERE event_time >= now() - INTERVAL 15 DAY` ใน query ด้วย
- **เข้าใจผิด:** *"Backup ใน ClickHouse ทำได้แค่ระดับทั้ง Cluster"*  
  **ความจริง:** Native `BACKUP` สั่งทำราย `TABLE`, ราย `PARTITION`, หรือราย `DATABASE` ได้ และ `RESTORE` กลับลงตารางชื่อใหม่เพื่อทดสอบได้ทันที
- **เข้าใจผิด:** *"`ADD COLUMN` บนตารางพันล้านแถวจะล็อกตารางและใช้เวลานานเหมือน RDBMS"*  
  **ความจริง:** `ADD COLUMN` เป็น Metadata-only operation เสร็จในเสี้ยววินาที
- **เข้าใจผิด:** *"ย้ายข้อมูลไป Tiered Storage (S3) ช่วยให้ Query เร็วขึ้น"*  
  **ความจริง:** ช้าลงกว่า Local SSD แต่ประหยัดต้นทุน Storage สำหรับข้อมูลเก่าที่ไม่ค่อยถูกเปิดดู

### Checkpoint · ท้ายบท (3 นาที)
1. **คำถาม:** ถ้าตารางมีข้อมูลย้อนหลัง 90 วัน ตั้ง `PARTITION BY toYYYYMM(event_time)` แต่ตั้ง `TTL event_time + INTERVAL 7 DAY DELETE` พร้อม `ttl_only_drop_parts = 1` จะเกิดอะไรขึ้น?  
   *เกณฑ์ผ่าน:* ตอบได้ว่า Partition รายเดือนจะมีทั้งแถวที่หมดอายุและยังไม่หมดอายุปนกัน ทำให้ `ttl_only_drop_parts = 1` **ไม่สามารถ Drop Part ได้จนกว่าจะครบทั้งเดือน** ควรเปลี่ยนเป็น `PARTITION BY toYYYYMMDD(event_time)` เพื่อให้สอดคล้องกับ TTL 7 วัน
2. **คำถาม:** ทำไมเวลาใช้ `BACKUP ... TO S3(...)` ใน Production จึงไม่ควรใส่ `access_key` / `secret_key` ตรง ๆ ใน SQL?  
   *เกณฑ์ผ่าน:* ตอบได้ว่าคำสั่ง SQL จะถูกบันทึกลง `system.query_log` ทำให้ Secret รั่วไหล ควรใช้ **Named Collection** แทน (และบน `26.8` ไม่ใช้ `.zip` บน S3)

**คำถามส่งต่อ Lab 5 (11:45–12:45):**  
> *"ตอนนี้เรารู้วิธีจัดการชีวิตของข้อมูลดิบแล้ว ต่อไปเรามาลองสร้าง Real-time Pipeline จริงด้วย Materialized View + `AggregatingMergeTree` ใน Lab 5 กันครับ!"*

---

## รวมลิงก์อ้างอิง (ClickHouse Official Documentation)
- [TTL for Columns and Tables](https://clickhouse.com/docs/engines/table-engines/mergetree-family/mergetree#table_engine-mergetree-ttl)
- [Manipulations with Partitions and Parts (`DROP`/`DETACH`/`ATTACH`/`FREEZE`)](https://clickhouse.com/docs/sql-reference/statements/alter/partition)
- [Backup and Restore Overview](https://clickhouse.com/docs/operations/backup)
- [Named Collections](https://clickhouse.com/docs/operations/named-collections)
- [Using Multiple Block Devices / Tiered Storage](https://clickhouse.com/docs/engines/table-engines/mergetree-family/mergetree#table_engine-mergetree-multiple-volumes)
- [ALTER TABLE Column Manipulations](https://clickhouse.com/docs/sql-reference/statements/alter/column)

ถัดไป: [M12 · Operating, Incident Drill, Production Readiness & Capstone](M12-operating.md)
