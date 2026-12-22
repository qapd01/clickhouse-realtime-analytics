# Real-Time Analytics with ClickHouse — Course Outline v3

**หลักสูตร:** Real-Time Analytics with ClickHouse — From Zero to Production
**รูปแบบ:** 2 วัน hands-on workshop · ~30 คน · **เวลาสอนจริง 345 นาที/วัน** (หลังหักพัก 30 + กลางวัน 45) + **buffer 30 นาที (16:00–16:30)**
**ที่มา:** โครงหลักสูตร ODT + technical & learning design review (v3 pacing refinement)
**สถานะ:** v3 ล็อกโครงสร้างและเวลาพร้อมใช้งานจริง (รุ่นอ้างอิง ClickHouse `26.8` LTS)

---

## 1. เป้าหมายหลักสูตร (Learning Outcomes)

1. อธิบายสถาปัตยกรรม ClickHouse (columnar, part, MergeTree, merge) และเลือกใช้ได้ตรงงาน
2. ออกแบบ schema ให้สอดคล้องกับ query pattern จริง
3. นำเข้าข้อมูล batch และ streaming พร้อม MV สำหรับ pre-aggregation
4. เขียน SQL เชิงวิเคราะห์ รวม join/enrichment และจัดการ update/delete อย่างปลอดภัย
5. ติดตั้ง cluster แบบ shard + replica และเข้าใจ trade-off
6. deploy, configure, monitor, troubleshoot ClickHouse ใน production

---

## 2. Objectives ต่อ Module

| # | Module | Objective (วัดผลได้) | หลักฐาน |
|---|--------|----------------------|---------|
| M0 | Orientation / mental model | อธิบายว่าทำไม columnar scan/aggregate เร็ว และระบุงานที่ไม่เหมาะ 1 อย่าง | ตอบปากเปล่า |
| M1 | Architecture: part / merge / sparse index | อธิบายวงจร INSERT → part → merge และคาดการณ์จำนวน part จากลำดับ insert ได้ | ทำนายก่อนรัน lab |
| M2 | Data modeling | เลือก ORDER BY + PARTITION BY ให้ 3 query pattern พร้อมเหตุผลด้าน cardinality/granule | schema + เหตุผล |
| M3 | Ingestion | import หลาย format ได้ และอธิบายว่า at-least-once ทำให้ duplicate ตรงไหน + เลือกกลไก dedupe | pipeline + checkpoint |
| M4 | SQL analytics | เขียน aggregate/window ตอบโจทย์ธุรกิจ และอ่าน EXPLAIN หา read_rows/granules ได้ | 3 query + EXPLAIN |
| M5 | Joins | เลือก join vs denormalize ตามขนาด dimension และชี้ memory risk (dictionary เป็นข้อสังเกต 3 นาที) | เปรียบ 2 วิธี |
| M6 | Mutations | แยกต้นทุน heavy mutation (`ALTER UPDATE/DELETE`) กับ lightweight `UPDATE`/`DELETE` และเลือกทางเลือกที่เหมาะ | ข้อสอบสถานการณ์ |
| M7 | Views / MV | ออกแบบ MV สำหรับ incremental aggregation และอธิบายว่าอ่านต้องใช้ `-Merge` เพราะอะไร | MV ผลตรง |
| M8 | Sharding & replication | อธิบายการกระจาย query บน Distributed table และออกแบบ topology 2 shard × 2 replica | diagram |
| M9 | Data management | ตั้ง TTL และอธิบายผลต่อ part lifecycle (tiered storage เป็น demo) | TTL ทำงาน |
| M10 | Config | แก้ setting ระดับ query / user / profile และอธิบายลำดับ precedence | ตั้ง 3 ระดับใน Lab 4 |
| M11 | Deploy cluster | deploy 2×2 + Keeper และยืนยัน replication ทำงาน | query ยืนยัน |
| M12 | Operate & maintain | วินิจฉัย 4 อาการจาก system table (too many parts, replica lag, memory limit, stuck mutation) | incident drill |

**Prerequisite chain:** M1 มาก่อนทุกอย่าง → M6, M9, M12 อ้างอิงเรื่อง part ทั้งหมด · M1+M2 → M4 → M5 · M2 → M3 (เลือก engine/dedupe ต้องเข้าใจ key ก่อน) · M2+M4 → M7 · M8+M10 → M11 → M12

