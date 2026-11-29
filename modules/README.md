# Modules — Real-Time Analytics with ClickHouse

หนึ่งไฟล์ต่อหนึ่ง module ใช้เป็น teaching note สำหรับเตรียมสไลด์และ lab

## Day 1 — Foundations, Ingestion & Analytics (345 นาทีสอนจริง + buffer 16:00–16:30)

| Module | ไฟล์ | เวลา | หัวข้อ |
|---|---|---|---|
| M0 | [M00-orientation.md](M00-orientation.md) | 45 นาที | Orientation & mental model + L0 |
| M1 | [M01-architecture.md](M01-architecture.md) | 50 + 45 | Architecture: part / merge / sparse index (Lab 1) |
| M2 | [M02-data-modeling.md](M02-data-modeling.md) | 40 + 40 | Data modeling for analytics (Lab 2) |
| M3 | [M03-ingestion.md](M03-ingestion.md) | 25 + 25 | Ingestion: batch, async_insert, dedupe (Lab 3 สั้น) |
| M4 + M5 | [M04-sql-analytics.md](M04-sql-analytics.md) / [M05-joins.md](M05-joins.md) | 20 + 15 | SQL for analytics + Joins & exercise |
| M6 | [M06-mutations.md](M06-mutations.md) | 15 | Mutations: live demo |
| M7 | [M07-materialized-views.md](M07-materialized-views.md) | 25 + 60 | Views & MV (Lab 5 อยู่ Day 2) |

## Day 2 — Distributed, Scaling & Production Ops (345 นาทีสอนจริง + buffer 16:00–16:30)

| Module | ไฟล์ | เวลา | หัวข้อ |
|---|---|---|---|
| M8 | [M08-sharding-replication.md](M08-sharding-replication.md) | 40 | Sharding & replication |
| M10 | [M10-configuration.md](M10-configuration.md) | 15 | Config layers & precedence *(วัดผลใน Lab 4)* |
| M11 | [M11-deploy-cluster.md](M11-deploy-cluster.md) | 55 | Deploying a cluster (Lab 4) |
| M9 | [M09-managing-data.md](M09-managing-data.md) | 30 | Managing data: TTL, partition, backup |
| M12 | [M12-operating.md](M12-operating.md) | 35 + 45 + 55 | Operating (Lab 6) + Production readiness + Quiz/Q&A |

## โครงไฟล์แต่ละ module

- Session / เวลา / รูปแบบ
- Objective (วัดผลได้)
- Prerequisite
- เนื้อหา (หัวข้อ + รายละเอียด)
- Lab / Demo
- Misconceptions
- Checkpoint
- สื่อที่ต้องเตรียม
- ถ้าเวลาขาด

## ลำดับที่ต้องรักษา

M1 → ทุกเรื่อง (part เป็น mental model กลาง)
M2 → M3 (เลือก engine/dedupe ต้องเข้าใจ key ก่อน)
M2 + M4 → M7 (MV = query + target table)
M8 + M10 → M11 → M12

## อ้างอิง

- [Course outline](../course-outline.md) — แผนรวม 2 วัน, cut list, assessment, trainer prep
- [Docs verification](../docs-sources.md) — ข้อไหนยืนยันกับ clickhouse.com/docs แล้ว ข้อไหนยัง
