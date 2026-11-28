# Real-Time Analytics with ClickHouse — Course Outline v2

**หลักสูตร:** Real-Time Analytics with ClickHouse — From Zero to Production
**รูปแบบ:** 2 วัน hands-on workshop · ~30 คน · contact 420 นาที/วัน + buffer 30 นาที
**ที่มา:** โครงหลักสูตร ODT + technical spine (Nova) + learning design (Athena)
**สถานะ:** v2 รวมครบ · มี 3 ข้อที่ต้องตัดสินใจ (ข้อ 13)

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
| M5 | Joins | เลือก join vs dictionary vs denormalize ตามขนาด dimension และชี้ memory risk | เปรียบ 2 วิธี |
| M6 | Mutations | อธิบายต้นทุน ALTER UPDATE/DELETE (part rewrite) และเลือกทางเลือกที่เหมาะกว่า | ข้อสอบสถานการณ์ |
| M7 | Views / MV | ออกแบบ MV สำหรับ incremental aggregation และอธิบายว่าอ่านต้องใช้ `-Merge` เพราะอะไร | MV ผลตรง |
| M8 | Sharding & replication | อธิบายการกระจาย query บน Distributed table และออกแบบ topology 2 shard × 2 replica | diagram |
| M9 | Data management | ตั้ง TTL / tiered storage และอธิบายผลต่อ part lifecycle | config ทำงาน |
| M10 | Config | แก้ setting ระดับ query / user / profile และอธิบายลำดับ precedence | 3 setting ถูกระดับ |
| M11 | Deploy cluster | deploy 2×2 + Keeper และยืนยัน replication ทำงาน | query ยืนยัน |
| M12 | Operate & maintain | วินิจฉัย 3 อาการจาก system table (too many parts, replication lag, memory limit) | incident drill |

**Prerequisite chain:** M1 มาก่อนทุกอย่าง → M6, M9, M12 อ้างอิงเรื่อง part ทั้งหมด · M1+M2 → M4 → M5 · M2 → M3 (เลือก engine/dedupe ต้องเข้าใจ key ก่อน) · M2+M4 → M7 · M8+M10 → M11 → M12

---

## 3. Prerequisites (Day 0 prework)

- Docker Engine + Compose v2 (`docker run hello-world` ผ่าน), CLI พื้นฐาน, SQL พื้นฐาน
- RAM ≥ 8 GB (แนะนำ 16), disk ว่าง ≥ 20 GB, CPU 4 core+, port 8123 / 9000 / 9092 ว่าง
- Mac/Win: Docker Desktop ตั้ง memory ≥ 8 GB
- pre-pull image: `clickhouse/clickhouse-server`, `clickhouse/clickhouse-keeper`, `redpanda`, `minio`
- ไม่ต้องมีประสบการณ์ ClickHouse มาก่อน

---

## 4. Day 1 — Foundations, Ingestion & Analytics (420 นาที)

| เวลา | นาที | Module | รูปแบบ | ผลลัพธ์ |
|---|---|---|---|---|
| 09:00–09:20 | 20 | Opening: เป้าหมาย, baseline quiz 5 ข้อ, env check + **L0 first contact** (query สำเร็จรูป, ดู `system.parts`) | talk + lab | ทุกคนต่อได้ |
| 09:20–09:45 | 25 | Real-time analytics use cases + เมื่อไหร่ **ไม่ควร** ใช้ (OLTP, row update ถี่, transaction) | talk | เลือกใช้ถูก |
| 09:45–10:35 | 50 | Architecture: columnar layout, MergeTree anatomy, part / partition / granule, sparse primary index, background merge | talk + diagram | อ่าน system.parts ได้ |
| 10:35–10:50 | 15 | พัก | | |
| 10:50–11:35 | 45 | **Lab 1 — Anatomy + part explosion** | lab | เห็น part/merge จริง |
| 11:35–12:15 | 40 | Data modeling: type selection, ORDER BY vs PARTITION BY, codec, LowCardinality, เลี่ยง Nullable, denormalize | talk | ออกแบบ schema ได้ |
| 12:15–13:00 | 45 | พักกลางวัน | | |
| 13:00–13:40 | 40 | **Lab 2 — Schema A/B benchmark** + อ่าน EXPLAIN indexes=1 | lab | ตัวเลขก่อน–หลัง |
| 13:40–14:15 | 35 | Ingestion: batch (file/url/s3), async_insert, Kafka engine vs Connect, delivery semantics | talk | เลือกวิธี ingest ถูก |
| 14:15–14:55 | 40 | SQL for analytics + JOIN: semantics, `join_use_nulls`, GLOBAL JOIN, join algorithm, เมื่อไหร่ควร denormalize | talk + demo | เขียน analytic SQL ได้ |
| 14:55–15:10 | 15 | พัก | | |
| 15:10–15:45 | 35 | Mutations: ALTER UPDATE/DELETE (async), `mutations_sync`, lightweight DELETE, Replacing/Collapsing (demo) | talk + demo | ไม่ใช้ mutation ผิดที่ |
| 15:45–16:00 | 15 | Query acceleration preview: projections, skip index, materialized view (ต่อ Lab 5) | talk | รู้ทางเลือก |