---

## 3. Prerequisites (Day 0 prework)

- Docker Engine + Compose v2 (`docker run hello-world` ผ่าน), CLI พื้นฐาน, SQL พื้นฐาน
- RAM ≥ 8 GB (แนะนำ 16), disk ว่าง ≥ 20 GB, CPU 4 core+, port `8123–8126` / `9000–9003` / `9363` / `19092` ว่าง
- Mac/Win: Docker Desktop ตั้ง memory ≥ 8 GB
- pre-pull image: `clickhouse/clickhouse-server:26.8`, `clickhouse/clickhouse-keeper:26.8`, `redpandadata/redpanda:v24.2.4`
- ไม่ต้องมีประสบการณ์ ClickHouse มาก่อน

---

## 4. Day 1 — Foundations, Ingestion & Analytics (345 นาทีสอนจริง + buffer 16:00–16:30)

| เวลา | นาที | บล็อก | ถ้าเวลาขาด |
|---|---|---|---|
| 09:00–09:20 | 20 | Opening, baseline quiz 5 ข้อ, env check + **L0 first contact** | ย่อ quiz เหลือ 3 ข้อ |
| 09:20–09:45 | 25 | Use cases + เมื่อไหร่ **ไม่ควร** ใช้ (OLTP, row update ถี่, transaction) | พูด 15 นาที |
| 09:45–10:35 | 50 | Architecture: part / merge / granule / sparse primary index | ตัดไม่ได้ |
| 10:35–10:50 | 15 | พัก | |
| 10:50–11:35 | 45 | **Lab 1 — Anatomy + part explosion** | ตัดขั้น stretch |
| 11:35–12:15 | 40 | Data modeling: type selection, ORDER BY vs PARTITION BY, codec, denormalize | ย่อ codec เหลือ 3 นาที |
| 12:15–13:00 | 45 | พักกลางวัน | |
| 13:00–13:40 | 40 | **Lab 2 — Schema A/B benchmark** + `EXPLAIN indexes = 1` (`use_query_condition_cache = 0`) | ใช้ schema สำเร็จรูป ไม่ต้องเขียนเอง |
| 13:40–14:05 | 25 | Ingestion talk: batch (`10k–100k`), `async_insert`, delivery semantics, Kafka 5 นาที | Kafka เหลือ 2 นาที |
| 14:05–14:30 | 25 | **Lab 3 (สั้น):** โหลดไฟล์, `async_insert`, ส่งซ้ำดู dedupe | เป็น demo โดยผู้สอน |
| 14:30–14:45 | 15 | พัก | |
| 14:45–15:20 | 35 | SQL + JOIN: talk 20 นาที (`join_use_nulls`, `GLOBAL JOIN`, denormalize, dictionary 3 นาที) + exercise 15 นาที | exercise เหลือ 1 ข้อ |
| 15:20–15:35 | 15 | Mutations: live demo (`ALTER UPDATE` vs Lightweight `UPDATE`/`DELETE` vs `ReplacingMergeTree`) | |
| 15:35–16:00 | 25 | **M7 — MV + `-State`/`-Merge` + demo "MV เงียบ"** (projections/skip index ย้ายไป reading) | |
| 16:00–16:30 | 30 | *Buffer / Q&A / ชดเชยเวลา* | |

---

## 5. Day 2 — Distributed, Scaling & Production Ops (345 นาทีสอนจริง + buffer 16:00–16:30)

