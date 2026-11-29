# M6 · Mutations: Update & Delete อย่างปลอดภัย

**Day 1 · 15:20–15:35 · 15 นาที (Live Demo + เปรียบเทียบทางเลือก)**  
**สภาพแวดล้อม Lab:** ClickHouse `26.8` (LTS) บน Docker Compose (`make up-1`) · ใช้ชุดข้อมูล `ShopFlow` (`shopflow.orders`)  
เอกสารชุดนี้จัดทำสำหรับผู้สอน (ใช้เป็นบทพูด สไลด์ และคู่มือคุมคลาส) และผู้เรียน (ใช้อ่านทบทวนพร้อมลิงก์อ้างอิงทางการ)

---

## เป้าหมายการเรียนรู้ (Learning Objectives)

เมื่อจบ M06 ผู้เรียนจะสามารถ:
1. อธิบายได้ชัดเจนว่าทำไม Heavy Mutation (`ALTER TABLE ... UPDATE/DELETE`) จึงแพงและทำงานแบบ asynchronous บนโครงสร้าง immutable parts
2. แยกความต่างและข้อจำกัดใน production ของ **Lightweight `DELETE`** (`_row_exists`) และ **Lightweight `UPDATE`** (Patch Parts บน ClickHouse `26.8`) ได้ถูกต้อง
3. เลือกใช้กลไกแบบ Append-only (`ReplacingMergeTree`, `CoalescingMergeTree`, `DROP PARTITION`) แทนการยิง mutation ถี่ ๆ ได้เหมาะสมกับอัตราการอัปเดตจริง

---

## ตารางคุมเวลา (Run-of-Show · 15 นาที)

| เวลา | หัวข้อ / บนจอ | กิจกรรมและบทบาทผู้สอน |
|---|---|---|
| 15:20–15:23 | **กลไกที่ 1: Heavy Mutation (`ALTER UPDATE/DELETE`)** | ย้ำ immutable parts → rewrite ทั้ง part + `mutations_sync` |
| 15:23–15:27 | **Live Demo #5: Async Mutation & `system.mutations`** | รัน `ALTER TABLE shopflow.orders UPDATE ...` → `SELECT` ทันที → เช็ก `system.mutations.is_done` |
| 15:27–15:31 | **กลไกที่ 2 & 3: Lightweight `DELETE` & Lightweight `UPDATE` (Patch Parts)** | อธิบาย `_row_exists`, `lightweight_deletes_sync` และ 3 Production Gotchas ของ Patch Parts |
| 15:31–15:33 | **กลไกที่ 4: Append-only Alternatives** | เทียบ `ReplacingMergeTree(version)`, `CoalescingMergeTree` (`25.6+`), `DROP PARTITION` + ตารางสรุป 4 กลไก |
| 15:33–15:35 | **Misconceptions + Checkpoint** | โจทย์อัปเดตสถานะ order 10 ล้านแถว/วัน + ส่งต่อ M07 |

> **แผนสำรองหากเวลาขาด (เหลือ 10 นาที):** ย่อเป็น Live Demo #5 + ตารางเปรียบเทียบ 4 กลไก ตัดรายละเอียด `CollapsingMergeTree` ออก แต่ **ต้องเก็บ** 3 Gotchas ของ Patch Parts และ Checkpoint ไว้ครบ

---

## 1. ภาพรวม 4 กลไกการแก้ไข/ลบข้อมูลใน ClickHouse `26.8` (15:20–15:23)

**ข้อความบนสไลด์:**
> **Part บน MergeTree เป็น Immutable — ไม่มี In-place Update แบบ OLTP**
> 1. **Heavy Mutation (`ALTER TABLE ... UPDATE / DELETE`):** Rewrite Part ทั้งก้อน (Async)
> 2. **Lightweight `DELETE`:** เขียน mask `_row_exists` (แถวจริงหายตอน Merge)
> 3. **Lightweight `UPDATE` (Patch Parts):** เขียน delta เฉพาะแถว/คอลัมน์ที่แก้ เห็นผลทันทีใน `SELECT` (มีเงื่อนไขและข้อจำกัด!)
> 4. **Append-only Alternatives:** `ReplacingMergeTree`, `CoalescingMergeTree` (`25.6+`), `DROP PARTITION`