---

## 5. Day 2 — Distributed, Scaling & Production Ops (420 นาที)

| เวลา | นาที | Module | รูปแบบ | ผลลัพธ์ |
|---|---|---|---|---|
| 09:00–09:15 | 15 | Recap + map ของวัน | talk | |
| 09:15–10:00 | 45 | Sharding vs replication, Distributed engine (ไม่เก็บ data), ReplicatedMergeTree, Keeper, `ON CLUSTER`, resharding | talk + diagram | แยก shard/replica ออก |
| 10:00–10:40 | 40 | Configuring (M10): config.xml / users.xml / config.d, settings profile, precedence, SQL RBAC & TLS overview | talk | หา setting ถูกที่ก่อน deploy |
| 10:40–10:55 | 15 | พัก | | |
| 10:55–11:45 | 50 | **Lab 4 — Deploy Cluster 2×2 + Keeper 3 node (M11)**, ON CLUSTER, GLOBAL JOIN, kill replica แล้วดู catch-up | lab | ดูแล cluster เบื้องต้นได้ |
| 11:45–12:20 | 35 | Managing data (M9): TTL (`ttl_only_drop_parts=1` + tiered to S3/MinIO), partition management, BACKUP/RESTORE, schema evolution | talk | วาง retention ได้ |
| 12:20–13:05 | 45 | พักกลางวัน | | |
| 13:05–13:50 | 45 | **Lab 5 — MV real-time pipeline** (รวม 10-min recap `-State/-Merge`): source → raw → MV → dashboard query + TTL | lab | ต่อ real-time pipeline |
| 13:50–14:30 | 40 | Operating: system.query_log/parts/replicas/mutations, Prometheus, metric ที่ต้องเฝ้า, incident playbook | talk | รู้ว่าเฝ้าอะไร |
| 14:30–14:45 | 15 | พัก | | |
| 14:45–15:25 | 40 | **Lab 6 — Incident drill** (4 เคส seeded) | lab | debug ได้จริง |
| 15:25–16:00 | 35 | Production readiness: sizing, HA topology, upgrade/rollout, checklist + มอบหมาย Lab 7 / capstone | talk | ไป prod ได้ |

---

## 6. Lab Progression (รวมสองทีม)

| Lab | ชื่อ | เวลา | Dataset | สิ่งที่ได้ | Checkpoint |
|---|---|---|---|---|---|
| L0 | First contact | 15 | snapshot สำเร็จรูป | ต่อได้ ดู compression ratio | "ทำไม COUNT(*) ถูกกว่า SELECT *" |
| Lab 1 | Anatomy + part explosion | 45 | generated events 5–10M แถว | เห็น part/merge/disk, เข้าใจ batch insert | ทำนายจำนวน part ก่อนรัน |
| Lab 2 | Schema A/B benchmark | 40 | ชุดเดิม | พิสูจน์ว่า ORDER BY/partition/codec เปลี่ยนต้นทุนจริง | อธิบายว่าทำไมแบบที่ชนะชนะ |
| Lab 3 (hw/demo) | Batch + streaming ingest | 35 | CSV/Parquet + Redpanda | ต่อ Kafka → CH, at-least-once | duplicate เกิดขั้นไหน แก้ที่ไหน |
| Lab 4 | Cluster 2×2 + Keeper | 50 | ชุดเดิม | ON CLUSTER, Distributed, failover | insert shard 1 อ่านจาก node อื่นได้ |
| Lab 5 | MV real-time pipeline | 45 | event stream | AggregatingMergeTree + TTL + backfill | ผล MV ตรงกับ query ตรงไหม |
| Lab 6 | Incident drill | 40 | seeded 4 เคส | debug จาก system tables | วินิจฉัยก่อนใบ้ |
| Lab 7 (hw) | TTL + tiered + backup | — | — | retention ระดับ production | — |
| Capstone | take-home (ข้อ 12) | 90 | requirement ธุรกิจ | ประกอบทุกส่วน | rubric |