| เวลา | นาที | บล็อก | ถ้าเวลาขาด |
|---|---|---|---|
| 09:00–09:10 | 10 | Recap + map ของวัน | |
| 09:10–09:50 | 40 | Sharding vs replication, Distributed, Keeper, `ON CLUSTER`, resharding | |
| 09:50–10:05 | 15 | **M10 — Config layers + precedence** (ส่วนลงมือตั้ง setting 3 ระดับทำใน Lab 4) | RBAC/TLS เป็น reading |
| 10:05–10:20 | 15 | พัก | |
| 10:20–11:15 | 55 | **Lab 4 — Cluster 2×2 + Keeper 3 โหนด (M11)** | ใช้ compose สำเร็จรูป ผู้เรียนทำแค่ `ON CLUSTER` + ตั้ง setting 3 ระดับ + kill replica |
| 11:15–11:45 | 30 | **M9 — Managing data:** TTL (`ttl_only_drop_parts = 1`), partition, backup concept, tiered storage เป็น demo | |
| 11:45–12:45 | 60 | **Lab 5 — MV real-time pipeline** (รวม recap `-State`/`-Merge` สั้น ๆ) | TTL/backfill เป็น stretch; เสร็จก่อนไปพักกลางวันก่อนได้ |
| 12:45–13:30 | 45 | พักกลางวัน *(หมายเหตุ: ขยับจาก 12:15 เพื่อรองรับ Lab 5 — แจ้งผู้จัดล่วงหน้า)* | |
| 13:30–14:05 | 35 | **M12 — Operating:** system tables, Prometheus metrics, incident playbook | |
| 14:05–14:50 | 45 | **Lab 6 — Incident drill 4 เคส** (too many parts, memory limit, stuck mutation, replica lag) | เหลือ 3 เคส |
| 14:50–15:05 | 15 | พัก | |
| 15:05–15:30 | 25 | Production readiness: sizing, HA topology, rolling upgrade (`server` ก่อน `keeper`), checklist | |
| 15:30–16:00 | 30 | **Quiz 10 ข้อ + Q&A + แนะนำ take-home capstone** | |
| 16:00–16:30 | 30 | *Buffer / Q&A / ชดเชยเวลา* | |

---

## 6. Lab Progression (~40–46% ของเวลาสอนทุกวัน)

| Lab | ชื่อ | เวลา | Dataset | สิ่งที่ได้ | Checkpoint |
|---|---|---|---|---|---|
| L0 | First contact | 15 | ShopFlow SQL (`sql/00_setup.sql`) | ต่อได้ โหลด dataset ดู compression ratio | "ทำไม COUNT(*) ถูกกว่า SELECT *" |
| Lab 1 | Anatomy + part explosion | 45 | generated events | เห็น part/merge/disk, เข้าใจ batch insert | ทำนายจำนวน part ก่อนรัน |
| Lab 2 | Schema A/B benchmark | 40 | ชุดเดิม | พิสูจน์ว่า ORDER BY/partition/codec เปลี่ยนต้นทุนจริง | อธิบายว่าทำไมแบบที่ชนะชนะ |
| Lab 3 | Batch + `async_insert` + dedupe (in-class) | 25 | ไฟล์ตัวอย่าง | โหลดไฟล์, `async_insert`, ส่งซ้ำดู dedupe | duplicate เกิดขั้นไหน แก้ที่ไหน |
| Lab 4 | Cluster 2×2 + Keeper + Config 3 ระดับ | 55 | ชุดเดิม | `ON CLUSTER`, setting 3 ระดับ, failover | insert shard 1 อ่านจาก node อื่นได้ |
| Lab 5 | MV real-time pipeline | 60 | event stream | AggregatingMergeTree (`-State`/`-Merge`), stretch: TTL/backfill | ผล MV ตรงกับ query ตรงไหม |
| Lab 6 | Incident drill (4 เคส) | 45 | seeded 4 เคส | debug จาก system tables | วินิจฉัยก่อนใบ้ |
| Lab 7 (hw) | TTL + tiered + backup | — | — | retention & backup ระดับ production | — |
| Capstone | take-home (ข้อ 11) | 90 | requirement ธุรกิจ | ประกอบทุกส่วน (พร้อม rubric) | rubric + quiz ท้าย Day 2 |

**Checkpoint pattern ทุก 25–30 นาที:** predict → run → compare

---

## 7. Live Demos (7 ตัว สั้นแต่จำได้)

1. First contact: รัน query แรกบน `numbers(6)` และสร้างชุดข้อมูล ShopFlow (`make setup`) ภายใน ~2 วินาที — ช่วงเปิด
2. merge สด: insert 1M แถว แล้วเปิด `system.merges` ระหว่างสอน
3. `EXPLAIN indexes=1` ให้เห็น sparse index prune
4. `join_use_nulls` gotcha: LEFT JOIN ได้ `0` ไม่ใช่ `NULL` → แก้ด้วย `join_use_nulls=1`
5. mutation async: `ALTER DELETE` ตอบทันที แต่ SELECT ยังเห็นข้อมูลเดิม → ดู `system.mutations.is_done`
6. MV เงียบ: insert ผ่าน path อื่น MV ไม่ทำงาน — บั๊กที่เจอบ่อยใน prod
7. replica catch-up: stop replica → insert → start → ดู queue drain