```mermaid
flowchart TD
    Q["ต้องการแก้หรือลบข้อมูลใน ClickHouse"] --> A{"ความถี่และปริมาณการแก้?"}
    A -- "ลบทิ้งทั้งเดือน / หมดอายุ" --> P["DROP PARTITION / TTL\n(ลบ metadata & ไฟล์ทั้งก้อน เร็วที่สุด)"]
    A -- "อัปเดตถี่ / สตรีมสถานะต่อเนื่อง" --> R["Append-only Engine\nReplacingMergeTree(version)\nCoalescingMergeTree (25.6+)"]
    A -- "แก้/ลบนาน ๆ ครั้ง (<= ~10% แถว)" --> LW["Lightweight DELETE (_row_exists)\nLightweight UPDATE (Patch Parts)"]
    A -- "แก้ข้อมูลก้อนใหญ่ครั้งคราว (Backfill/GDPR)" --> HM["Heavy Mutation\nALTER TABLE ... UPDATE / DELETE"]
```

**บทพูดผู้สอน:**
> "จาก M01 เราจำได้ว่าทุก Data Part ใน MergeTree เป็น **Immutable** เขียนลงดิสก์แล้วไม่แก้ทับในไฟล์เดิม ดังนั้นเวลาเรามีโจทย์ต้องแก้สถานะ order หรือลบข้อมูลลูกค้าตาม PDPA/GDPR ClickHouse `26.8` มีทางเลือกอยู่ 4 แบบ ซึ่งราคาและข้อควรระวังต่างกันคนละเรื่องเลยครับ"

---

## 2. กลไกที่ 1: Heavy Mutation (`ALTER TABLE ... UPDATE / DELETE`) + Live Demo #5 (15:23–15:27)

**ข้อความบนสไลด์:**
> **Heavy Mutation = Asynchronous & Rewrite Part ทั้งก้อน**
> - คำสั่ง `ALTER TABLE ... UPDATE/DELETE` ตอบกลับ `OK` ทันที แต่งานจริงเพิ่งเข้าคิวเบื้องหลัง!
> - ถ้ามี 1 Part ที่มี 10 ล้านแถว แต่คุณแก้แค่ **1 แถว** → ClickHouse ต้องอ่านและเขียนใหม่ทั้ง Part!
> - คุมการรอด้วย `mutations_sync`: `0` = async (default), `1` = รอ current replica, `2` = รอทุก replica
> - ตรวจสถานะงานที่ค้างใน **`system.mutations`** (`is_done`, `parts_to_do`, `latest_fail_reason`)

### Live Demo #5 บน `shopflow.orders`

```sql
-- 1) เช็กสถานะก่อนแก้บน shopflow.orders
SELECT status, count() AS cnt
FROM shopflow.orders FINAL
GROUP BY status;

-- 2) สั่ง Heavy Mutation แบบ default (mutations_sync = 0 -> async ตอบกลับทันที)
ALTER TABLE shopflow.orders
UPDATE status = 'cancelled'
WHERE user_id % 50 = 0;

-- 3) รีบ SELECT ทันที -> บนตารางใหญ่จะยังเห็นค่าเดิมอยู่จนกว่า mutation จะทำเสร็จ!
SELECT status, count() AS cnt
FROM shopflow.orders FINAL
GROUP BY status;

-- 4) เปิด system.mutations ดูคิวงานและสถานะ is_done / parts_to_do
SELECT
    mutation_id,
    command,
    is_done,
    parts_to_do,
    create_time,
    latest_fail_reason
FROM system.mutations
WHERE database = 'shopflow' AND table = 'orders'
ORDER BY create_time DESC
LIMIT 5;

-- 5) หากเป็นงาน script/test ที่ต้องรอให้เสร็จก่อนไปขั้นถัดไป ใช้ mutations_sync = 1
-- ALTER TABLE shopflow.orders UPDATE status = 'cancelled' WHERE order_id = 9990001 SETTINGS mutations_sync = 1;
```

**บทพูดประกอบเดโม:**
> "สังเกตนะครับว่าคำสั่ง `ALTER TABLE ... UPDATE` ตอบกลับแทบจะทันที ไม่ใช่เพราะมันแก้เสร็จแล้ว แต่เพราะมันแค่ *จดงานลงคิว* ไว้ใน `system.mutations` ถ้ายิง mutation ซ้อนกันหลาย ๆ อัน มันจะต่อคิวกัน rewrite part ซ้ำไปซ้ำมาจน I/O พีคและดึง merge backlog ทั้งระบบครับ"

