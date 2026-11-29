# Real-Time Analytics with ClickHouse (2-Day Workshop)

Hands-on workshop materials, ShopFlow SQL dataset, Docker labs, teaching guides, and slides for **Real-Time Analytics with ClickHouse — From Zero to Production** (ClickHouse `26.8` LTS).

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

## Quick Start

### macOS / Linux (`make`)

```bash
# 1. Start single-node ClickHouse & load ShopFlow dataset (Labs 0, 1, 2, 3, 5, 6, 7)
make up-1
make setup

# Run lab solutions & checkpoints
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

## Slides (PowerPoint / Google Slides)

Pre-built editable `.pptx` decks (Clean Light theme, available in both **Thai** and **English**):

- **Thai (`slides/th/`):**
  - `slides/th/day-1.pptx` — Day 1 (M00–M07, 26 slides + Thai Speaker Notes)
  - `slides/th/day-2.pptx` — Day 2 (M08–M12, Quiz & Capstone, 20 slides + Thai Speaker Notes)
- **English (`slides/en/`):**
  - `slides/en/day-1.pptx` — Day 1 (M00–M07, 26 slides + English Speaker Notes)
  - `slides/en/day-2.pptx` — Day 2 (M08–M12, Quiz & Capstone, 20 slides + English Speaker Notes)

Rebuild slides after editing scripts under `slides/th/` or `slides/en/`:

```bash
# Thai decks
uv run --with python-pptx python slides/th/build_day1.py
uv run --with python-pptx python slides/th/build_day2.py

# English decks
uv run --with python-pptx python slides/en/build_day1.py
uv run --with python-pptx python slides/en/build_day2.py
```

## Repository Structure

- `Makefile` & `run.bat` — Cross-platform lab runner (macOS/Linux & Windows)
- `compose/` — Docker Compose files (`single-node.yml`, `cluster-2x2.yml`) and XML configs (`config/`)
- `sql/00_setup.sql` — ShopFlow dataset generator (`dim_products` 50k, `dim_users` 1M, `gen_events` 10M)
- `labs/01..07/` — Hands-on SQL labs (`starter.sql`, `solution.sql`, `checkpoint.sql`)
- `incidents/` — Incident seeding script (`seed-incidents.sh`) for Lab 6
- `teaching/day-1/` & `teaching/day-2/` — Full Thai teaching guides, scripts, diagrams, Quiz 10 ข้อ & Capstone rubric (M00–M12)
- `slides/` — Editable `.pptx` decks and `python-pptx` build scripts
- `modules/` — Module outlines and objectives (M00–M12)
- `course-outline.md` — Master 2-day course outline, pacing & cut list
- `docs-sources.md` — ClickHouse `26.8` LTS docs verification & test log