**Checkpoint pattern ทุก 25–30 นาที:** predict → run → compare

---

## 7. Live Demos (7 ตัว สั้นแต่จำได้)

1. `clickhouse-local` อ่าน Parquet บรรทัดเดียว ไม่ต้องมี server — ช่วงเปิด
2. merge สด: insert 1M แถว แล้วเปิด `system.merges` ระหว่างสอน
3. `EXPLAIN indexes=1` ให้เห็น sparse index prune
4. `join_use_nulls` gotcha: LEFT JOIN ได้ `0` ไม่ใช่ `NULL` → แก้ด้วย `join_use_nulls=1`
5. mutation async: `ALTER DELETE` ตอบทันที แต่ SELECT ยังเห็นข้อมูลเดิม → ดู `system.mutations.is_done`
6. MV เงียบ: insert ผ่าน path อื่น MV ไม่ทำงาน — บั๊กที่พบบ่อยสุดใน prod
7. replica catch-up: stop replica → insert → start → ดู queue drain

---

## 8. Misconceptions (ใส่ให้ครบในสไลด์)

- merge เป็น background ไม่ใช่ merge-on-read; INSERT แล้วอ่านได้ทันที แต่ UPDATE/DELETE ต้อง rewrite part
- ORDER BY ไม่ใช่ B-tree PK — เป็น sparse index, เรียงแยกกันแต่ละ part, ไม่ unique
- INSERT เล็กถี่ → part explosion (`parts_to_throw_insert` default 3000 ต่อ partition); INSERT ไม่ใช่ transaction → batch ให้ใหญ่
- Mutation เป็น async และแพง — ไม่ใช่ทางสำหรับ row-level update ถี่; ReplacingMergeTree/CollapsingMergeTree แทน
- ReplacingMergeTree dedupe เป็น eventual — ต้อง `FINAL` หรือ `argMax`
- JOIN ต่างจาก RDBMS: right table เข้า memory, ไม่มี index nested loop, `join_use_nulls=0` โดย default → ค่าที่หายกลายเป็น `0`/`''`, distributed ต้อง GLOBAL JOIN, ทางที่ดีคือ denormalize
- Nullable มีต้นทุน (ไฟล์แยก) และห้ามใช้ใน ORDER BY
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

- **Lab repo:** `compose/single-node.yml`, `compose/cluster-2x2.yml` (+ keeper ×3), `data/` snapshot + load scripts, `labs/01..07` (starter/solution/checkpoint.sql), `incidents/` seed 4 เคส, `Makefile` (up-1, up-cluster, load, lab1…)
- Dataset: snapshot Parquet จาก datasets.clickhouse.com (hits, nyc_taxi, wikistat) — **ต้อง verify URL จริงก่อนวันสอน** และเตรียม offline tarball (wifi ที่ venue มักไม่พอสำหรับ 30 คน)
- Pin version ให้ตรงกันทุกเครื่อง, pre-pull images, รัน lab ทุกตัวบนเครื่องผู้เรียนจริง 1 เครื่องก่อนสอน
- พิมพ์: cheat sheet, role cards, pairing matrix, เฉลย checkpoint, incident cards
- Cluster กลางสำรอง 1 ชุดสำหรับคนที่ Docker มีปัญหา (สำคัญมากกับ 30 คน), teardown script, backup snapshot
- "Known-bad" ตัวอย่าง 2–3 อันสอน anti-pattern (ORDER BY cardinality ต่ำ, MV ซ้อน MV)
- TA 2–3 คน (1 TA : 12–15 คน)

---

## 13. ประเด็นที่ต้องตัดสินใจ (ต้องการคำตอบจากคุณ)

1. **เวลาเลิก:** Nova ออกแบบ 09:00–16:00 (420 นาที + buffer) แต่ draft แรกผมใช้ 17:00 — จะใช้แบบไหน
2. **Capstone:** Athena ออกแบบ 90 นาทีในคลาส แต่ตาราง Nova เต็มถึง 16:00 → แนะนำทำเป็น take-home 1 สัปดาห์ + rubric (Day 2 มี incident drill ที่คุณค่าสูงกว่า)
3. **Streaming lab:** Day 1 ไม่มีช่องพอ — ตอนนี้ผมย้าย Lab 3 เป็น homework/demo และให้ Lab 5 (Day 2) เป็นตัวครอบ streaming จริง ยืนยันได้ไหม