แหล่งอ้างอิง: [ClickHouse Docs · Mutations](https://clickhouse.com/docs/sql-reference/statements/alter#mutations), [system.mutations](https://clickhouse.com/docs/reference/system-tables/mutations)

---

## 3. กลไกที่ 2 & 3: Lightweight `DELETE` และ Lightweight `UPDATE` (Patch Parts) (15:27–15:31)

### 3.1 Lightweight `DELETE` (`_row_exists`)

**ข้อความบนสไลด์:**
> **`DELETE FROM shopflow.orders WHERE ...`**
> - แทนที่จะ rewrite ทุกคอลัมน์ → เขียนเพียงคอลัมน์ mask ซ่อนชื่อ **`_row_exists`** (`0` = ลบแล้ว, `1` = ยังอยู่)
> - เร็วกว่า `ALTER TABLE ... DELETE` มาก แต่ **ยังทำงานเป็น mutation** และ **แถวจริงยังไม่หายจากดิสก์** จนกว่า background merge จะเก็บกวาด
> - คุมการรอด้วย **`lightweight_deletes_sync`** (`0` = async, `1` = รอ local, `2` = รอทุก replica)

```sql
-- Lightweight DELETE บน shopflow.orders
DELETE FROM shopflow.orders
WHERE status = 'cancelled'
SETTINGS lightweight_deletes_sync = 1;
```

### 3.2 Lightweight `UPDATE` (Patch Parts บน ClickHouse `26.8`)

**ข้อความบนสไลด์:**
> **`UPDATE t SET col = ... WHERE ...` (Patch Parts · `enable_lightweight_update = 1` เป็น default ใน `26.8`)**
> - เขียน **Patch Parts** (ไฟล์ delta เล็ก ๆ เฉพาะแถวและคอลัมน์ที่แก้) โดยไม่ rewrite part เดิมทั้งก้อน
> - **เห็นผลทันทีใน `SELECT`** (ClickHouse นำ patch ไป apply ตอนอ่านให้) แล้วค่อยรวมจริงตอน background merge หรือบังคับรวมด้วย **`ALTER TABLE t APPLY PATCHES`**
> - **Prerequisite & 3 Production Gotchas ที่ห้ามลืม:**
>   1. **Prerequisite:** ตารางต้องเปิด `enable_block_number_column = 1` และ `enable_block_offset_column = 1` ไว้ล่วงหน้า
>   2. **ขนาดและ Part Limit:** คุ้มเฉพาะแก้ **≤ ~10% ของตาราง** และ **Patch Parts ถูกนับรวมใน part limit** (ยิง `UPDATE` ทีละแถวถี่ ๆ → ชน `Too many parts` ได้!)
>   3. **ผลต่อ Index/Projection:** **ขณะมี Patch Part ค้างอยู่ Skipping Index บนคอลัมน์นั้นและ Projections ทั้งหมดของตารางจะไม่ถูกใช้งาน** จนกว่าจะ merge หรือสั่ง `APPLY PATCHES`

```sql
-- ตัวอย่างตารางที่เปิด Prerequisite สำหรับ Lightweight UPDATE (Patch Parts)
CREATE TABLE IF NOT EXISTS shopflow.orders_patchable
(
    order_id   UInt64,
    user_id    UInt32,
    amount     Decimal(10, 2),
    status     LowCardinality(String)
)
ENGINE = MergeTree
ORDER BY order_id
SETTINGS
    enable_block_number_column = 1,
    enable_block_offset_column = 1;

-- สั่ง Lightweight UPDATE (เขียนเป็น Patch Part, เห็นผลใน SELECT ทันที)
-- UPDATE shopflow.orders_patchable SET status = 'shipped' WHERE order_id = 1001;

-- บังคับรวม Patch Parts เข้า Data Part หลัก (คืนการทำงานของ Skipping Index / Projections)
-- ALTER TABLE shopflow.orders_patchable APPLY PATCHES;
```

**บทพูดผู้สอน:**
> "หลายคนเห็น ClickHouse `26.8` มีคำสั่ง `UPDATE t SET ...` แล้วดีใจนึกว่าเอามาใช้แทน PostgreSQL ได้แล้ว — ระวัง 3 ข้อนี้ให้ดีครับ: หนึ่ง ตารางต้องเปิด block number/offset column ไว้ก่อน สอง ทุกครั้งที่ยิง `UPDATE` มันสร้าง Patch Part ใหม่ซึ่ง **นับรวมใน part limit** ถ้ายิงทีละแถววินาทีละร้อยครั้งจะชน `Too many parts` และสาม ระหว่างมี Patch Part ค้างอยู่ **Skipping Index และ Projections ทั้งหมดของตารางจะถูกปิดชั่วคราว** ดังนั้น Patch Parts เหมาะกับการแก้นาน ๆ ครั้งเป็นชุดเล็ก (ไม่เกิน ~10%) ไม่ใช่ OLTP update ถี่ ๆ ครับ"

แหล่งอ้างอิง: [ClickHouse Docs · DELETE Statement](https://clickhouse.com/docs/sql-reference/statements/delete), [Lightweight UPDATE (Patch Parts)](https://clickhouse.com/docs/sql-reference/statements/update)

---

## 4. กลไกที่ 4: Append-only Alternatives ที่ควรใช้แทนเมื่ออัปเดตถี่ (15:31–15:33)

**ข้อความบนสไลด์:**
> **ถ้าข้อมูลอัปเดตต่อเนื่อง (เช่น สถานะ Order, โปรไฟล์ผู้ใช้) → เปลี่ยนจาก "แก้ของเดิม" เป็น "Insert เวอร์ชันใหม่"**
> - **`ReplacingMergeTree(version)`:** Insert แถวใหม่ที่ `version` สูงกว่า (เหมือน Lab 3 บน `shopflow.orders`) แล้วอ่านด้วย `FINAL` หรือ `argMax(status, version)`
> - **`CoalescingMergeTree` (ใหม่ตั้งแต่ `25.6+`):** เหมาะกับ **Partial Column Update** — ส่งมาเฉพาะคอลัมน์ที่เปลี่ยน (คอลัมน์อื่นส่ง `NULL`) ตอน merge จะรวมค่าที่ไม่ใช่ `NULL` ล่าสุดของแต่ละคอลัมน์ให้ (อ่านด้วย `FINAL`)
> - **`CollapsingMergeTree`:** เก็บ `Sign` (`+1` / `-1`) เพื่อหักล้างแถวเดิม (เหมาะกับงานที่เน้น `sum(amount * sign)` เร็ว ๆ)
> - **`ALTER TABLE ... DROP PARTITION`:** ทางที่เร็วและถูกที่สุดเมื่อต้องการลบข้อมูลเป็นชุดใหญ่ตามช่วงเวลา (เช่น ลบเดือนเก่า)

```sql
-- Append-only บน shopflow.orders (ReplacingMergeTree(version) จาก Lab 3)
INSERT INTO shopflow.orders
SELECT order_id, user_id, product_id, amount, 'refunded', version + 1
FROM shopflow.orders FINAL
WHERE user_id % 20 = 1;

-- อ่านสถานะล่าสุดด้วย FINAL หรือ argMax()
SELECT status, count() AS cnt
FROM shopflow.orders FINAL
GROUP BY status;
```

### ตารางเปรียบเทียบทั้ง 4 กลไก (ClickHouse `26.8`)

| กลไก | การทำงานบนดิสก์ | เห็นผลใน `SELECT` | คืนพื้นที่ดิสก์ | เหมาะกับงานแบบไหน |
|---|---|---|---|---|
| **Heavy `ALTER UPDATE/DELETE`** | Rewrite Part ทั้งก้อน (Async) | หลัง mutation เสร็จ | หลัง mutation เสร็จ | แก้/ลบข้อมูลก้อนใหญ่ครั้งคราว (Backfill, GDPR ลบทีละก้อน) |
| **Lightweight `DELETE`** | เขียน mask `_row_exists` (Mutation) | หลัง mutation mask เสร็จ | รอ background merge | ลบข้อมูลบางส่วนนาน ๆ ครั้งโดยไม่อยาก rewrite ทุกคอลัมน์ |
| **Lightweight `UPDATE` (Patch Parts)** | เขียน Patch Part (Delta) | **ทันที** | รอ merge / `APPLY PATCHES` | แก้ข้อมูล ≤ ~10% นาน ๆ ครั้ง (ระวัง Part Limit + ปิด Projection/Skip Index) |
| **Append-only (`Replacing` / `Coalescing` / `DROP PARTITION`)** | Insert Part ใหม่ / ลบทั้ง Partition | ทันทีเมื่ออ่านด้วย `FINAL` / `argMax` | ตอน merge (หรือทันทีเมื่อ `DROP PARTITION`) | **งานอัปเดตถี่ต่อเนื่อง** (Order status, CDC) หรือลบข้อมูลตามรอบเวลา |

แหล่งอ้างอิง: [ClickHouse Docs · ReplacingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/replacingmergetree), [CoalescingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/coalescingmergetree), [DROP PARTITION](https://clickhouse.com/docs/sql-reference/statements/alter/partition#drop-partition)

---

## 5. Misconceptions, Q&A และ Checkpoint (15:33–15:35)

### ความเข้าใจผิดที่พบบ่อย (Misconceptions)
- **เข้าใจผิด:** *"`ALTER TABLE ... UPDATE` ทำงานเหมือน `UPDATE` ใน MySQL/Postgres"*  
  **ความจริง:** เป็นการทำงานแบบ asynchronous และ rewrite data part ทั้งก้อน ไม่ใช่ in-place row update
- **เข้าใจผิด:** *"ClickHouse `26.8` มี Lightweight `UPDATE` (Patch Parts) แล้ว แปลว่ายิง `UPDATE` รายแถวถี่ ๆ แบบ OLTP ได้เลย"*  
  **ความจริง:** ไม่ได้ครับ Patch Parts นับรวมใน part limit (เสี่ยง `Too many parts`), คุ้มเฉพาะ ≤ ~10% ของตาราง และปิดการใช้ Skipping Index กับ Projections ทั้งหมดของตารางระหว่างค้าง merge
- **เข้าใจผิด:** *"สั่ง `DELETE FROM` (Lightweight `DELETE`) แล้วพื้นที่ดิสก์จะลดลงทันที"*  
  **ความจริง:** แค่เขียน mask `_row_exists = 0` ซ่อนไว้ แถวจริงและพื้นที่ดิสก์จะหายก็ต่อเมื่อ background merge ทำงาน
- **เข้าใจผิด:** *"ถ้ามี Primary Index ตรง `WHERE` แล้ว Mutation จะเร็วและไม่แพง"*  
  **ความจริง:** Index ช่วยข้าม Part ที่ไม่เข้าเงื่อนไขได้บ้าง แต่ทุก Part ที่มีแถวตรงเงื่อนไขแม้เพียง 1 แถว ยังคงต้องถูก rewrite ทั้งก้อนอยู่ดี

### Checkpoint · ท้ายบท
- **โจทย์:** *"ระบบอีคอมเมิร์ซต้องอัปเดตสถานะ Order (`paid` → `packed` → `shipped` → `delivered`) ทุกนาที ปริมาณ 10 ล้านแถวต่อวัน ควรออกแบบอย่างไรใน ClickHouse?"*
- **เกณฑ์ผ่าน:**
  - ตอบชัดเจนว่า **ไม่ใช้** Heavy Mutation (`ALTER UPDATE`) และ **ไม่ใช้** Lightweight `UPDATE` (Patch Parts) ยิงถี่ ๆ เพราะจะเกิด rewrite/I/O พีค หรือชน part limit + ปิด Projections
  - เสนอใช้ **Append-only** เช่น **`ReplacingMergeTree(version)`** (อ่านด้วย `FINAL` หรือ `argMax`), **`CoalescingMergeTree`** (ถ้าส่งมาเฉพาะคอลัมน์ที่เปลี่ยน), หรือใช้ **Materialized View** สรุปสถานะแทน

**คำถามส่งต่อ M07:**  
> *"เมื่อกี้เราพูดว่าบางโจทย์เราทำ pre-aggregation ไว้ล่วงหน้าด้วย Materialized View — แต่ Materialized View ใน ClickHouse ทำงานต่างจาก PostgreSQL โดยสิ้นเชิง มันไม่ใช่ cache และมันมีกับดักที่เรียกว่า 'MV เงียบ' มาดูกันใน M07 ครับ!"*

---

## รวมลิงก์อ้างอิง (ClickHouse Official Documentation)
- [ALTER TABLE Mutations](https://clickhouse.com/docs/sql-reference/statements/alter#mutations)
- [System Table: system.mutations](https://clickhouse.com/docs/reference/system-tables/mutations)
- [Lightweight DELETE Statement](https://clickhouse.com/docs/sql-reference/statements/delete)
- [Lightweight UPDATE Statement (Patch Parts)](https://clickhouse.com/docs/sql-reference/statements/update)
- [ReplacingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/replacingmergetree)
- [CoalescingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/coalescingmergetree)
- [ALTER TABLE ... DROP PARTITION](https://clickhouse.com/docs/sql-reference/statements/alter/partition#drop-partition)

ถัดไป: [M07 · Views & Materialized Views](M07-materialized-views.md)
