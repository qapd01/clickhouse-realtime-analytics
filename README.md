# Real-Time Analytics with ClickHouse — From Zero to Production

คอร์ส Hands-on Workshop 2 วัน (รุ่นอ้างอิง **ClickHouse `26.8` LTS**) ครอบคลุมตั้งแต่พื้นฐาน Columnar/MergeTree, Data Modeling, Ingestion, Real-Time Materialized Views, Cluster 2×2 + Keeper ไปจนถึง Production Operations และ Incident Drill โดยใช้ชุดข้อมูลจำลอง **ShopFlow** ที่ generate ด้วย SQL ล้วน (ไม่พึ่งไฟล์ภายนอกหรือ Wi-Fi หน้างาน)

---

## Course Overview

- **รูปแบบ:** 2-Day Hands-on Workshop · ~30 คน · สอนจริง 345 นาที/วัน (09:00–16:00) + Buffer/Q&A 30 นาที (16:00–16:30)
- **สัดส่วนลงมือทำ:** ~40–46% ของเวลาสอนทุกวัน (7 Labs + Incident Drill 4 เคส + Quiz 10 ข้อ + Take-home Capstone)
- **กลุ่มเป้าหมาย:** Data Engineer, Backend Engineer, Analytics Engineer และ SRE/Platform Engineer (มีพื้นฐาน SQL และ Docker CLI — ไม่จำเป็นต้องเคยใช้ ClickHouse มาก่อน)
- **Learning Outcomes:**
  1. อธิบายสถาปัตยกรรม ClickHouse (Columnar, Part, MergeTree, Background Merge, Sparse Index) และแยกงานที่เหมาะ/ไม่เหมาะได้
  2. ออกแบบ Schema (`ORDER BY`, `PARTITION BY`, Data Types, Codecs) ให้สอดคล้องกับ Query Pattern จริง
  3. ออกแบบ Ingestion (Batch, `async_insert`, Deduplication, Streaming) และ Materialized View (`-State`/`-Merge`) สำหรับ Real-Time Aggregation
  4. เขียน Analytical SQL, จัดการ JOIN/Memory Risk และเลือกวิธี Update/Delete (`ALTER` vs Lightweight `UPDATE`/`DELETE` vs `ReplacingMergeTree`) อย่างปลอดภัย
  5. ติดตั้งและดูแล Cluster แบบ Sharding + Replication (2×2 + Keeper 3 โหนด) และตั้งค่า Config 3 ระดับได้
  6. Monitor, ตั้ง TTL/Backup และวินิจฉัย Incident ใน Production จาก System Tables ได้จริง

---

## สำหรับ Reviewer (Start Here)

หากต้องการรีวิวภาพรวมคอร์สโดยเร็ว แนะนำไล่อ่านตามลำดับนี้:

| ต้องการตรวจเรื่อง | ไฟล์ที่ควรเปิด |
|---|---|
| ภาพรวมหลักสูตร, ตารางเวลา, Cut List และแนวทางสอน | [course-outline.md](course-outline.md) · [Google Docs ฉบับรวม 5 แท็บ](https://docs.google.com/document/d/1-u5x41QH1Xoi5a0wKvjqULXjYuB13U2f3esGSKG1itI/edit) |
| สไลด์สอนจริง (Canva + `.pptx` แก้ไขได้ พร้อม Speaker Notes) | Canva: [Day 1 (26 หน้า)](https://www.canva.com/d/60nDlPCO8uh0aLy) · [Day 2 (20 หน้า)](https://www.canva.com/d/BrRzU6nNKQAOZEa) · Local: [slides/th/](slides/th/), [slides/en/](slides/en/) |
| คู่มือสอนละเอียดราย Module (บทพูด + Diagram + Checkpoint) | [teaching/day-1/](teaching/day-1/) (M00–M07) · [teaching/day-2/](teaching/day-2/) (M08–M12) |
| แบบวัดผล (Quiz 10 ข้อ Trade-off + Take-home Capstone & Rubric) | [teaching/day-2/M12-operating.md](teaching/day-2/M12-operating.md) (หัวข้อ 4–5 ท้ายไฟล์) |
| โพยตอบคำถามเชิงลึก (12 คำถามระดับ Senior / Architect) | [documents/instructor-deep-qa.md](documents/instructor-deep-qa.md) |
| โจทย์และเฉลย Lab ทั้ง 7 ชุด + Incident Drill | [labs/](labs/) (`starter.sql`, `solution.sql`, `checkpoint.sql`) |
| หลักฐานการเทียบข้อมูลกับ ClickHouse `26.8` Docs + ผลรันจริง | [docs-sources.md](docs-sources.md) |

---

## Course Structure & Module ↔ Lab Mapping

> **หมายเหตุเรื่องลำดับใน Day 2:** `M10` (Config) สอนก่อน `M11` เพื่อวัดผลการตั้ง Setting 3 ระดับใน **Lab 4**, และ **Lab 5** (MV Pipeline) วางไว้ใน Day 2 เพื่อเชื่อมต่อเนื้อหา `M07` กับการทำ Pipeline เต็มรูปแบบ ส่วน **Lab 7** เป็นการบ้านเสริมของ `M09`

### Day 1 — Foundations, Ingestion & Analytics (09:00–16:00 + Buffer 30 นาที)

| เวลา | Module | หัวข้อหลัก | เอกสารสอน | Lab |
|---|---|---|---|---|
| 09:00–09:45 | **M00** | Orientation, Columnar Mental Model, OLTP vs OLAP | [M00-orientation.md](teaching/day-1/M00-orientation.md) | L0 (`setup`) |
| 09:45–11:35 | **M01** | MergeTree Anatomy, Parts, Merges, Sparse Primary Index | [M01-mergetree.md](teaching/day-1/M01-mergetree.md) | [Lab 1](labs/01-anatomy/) |
| 11:35–13:40 | **M02** | Data Modeling: Types, `ORDER BY`, `PARTITION BY`, Codecs | [M02-data-modeling.md](teaching/day-1/M02-data-modeling.md) | [Lab 2](labs/02-modeling/) |
| 13:40–14:30 | **M03** | Ingestion: Batching, `async_insert`, Deduplication, Streaming | [M03-ingestion.md](teaching/day-1/M03-ingestion.md) | [Lab 3](labs/03-ingestion/) |
| 14:45–15:20 | **M04 + M05** | Analytical SQL, `EXPLAIN`, JOIN Semantics & Memory Risk | [M04](teaching/day-1/M04-sql-analytics.md) · [M05](teaching/day-1/M05-joins.md) | Exercise ในคลาส |
| 15:20–15:35 | **M06** | Mutations vs Lightweight `UPDATE`/`DELETE` vs `ReplacingMergeTree` | [M06-mutations.md](teaching/day-1/M06-mutations.md) | Live Demo |
| 15:35–16:00 | **M07** | Materialized Views (`-State`/`-Merge`, Pitfalls) | [M07-materialized-views.md](teaching/day-1/M07-materialized-views.md) | *(Lab 5 ใน Day 2)* |

### Day 2 — Distributed, Scaling & Production Ops (09:00–16:00 + Buffer 30 นาที)

| เวลา | Module | หัวข้อหลัก | เอกสารสอน | Lab / Assessment |
|---|---|---|---|---|
| 09:00–09:50 | **M08** | Sharding vs Replication, `Distributed`, Keeper, `ON CLUSTER` | [M08-sharding-replication.md](teaching/day-2/M08-sharding-replication.md) | — |
| 09:50–10:05 | **M10** | Configuration Layers & Precedence | [M10-configuration.md](teaching/day-2/M10-configuration.md) | *(วัดผลใน Lab 4)* |
| 10:20–11:15 | **M11** | Deploying a 2×2 Cluster + 3 Keepers & Failover | [M11-deploy-cluster.md](teaching/day-2/M11-deploy-cluster.md) | [Lab 4](labs/04-cluster/) |
| 11:15–11:45 | **M09** | Managing Data: TTL, Partitions, Native Backup/Restore | [M09-managing-data.md](teaching/day-2/M09-managing-data.md) | [Lab 7 (HW)](labs/07-ttl-backup/) |
| 11:45–12:45 | **Lab 5** | Real-Time MV Pipeline (`AggregatingMergeTree` + `-State`/`-Merge`) | [M07-materialized-views.md](teaching/day-1/M07-materialized-views.md) | [Lab 5](labs/05-mv-pipeline/) |
| 13:30–14:50 | **M12** | Operating, System Tables, Prometheus & Incident Playbook | [M12-operating.md](teaching/day-2/M12-operating.md) | [Lab 6 (4 เคส)](labs/06-incident-drill/) |
| 15:05–16:00 | **Closing** | Production Readiness, Rolling Upgrade, Quiz 10 ข้อ & Capstone | [M12-operating.md](teaching/day-2/M12-operating.md) | Quiz + Capstone |

---

## Prerequisites

- **Docker Engine + Docker Compose v2** (Mac/Windows: ตั้ง Docker Desktop RAM ≥ 8 GB, แนะนำ 16 GB)
- พื้นที่ดิสก์ว่าง ≥ 20 GB และพอร์ตว่าง `8123–8126`, `9000–9003`, `9363`, `19092`

## ClickHouse Web UI (ไม่ต้องลง DBeaver)

เมื่อสตาร์ท ClickHouse แล้ว สามารถเปิดรัน SQL ผ่าน Browser ได้ทันที:

- **Single-node (`up-1`):** `http://localhost:8123/play` (user `default`, password ว่าง)
- **Cluster 2×2 (`up-cluster`):**
  - `ch-s1-r1`: `http://localhost:8123/play`
  - `ch-s1-r2`: `http://localhost:8124/play`
  - `ch-s2-r1`: `http://localhost:8125/play`
  - `ch-s2-r2`: `http://localhost:8126/play`
- **Terminal (`clickhouse-client`):** ใช้สำหรับคำสั่ง `SET` ระดับ Session (Lab 4) และ `EXPLAIN`
  ```bash
  docker exec -it ch-single clickhouse-client
  ```

---

## Quick Start

> **วิธีใช้งาน Lab:** ผู้เรียนเปิดไฟล์ `labs/<lab>/starter.sql` ทำเองใน Web UI หรือ `clickhouse-client` ส่วนคำสั่ง `make lab1`..`lab5`, `lab7` ด้านล่างจะรัน **`solution.sql` + `checkpoint.sql`** เพื่อตรวจเฉลย/ทดสอบสภาพแวดล้อม (ยกเว้น `lab6` ที่รัน `starter.sql` เพื่อให้เริ่มสืบสวนเอง)

### macOS / Linux (`make`)

```bash
# 1. Start single-node ClickHouse & load ShopFlow dataset (Labs 0, 1, 2, 3, 5, 6, 7)
make up-1
make setup

# Run lab solutions & checkpoints (for verification / instructor demo)
make lab1    # MergeTree, parts & part explosion
make lab2    # Data modeling A/B benchmark
make lab3    # Batch, async_insert & deduplication
make lab5    # Materialized View real-time pipeline
make lab7    # TTL & native backup/restore

# Lab 6: Incident drill (Cases 1–3 on single-node)
make seed-incidents
make lab6

# Optional: Single-node + Redpanda (Kafka streaming demo)
make up-streaming

# Stop single-node before starting the cluster (ports 8123/9000)
make down-1

# 2. Start 2x2 Cluster + 3 Keepers (Lab 4 & Incident Case 4)
make up-cluster
make lab4
make seed-incidents-cluster

# Tear down cluster
make down-cluster
```

### Windows (CMD / PowerShell — ใช้ `run.bat` ไม่ต้องลง `make` หรือ `bash`)

```bat
REM 1. Start single-node & load ShopFlow dataset
run.bat up-1
run.bat setup

REM Run labs & incident drill
run.bat lab1
run.bat lab2
run.bat lab3
run.bat lab5
run.bat lab7
run.bat seed-incidents
run.bat lab6

REM Stop single-node before starting the cluster
run.bat down-1

REM 2. Start 2x2 Cluster + 3 Keepers (Lab 4 & Incident Case 4)
run.bat up-cluster
run.bat lab4
run.bat seed-incidents-cluster
run.bat down-cluster
```

*(ใน PowerShell ให้พิมพ์ `.\run.bat up-1`, `.\run.bat setup` ฯลฯ)*

---

## Slides (PowerPoint / Google Slides)

Pre-built editable `.pptx` decks (Clean Light theme, available in both **Thai** and **English** with Speaker Notes):

- **Thai (`slides/th/`):** `slides/th/day-1.pptx` (M00–M07), `slides/th/day-2.pptx` (M08–M12, Quiz & Capstone)
- **English (`slides/en/`):** `slides/en/day-1.pptx` (M00–M07), `slides/en/day-2.pptx` (M08–M12, Quiz & Capstone)

Rebuild slides after editing scripts under `slides/th/` or `slides/en/`:

```bash
# Thai decks
uv run --with python-pptx python slides/th/build_day1.py
uv run --with python-pptx python slides/th/build_day2.py

# English decks
uv run --with python-pptx python slides/en/build_day1.py
uv run --with python-pptx python slides/en/build_day2.py
```

---

## Repository Structure

- `course-outline.md` — Master 2-day course outline, pacing, cut list & trainer prep
- `teaching/day-1/` & `teaching/day-2/` — **Source of truth** คู่มือสอนภาษาไทยฉบับเต็ม (M00–M12), บทพูด, Diagram, Quiz 10 ข้อ & Capstone Rubric
- `slides/` — Editable `.pptx` decks (TH/EN) และสคริปต์ `python-pptx`
- `labs/01..07/` — Hands-on SQL labs (`starter.sql`, `solution.sql`, `checkpoint.sql`)
- `sql/00_setup.sql` — ShopFlow dataset generator (`dim_products` 50k, `dim_users` 1M, `gen_events` 10M)
- `incidents/` — Incident seeding script (`seed-incidents.sh`) สำหรับ Lab 6
- `compose/` — Docker Compose files (`single-node.yml`, `cluster-2x2.yml`) และ XML configs (`config/`)
- `Makefile` & `run.bat` — Cross-platform lab runner (macOS/Linux & Windows)
- `documents/instructor-deep-qa.md` — โพยตอบคำถามเชิงลึกสำหรับผู้สอน (12 คำถามระดับ Senior / Architect)
- `docs-sources.md` — ClickHouse `26.8` LTS docs verification & test log