---

## 8. Misconceptions (ใส่ให้ครบในสไลด์)

- merge เป็น background ไม่ใช่ merge-on-read; INSERT แล้วอ่านได้ทันที แต่ heavy `ALTER UPDATE/DELETE` ต้อง rewrite part
- ORDER BY ไม่ใช่ B-tree PK — เป็น sparse index, เรียงแยกกันแต่ละ part, ไม่ unique
- INSERT เล็กถี่ → part explosion (`parts_to_throw_insert` default 3000 ต่อ partition); INSERT ไม่ใช่ transaction → batch ให้ใหญ่ (`10k–100k` แถว)
- Heavy mutation เป็น async และแพง ส่วน Lightweight `UPDATE` (Patch Parts) ยังนับรวม part limit และปิด Skipping Index/Projections ระหว่างค้าง merge — ไม่เหมาะกับการอัปเดตถี่ระดับ OLTP
- ReplacingMergeTree dedupe เป็น eventual — ต้อง `FINAL` หรือ `argMax`
- JOIN ต่างจาก RDBMS: hash join (ค่า default) โหลด right table เข้า memory (มี algorithm อื่นที่ spill ลงดิสก์ได้เช่น `grace_hash`/`partial_merge`), ไม่มี index nested loop, `join_use_nulls = 0` โดย default → ค่าที่หายกลายเป็น `0`/`''`, distributed ต้อง `GLOBAL JOIN`, ทางที่ดีคือ denormalize
- Nullable มีต้นทุน (ไฟล์แยก) และใช้ใน `ORDER BY` ไม่ได้โดย default (ต้องเปิด `allow_nullable_key = 1` ซึ่งไม่แนะนำ)
- MV ไม่ใช่ cache — เป็น insert trigger, ไม่ backfill อัตโนมัติ, `POPULATE` มี race
- Replication ≠ sharding; Distributed engine ไม่เก็บ data
- ไม่ใช่ OLTP: ไม่มี multi-statement transaction, ไม่เหมาะ high-concurrency single-row
- Kafka engine ไม่ exactly-once โดยตัวมันเอง (อย่างดีคือ at-least-once)
- `FINAL` แพง; `COUNT(*)` ถูก แต่ `SELECT *` กว้าง ๆ ไม่ถูก

---

## 9. Core vs Cut (ถ้าเวลาขาด)

| หัวข้อ | สถานะ |
|---|---|
| Architecture: parts/merges/index | Core — ตัดไม่ได้ |
| Data modeling (ORDER BY/partition/types) | Core |
| Batch ingest + async_insert | Core |
| Streaming ingest (Kafka) | Core แต่ย่อเป็น demo 20 นาทีได้ |
| JOIN semantics + join_use_nulls | Core (ย่อได้ แต่ต้องมี gotcha) |
| Mutations + ReplacingMergeTree | Core (ย่อเป็น demo) |
| Sharding vs replication (concept) | Core |
| Lab 4 cluster เต็มรูปแบบ | Core (ย่อเป็น cluster สำเร็จรูปได้) |
| Config layers | Core (ย่อ) |
| Observability + incident drill | Core — คุณค่าสูงสุดของ Day 2 |
| TTL / tiered storage | Nice-to-have (concept 10 นาที) |
| Backup/RESTORE เชิงลึก | Nice-to-have |
| Projections / skip index | Nice-to-have |
| Quotas / workload scheduling | ตัด |
| Kubernetes operator, ClickHouse Cloud | ตัด — ชี้เป็น reading |
| Refreshable MV, dictionaries, window function ลึก | ตัด |
| Vector search / query cache | ตัด |

**แผนสำรอง:** ช้ากว่า 45 นาที → ตัด Lab 3 เหลือ demo, ตัด Lab 7, ย่อ Lab 4 เป็น cluster ที่เตรียมไว้

---

## 10. เทคนิคสอน Mixed-skill

- จับคู่ analyst + ops สลับคู่ทุกครึ่งวัน, role card *Query Owner* / *Cluster Owner*, สลับบทบาททุก lab
- สอนศัพท์สองภาษา: ops ใช้ LSM/SSTable/compaction, analyst ใช้ B-tree range scan/granule → teach-back 90 วินาที
- Hint card 2 ระดับ: green = ชี้แนวทาง, red = เฉลยเกือบเต็ม เปิดเองเมื่อติด 10 นาที
- Stretch / safety net ขนานกัน: งานเสริม (เร็วขึ้น 10×, ลด memory) + skeleton config/schema
- หลีกเลี่ยง: live-typing docker-compose/YAML ทั้งไฟล์, สมมติทุกคนรู้ Kafka internals, demo ที่พึ่ง network ภายนอก
- 25% buffer + ประกาศ cut line ล่วงหน้า + glossary board กลางห้อง

---

## 11. Assessment

- **Quiz 10 ข้อ trade-off** ("เลือกอะไรเพราะอะไร") ไม่ใช่ trivia
- **Capstone 90 นาที** (เดี่ยว/คู่) ส่ง 6 อย่าง: schema + เหตุผล, pipeline batch+streaming, query 3 ข้อ, MV 1 ตัว, ops plan 1 หน้า, trade-off memo 1 หน้า
- **Rubric 4 ด้าน:** correctness 40% / performance reasoning 25% / operability 20% / communication 15% (ผ่าน/ดี/ดีมาก ตามพฤติกรรม)

---

## 12. Trainer Prep

- **Lab repo:** `compose/single-node.yml`, `compose/cluster-2x2.yml` (+ keeper ×3), `sql/00_setup.sql` (ShopFlow generator), `labs/01..07` (`starter`/`solution`/`checkpoint.sql`), `incidents/seed-incidents.sh` (4 เคส), `Makefile` + `run.bat` (`up-1`, `setup`, `lab1`..`lab7`, `up-cluster`)
- **Dataset:** ใช้ ShopFlow SQL generator (`sql/00_setup.sql`) สร้างข้อมูล deterministic ในเครื่อง 100% offline (`dim_products` 50k, `dim_users` 1M, `gen_events` 10M) — ไม่ต้องพึ่ง Wi-Fi หน้างาน และใช้ช่วงเวลา 30 วันย้อนหลังจาก `now()` ทำให้ TTL ทำงานตรงทุกวันที่สอน
- Pin version ให้ตรงกันทุกเครื่อง, pre-pull images, รัน lab ทุกตัวบนเครื่องผู้เรียนจริง 1 เครื่องก่อนสอน
- พิมพ์: cheat sheet, role cards, pairing matrix, เฉลย checkpoint, incident cards
- Cluster กลางสำรอง 1 ชุดสำหรับคนที่ Docker มีปัญหา (สำคัญมากกับ 30 คน), teardown script, backup snapshot
- "Known-bad" ตัวอย่าง 2–3 อันสอน anti-pattern (ORDER BY cardinality ต่ำ, MV ซ้อน MV)
- TA 2–3 คน (1 TA : 12–15 คน)

---

## 13. มติที่ล็อกแล้วใน v3

1. **เวลาเลิก:** เลิก 16:00 (345 นาทีสอนจริง/วัน) + **buffer 30 นาที (16:00–16:30)** สำหรับ Q&A หรือชดเชยเวลา (ไม่ขยายเป็น 17:00)
2. **Capstone:** ทำเป็น take-home พร้อม rubric และ query ตรวจผลลัพธ์ โดยใช้ **Quiz 10 ข้อท้าย Day 2 (15:30–16:00)** เป็นหลักฐานวัดผลในห้อง
3. **Streaming & Lab 3:** คง **Lab 3 แบบสั้น (25 นาที)** ไว้ในบ่าย Day 1 (โหลดไฟล์, `async_insert`, dedupe) และให้ **Lab 5 (60 นาที, Day 2)** ครอบ real-time MV pipeline
4. **จุดที่ต้องประสานงานล่วงหน้า:** พักกลางวัน Day 2 อยู่ที่ **12:45–13:30** (ต่างจาก Day 1 ที่ 12:15–13:00) เพื่อให้ Lab 5 จบก่อนพักกลางวัน — ควรแจ้งผู้จัดล่วงหน้า หรือสลับ Lab 5 ไปหลังพักหากสถานที่บังคับเวลาพักกลางวันตรงกันทั้ง 2 วัน
