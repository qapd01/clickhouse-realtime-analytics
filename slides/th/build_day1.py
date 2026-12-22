"""Generate slides/th/day-1.pptx (M00–M07, Thai) using Clean Light theme."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from theme import (
    C_BLUE,
    C_GOLD,
    C_GREEN,
    C_RED,
    add_bullets_slide,
    add_code_slide,
    add_cover_slide,
    add_lab_slide,
    add_section_slide,
    add_table_slide,
    add_two_col_slide,
    new_presentation,
    save_presentation,
)


def build_day1(out_path: Path):
    prs = new_presentation()

    # 1. Cover
    add_cover_slide(
        prs,
        title="Real-Time Analytics with ClickHouse",
        subtitle="Day 1 · Foundations, Data Modeling, Ingestion & Analytics",
        meta="From Zero to Production (2-Day Hands-On Workshop)  |  ClickHouse 26.8 LTS  |  ShopFlow Dataset",
        notes=(
            "ยินดีต้อนรับเข้าสู่ Day 1 ครับ วันนี้เราจะปูพื้นฐานสถาปัตยกรรม MergeTree, การออกแบบตาราง, "
            "การนำเข้าข้อมูลแบบ Batch/Streaming, SQL Analytics, Joins, Mutations และ Materialized Views "
            "โดยใช้ชุดข้อมูล ShopFlow (ร้านค้าออนไลน์ + clickstream 10 ล้านแถว) เดียวกันตลอด 2 วัน"
        ),
    )

    # 2. Day 1 Agenda
    add_table_slide(
        prs,
        kicker="Day 1 Overview",
        title="แผนการเรียนรู้ Day 1 (09:00–16:00 + Buffer 30 นาที)",
        headers=["เวลา", "Module", "หัวข้อหลัก", "กิจกรรม"],
        rows=[
            ["09:00–09:45", "M00", "Orientation & Mental Model", "Baseline Quiz + L0 Setup"],
            ["09:45–11:35", "M01", "MergeTree, Parts & Sparse Index", "Live Demo + **Lab 1** (45m)"],
            ["11:35–13:40", "M02", "Data Modeling & Compression Codecs", "พักกลางวัน + **Lab 2** (40m)"],
            ["13:40–14:30", "M03", "Ingestion: Batch, async_insert & Dedupe", "**Lab 3** (25m)"],
            ["14:45–15:20", "M04–M05", "SQL Analytics & Joins / Dictionaries", "Live Demo + Exercise (15m)"],
            ["15:20–16:00", "M06–M07", "Mutations & Materialized Views", "Live Demo (MV เงียบ)"],
        ],
        col_widths=[1.8, 1.4, 5.1, 3.53],
        footnote="Dataset กลาง: `shopflow` (สร้างด้วย SQL ผ่าน `make setup` ใช้เวลา ~2 วินาที ไม่ต้องดาวน์โหลดไฟล์)",
        notes="อธิบายภาพรวมของวัน ย้ำว่า M01 (Parts & Merge) คือแกนหลักที่ทุกเรื่องใน 2 วันนี้จะอ้างอิงกลับไปเสมอ",
    )

    # ================= M00 =================
    add_section_slide(
        prs,
        module_code="M00",
        title="ClickHouse และ Real-Time Analytics",
        time_str="Day 1 · 09:00–09:45 (45 นาที)",
        objective="อธิบายได้ว่าทำไม **Columnar Storage** + **Vectorized Execution** ถึงเร็ว แยก **Freshness** ออกจาก **Latency** และเลือกงานที่เหมาะ/ไม่เหมาะกับ ClickHouse ได้",
        notes="เปิดด้วยคำถาม Hook: ทีม Product อยากเห็นยอดซื้อ 15 นาทีล่าสุดแยกตามช่องทาง ถามห้องว่า 'ข้อมูลมาช้า' กับ 'query ช้า' ต่างกันยังไง",
    )

    add_two_col_slide(
        prs,
        kicker="M00 · Mental Model",
        title="Real-Time Analytics = Freshness + Query Latency",
        left_title="Data Freshness (ความสดของข้อมูล)",
        left_items=[
            "เวลาตั้งแต่ Event เกิดขึ้นจนถึงตอนที่ **Query มองเห็นได้**",
            "ถ้า Dashboard โหลดใน 100 ms แต่ข้อมูลเก่า 10 นาที → ปัญหาอยู่ที่ท่อ **Ingestion**",
            "ClickHouse รองรับการเขียนต่อเนื่องระดับแสน–ล้านแถว/วินาทีโดยไม่บล็อกการอ่าน",
        ],
        right_title="Query Latency (ความเร็วการตอบ)",
        right_items=[
            "เวลาตั้งแต่กดรัน `SELECT` จนได้ผลลัพธ์กลับไปแสดงผล",
            "เป้าหมายของ Real-Time Analytics คือ **ต่ำกว่า 1 วินาที (Sub-second)**",
            "ทำได้ด้วย Columnar Storage + Compression + Sparse Index + SIMD",
        ],
        left_color=C_BLUE,
        right_color=C_GOLD,
        footer_note="💡 **ShopFlow Dataset:** `dim_products` (50k) · `dim_users` (1M) · `gen_events` (10M clickstream 30 วันย้อนหลัง)",
        notes="ย้ำสองคำนี้ให้ชัดก่อนเริ่ม L0 เพราะในงานจริงคนมักโทษ Database ช้าทั้งที่ปัญหาอยู่ที่ท่อ ETL/Kafka",
    )

    add_bullets_slide(
        prs,
        kicker="M00 · Why ClickHouse is Fast",
        title="4 เหตุผลหลักที่ ClickHouse วิเคราะห์ข้อมูลได้เร็วมาก",
        bullets=[
            "**Columnar Storage (Column Pruning):** อ่านเฉพาะ 2–3 คอลัมน์ที่ใช้จริง จากตารางที่มี 30+ คอลัมน์",
            "**High Compression Ratio:** ข้อมูลชนิดเดียวกันเรียงติดกัน บีบอัดด้วย `LZ4`/`ZSTD` ได้เล็กกว่า 5–10× ลด Disk I/O มหาศาล",
            "**3-Layer Pruning:** ตัดข้อมูลทิ้งตั้งแต่ระดับ Partition → Sparse Primary Index (Granule) → Min-Max/Skipping Index",
            "**Vectorized Execution (SIMD):** ประมวลผลทีละบล็อก (vector) ด้วยชุดคำสั่ง CPU แทนทีละแถวแบบ RDBMS เดิม",
        ],
        callout=("info", "ลองนึกภาพ", "หา `sum(amount)` จาก 100 ล้านแถว → Row store ต้องอ่านทุกคอลัมน์ทุกแถว แต่ ClickHouse อ่านแค่ไฟล์ `amount.bin` ที่บีบอัดแล้ว"),
        notes="วาดภาพ Row vs Column บนกระดานสั้นๆ แล้วเชื่อมเข้าสู่ Baseline Quiz 5 ข้อก่อนรัน L0",
    )

    add_two_col_slide(
        prs,
        kicker="M00 · Architecture Fit",
        title="เมื่อไหร่ควรใช้ — และเมื่อไหร่ “ไม่ควร” ใช้ ClickHouse",
        left_title="✅ เหมาะมาก (OLAP / Analytics)",
        left_items=[
            "Real-Time Dashboard & Product Analytics (DAU, Funnel, Retention)",
            "Observability: Logs, Metrics, Traces ปริมาณมหาศาล",
            "Clickstream, IoT Telemetry, Financial Tick Data",
            "งาน Append-heavy + Aggregate ข้อมูลหลายล้าน–พันล้านแถว",
        ],
        right_title="❌ ไม่เหมาะ (OLTP / Transactional)",
        right_items=[
            "ระบบตัดสต็อก / โอนเงิน ที่ต้องการ **ACID Multi-row Transaction**",
            "อัปเดตหรือลบข้อมูลทีละแถวถี่ๆ (`UPDATE ... WHERE id = 1`)",
            "Key-Value Point Lookup ที่มี Concurrency หลักหมื่น QPS",
            "แทนที่ PostgreSQL / MySQL สำหรับ Core Application DB",
        ],
        left_color=C_GREEN,
        right_color=C_RED,
        footer_note="🚀 **L0 First Contact:** รัน `make up-1 && make setup` แล้วเช็ก `dim_products` (50k), `dim_users` (1M), `gen_events` (10M)",
        notes="ย้ำว่า ClickHouse ถูกออกแบบมาอยู่ 'คู่กับ' PostgreSQL/MySQL ไม่ใช่มา 'แทนที่' ทั้งหมด",
    )

    # ================= M01 =================
    add_section_slide(
        prs,
        module_code="M01",
        title="MergeTree, Parts & Sparse Primary Index",
        time_str="Day 1 · 09:45–10:35 (บรรยาย) · 10:50–11:35 (Lab 1)",
        objective="อธิบายวงจร **INSERT → Immutable Part → Background Merge**, อ่าน `EXPLAIN indexes = 1` และคาดการณ์ผลของ **Part Explosion** ได้",
        notes="โมดูลนี้ห้ามตัดเด็ดขาด เพราะเรื่อง Part & Merge จะถูกใช้อธิบาย Mutations, TTL, Replication และ Incident Drill ใน Day 2",
    )

    add_bullets_slide(
        prs,
        kicker="M01 · Storage Anatomy",
        title="ลำดับชั้นบนดิสก์: Table → Partition → Part → Granule",
        bullets=[
            "**Partition (Logical):** แบ่งตาม `PARTITION BY` (เช่น รายเดือน) — **Part คนละ Partition ไม่มีวัน Merge รวมกัน**",
            "**Part (Physical, Immutable):** ทุก 1 `INSERT` สร้าง Part ใหม่ 1 ก้อน ข้อมูลข้างในเรียงตาม `ORDER BY` เสมอ",
            "**Wide vs Compact Part:** Part เล็กเก็บเป็น `Compact` (รวมไฟล์เดียว `.bin` + `.mrk3`), Part ใหญ่เก็บเป็น `Wide` (แยกไฟล์ต่อคอลัมน์ + `.mrk2`)",
            "**Granule (หน่วยการอ่านเล็กสุด):** ค่าเริ่มต้น `8,192` แถว หรือ `10 MiB` (`index_granularity_bytes` แบบ Adaptive)",
            "**Background Merge:** รวม Part เล็กหลายก้อนเป็น Part ใหญ่กว่าโดยไม่บล็อกการอ่าน (Snapshot Isolation)",
        ],
        callout=("warn", "ชื่อ Part บอกทุกอย่าง", "เช่น `202611_1_9_2` = Partition `202611` · Block `1..9` · Merge Level `2` (เพิ่ง insert คือ `0`)"),
        notes="ชี้ให้เห็นว่า 'Merge เป็น Background ไม่ใช่ Merge-on-Read' — เขียนเสร็จอ่านได้ทันที",
    )

    add_bullets_slide(
        prs,
        kicker="M01 · Sparse Primary Index",
        title="ทำไม Primary Index ของ ClickHouse ถึงเล็กและอยู่ใน RAM ได้หมด",
        bullets=[
            "**ไม่ใช่ B-Tree ต่อแถว** — แต่เก็บแค่ **1 ค่าต่อ 1 Granule** (ทุกๆ 8,192 แถว) ในไฟล์ `primary.idx`",
            "ตาราง 100 ล้านแถว → มีเพียง ~12,200 index marks (~ไม่กี่ร้อย KB ใน RAM)",
            "**Search Algorithm ใน `EXPLAIN indexes = 1`:** `binary search` (กรองคอลัมน์แรกของ `ORDER BY`) vs `generic exclusion search` (กรองคอลัมน์ถัดไป)",
            "**Mark Files (`.mrk2`/`.mrk3`):** บอกตำแหน่ง byte offset ของแต่ละ Granule ในไฟล์บีบอัด",
        ],
        callout=("tip", "กฎเหล็กเวลา Benchmark", "ClickHouse 25.3+ เปิด `use_query_condition_cache = 1` เป็นค่าเริ่มต้น — ให้ปิด (`= 0`) เสมอเวลาวัดผล `EXPLAIN`"),
        notes="ยกตัวอย่างสมุดหน้าเหลืองที่จดเฉพาะชื่อแรกของแต่ละหน้า (Granule) ทำให้ index เล็กมากแต่ต้องเรียงข้อมูลให้ตรง query",
    )

    add_bullets_slide(
        prs,
        kicker="M01 · Part Explosion",
        title="อันตรายของ Tiny Inserts: Too Many Parts",
        bullets=[
            "ยิง `INSERT` ทีละ 1 แถว 1,000 ครั้ง/วินาที = สร้าง 1,000 parts/วินาที → Background Merge รวมไม่ทัน",
            "**ค่า Threshold จริง (ClickHouse 26.8):** `parts_to_delay_insert = 1000` · `parts_to_throw_insert = 3000` ต่อ Partition",
            "**วิธีแก้ที่ถูกต้อง:** Batch ฝั่ง Client (`10,000–100,000` แถว/ครั้ง) หรือเปิด `async_insert = 1` + `wait_for_async_insert = 1`",
        ],
        callout=("warn", "ห้ามทำเด็ดขาด!", "อย่าแก้ `Too many parts` ด้วย `OPTIMIZE TABLE ... FINAL` เพราะจะยิ่งซ้ำเติม Disk I/O และคิว Merge"),
        notes="เน้นค่า default 3000 ต่อ partition (หลายบทความเก่ายังเขียน 300) และปูทางไป Lab 1 + Incident Drill Case 1",
    )

    add_lab_slide(
        prs,
        kicker="M01 · Hands-On Lab 1",
        title="Lab 1 — MergeTree Anatomy & Part Explosion",
        duration="45 นาที",
        command="make lab1   (labs/01-anatomy/starter.sql)",
        steps=[
            "**ทายผลก่อนรัน:** `events_tiny` (insert ทีละแถว 5 รอบขณะหยุด merge) vs `events_v1` (batch 1M แถว) จะมีกี่ part?",
            "สร้าง `shopflow.events_v1` และ `shopflow.events_tiny` (`ORDER BY event_time`)",
            "สั่ง `SYSTEM STOP MERGES shopflow.events_tiny` แล้วรัน `INSERT ... LIMIT 1` 5 รอบ (`async_insert = 0`)",
            "Batch insert 1,000,000 แถวจาก `shopflow.gen_events` เข้า `events_v1` แล้วเทียบใน `system.parts`",
            "เปิด `SYSTEM START MERGES` และรัน `EXPLAIN indexes = 1` (`use_query_condition_cache = 0`)",
        ],
        expected=[
            "`events_tiny` = **5 Compact parts** (`~9.83 KiB` สำหรับแค่ 5 แถว!)",
            "`events_v1` = **1 Wide part** (`~18.31 MiB` สำหรับ 1,000,000 แถว)",
            "หลัง `SYSTEM START MERGES` → `events_tiny` ยุบเหลือ **1 part** (`2.02 KiB`)",
            "`EXPLAIN` แสดง `binary search` และอ่านเพียง **5 / 123 granules**",
        ],
        notes="ให้ผู้เรียนทายผลก่อนรันทุกครั้ง จุดว้าวคือ 5 แถวใน 5 parts กิน 9.83 KiB แต่ยุบแล้วเหลือ 2.02 KiB เพราะ metadata ซ้ำซ้อน",
    )

    # ================= M02 =================
    add_section_slide(
        prs,
        module_code="M02",
        title="Data Modeling & Compression Codecs",
        time_str="Day 1 · 11:35–12:15 (บรรยาย) · 13:00–13:40 (Lab 2)",
        objective="ออกแบบ `ORDER BY`, `PARTITION BY`, ชนิดข้อมูล และ Compression Codec ให้ลดทั้งพื้นที่ดิสก์และ `read_rows` ได้จริง",
        notes="เชื่อมจาก M01: รู้แล้วว่า Sparse Index ทำงานยังไง ทีนี้มาดูว่าต้องออกแบบตารางยังไงให้ Index ทำงานคุ้มที่สุด",
    )

    add_bullets_slide(
        prs,
        kicker="M02 · ORDER BY vs PARTITION BY",
        title="กฎการออกแบบ ORDER BY และ PARTITION BY",
        bullets=[
            "**`ORDER BY` (Sorting Key) สำคัญที่สุด:** วางคอลัมน์ที่ `WHERE` บ่อยสุดไว้หน้า โดยเรียงจาก **Cardinality ต่ำ → สูง** (เช่น `(event_type, toDate(event_time), user_id)`)",
            "**`ORDER BY` ไม่ใช่ Unique Key:** มีแถวซ้ำได้ เรียงแยกกันในแต่ละ Part",
            "**`PARTITION BY` มีไว้จัดการ Lifecycle (DROP / TTL) ไม่ใช่เพื่อเร่งความเร็ว:** แนะนำรายเดือน `toYYYYMM(event_time)`",
            "**อย่า Over-partition:** เช่น `PARTITION BY user_id` จะสร้างเป็นหมื่น–แสน partition → ระเบิด `Too many parts` ทันที",
        ],
        callout=("tip", "สูตรจำง่าย", "Partition = กรรไกรตัดข้อมูลเก่า (10–100 partitions กำลังดี)  |  ORDER BY = ตัวเร่งความเร็ว Query หลัก"),
        notes="อธิบายเหตุผลที่วาง cardinality ต่ำก่อนสูง: คอลัมน์แรกกรองช่วงใหญ่ให้แคบ แล้วคอลัมน์ถัดไปช่วย binary search ต่อภายในช่วงนั้น",
    )

    add_two_col_slide(
        prs,
        kicker="M02 · Data Types & Codecs",
        title="เลือก Data Type & Codec ให้ประหยัด RAM และ Disk",
        left_title="Data Types ที่ต้องรู้",
        left_items=[
            "**`LowCardinality(String)`:** สำหรับค่าซ้ำเยอะ (< ~10k ค่า เช่น `country`, `event_type`, `device`) ลดขนาด + เร่ง GROUP BY",
            "**เลี่ยง `Nullable(T)` โดยไม่จำเป็น:** สร้างไฟล์ `.null.bin` แยก และใช้ใน `ORDER BY` ไม่ได้โดย default",
            "**`JSON` type (Production-ready ใน 25.3+):** เก็บ subcolumn แบบ columnar แท้ สำหรับ semi-structured data",
            "ใช้ขนาดตัวเลขพอดีตัว (`UInt32` แทน `UInt64`, `Decimal(10,2)` สำหรับเงิน)",
        ],
        right_title="Compression Codecs (26.8 LTS)",
        right_items=[
            "**Default (`LZ4`):** เร็วมาก เหมาะกับข้อมูลทั่วไป",
            "**`ZSTD(3)`:** บีบอัดดีกว่า LZ4 ชัดเจน (แลก CPU ตอนเขียนนิดหน่อย)",
            "**`DoubleDelta, ZSTD`:** เหมาะกับ `DateTime` / monotonic counter",
            "**`T64` / `ALP`:** `T64` สำหรับ integer ช่วงแคบ, `ALP` สำหรับ `Float` (time-series/metrics)",
        ],
        left_color=C_BLUE,
        right_color=C_GOLD,
        footer_note="💡 **Denormalization:** ใน ClickHouse นิยมวางคอลัมน์ที่ใช้บ่อยลงตาราง Fact เลย เพื่อลดการ JOIN ขนาดใหญ่",
        notes="ย้ำเรื่อง Nullable เป็น misconception ที่เจอบ่อยจากคนย้ายมาจาก Postgres/MySQL",
    )

    add_lab_slide(
        prs,
        kicker="M02 · Hands-On Lab 2",
        title="Lab 2 — Schema A/B Benchmark (`events_v1` vs `events_v2`)",
        duration="40 นาที",
        command="make lab2   (labs/02-modeling/starter.sql)",
        steps=[
            "สร้าง `events_v1` (Naive: `String`, `ORDER BY event_time`) และ `events_v2` (`LowCardinality`, `DoubleDelta+ZSTD`, `PARTITION BY toYYYYMM`, `ORDER BY (event_type, toDate(event_time), user_id)`)",
            "โหลดข้อมูล 2,000,000 แถวเท่ากันทั้ง 2 ตาราง",
            "รัน **Q1** (กรอง `event_type='purchase'` + 1 วัน) บนทั้ง `v1` และ `v2` โดยปิด cache (`use_query_condition_cache = 0`) + แปะ `log_comment`",
            "รัน **Q2** (`WHERE user_id = 12345`) บน `v2` เพื่อดูกรณีที่คอลัมน์ไม่ได้อยู่หน้าสุดของ `ORDER BY`",
            "เช็กขนาดใน `system.parts` และเทียบ `read_rows` ใน `system.query_log`",
        ],
        expected=[
            "ขนาดดิสก์: `v1` **36.61 MiB** → `v2` **24.42 MiB** (เล็กลง ~33%)",
            "Q1: `v1` อ่าน **90,112 แถว** (`1.35 MiB`) → `v2` อ่าน **15,194 แถว** (`186.49 KiB`, น้อยลง ~6×)",
            "`EXPLAIN` บน `v2` เห็นครบ 3 ชั้น: Min-Max → Partition → PrimaryKey (**3 / 229 granules**)",
            "Q2 อ่าน **1,000,576 แถว** (เพราะ `user_id` อยู่ตำแหน่งที่ 3 ของ `ORDER BY`)",
        ],
        notes="ตัวเลขจริงเหล่านี้เทสต์บน ClickHouse 26.8.49.6 แล้ว ใช้เทียบกับผลบนจอผู้เรียนได้ทันที",
    )

    # ================= M03 =================
    add_section_slide(
        prs,
        module_code="M03",
        title="Ingestion: Batch, async_insert & Dedupe",
        time_str="Day 1 · 13:40–14:05 (บรรยาย) · 14:05–14:30 (Lab 3)",
        objective="เลือกแนวทาง Ingestion ที่ไม่ทำให้ Part ระเบิด เข้าใจ **At-Least-Once** และจัดการข้อมูลซ้ำด้วย `ReplacingMergeTree` ได้",
        notes="ปูจากปัญหา Part Explosion ใน M01 มาสู่สถาปัตยกรรมท่อ Ingestion จริงใน Production",
    )

    add_bullets_slide(
        prs,
        kicker="M03 · Ingestion Patterns",
        title="รับข้อมูลเข้า ClickHouse อย่างไรให้เร็วและปลอดภัย",
        bullets=[
            "**Batch Insert (มาตรฐานทองคำ):** ส่งทีละ `10,000–100,000` แถว (~1 ครั้ง/วินาที/ตาราง) ด้วย format `Native`, `Parquet`, หรือ `JSONEachRow`",
            "**`async_insert = 1` + `wait_for_async_insert = 1`:** ให้ ClickHouse ช่วย buffer คำขอเล็กๆ จากหลาย client แล้ว flush เป็น part เดียว (ได้ทั้งเร็วและไม่หาย)",
            "**At-Least-Once & Deduplication:** การ retry ทำให้เกิดข้อมูลซ้ำได้ — `ReplicatedMergeTree` กันซ้ำระดับ block ด้วย `insert_deduplication_token`",
            "**Kafka Engine (ภาพรวม 5 นาที):** ใช้อ่าน stream + MV เขียนลงตารางปลายทาง — **ไม่ได้ Exactly-Once โดยตัวมันเอง** ต้องออกแบบปลายทางให้รองรับ idempotent/dedupe เสมอ",
        ],
        callout=("warn", "กับดักที่เจอบ่อย", "`ReplacingMergeTree` ทำ Dedupe แบบ **Eventual (ตอน Merge)** — ก่อน Merge ยังเห็นแถวซ้ำ ต้องอ่านด้วย `FINAL` หรือ `argMax()`"),
        notes=(
            "1) wait_for_async_insert = 1 สำคัญ: ถ้าเป็น 0 เซิร์ฟเวอร์ตอบ OK ก่อนลงดิสก์ เครื่องดับข้อมูลหาย\n"
            "2) insert_deduplication_token: ปกติ ReplicatedMergeTree เช็กซ้ำด้วย Hash เนื้อหา แต่ถ้าตอน Retry ลำดับแถวสลับหรือมีคอลัมน์ now()/synced_at ขยับ Hash จะไม่ตรงและเขียนซ้ำ → ใส่ token เอง เช่น 'dag_run_chunk01' จะกัน retry ซ้ำได้ชัวร์\n"
            "   ข้อควรระวัง: ห้ามใช้ token ซ้ำกับข้อมูลใหม่ (หายเงียบ), จำแค่ 100 blocks/7 วัน (กัน retry ระยะสั้น), Single-node MergeTree ปิดไว้เป็น default, และถ้าเป็น batch ใหม่ที่แก้ค่า order_id เดิมต้องส่งต่อให้ ReplacingMergeTree"
        ),
    )

    add_table_slide(
        prs,
        kicker="M03 · Deep Dive: async_insert",
        title="ทำไมต้องเปิด async_insert แล้วดันมา wait? (อุปมาแชร์รถตู้)",
        headers=["การตั้งค่า", "พฤติกรรมการทำงาน", "ข้อดี / ข้อเสีย", "เหมาะกับงานแบบไหน"],
        rows=[
            [
                "`async_insert = 0`\n(Sync ปกติ · แท็กซี่คนละคัน)",
                "1 `INSERT` สร้าง 1 Part ทันที",
                "ข้อมูลชัวร์ แต่ถ้ายิงถี่ๆ ทีละไม่กี่แถวจะเจอ `Too many parts`",
                "งาน Batch ใหญ่ๆ อยู่แล้ว (10,000–100,000 แถว/ครั้ง)",
            ],
            [
                "`async_insert = 1` +\n`wait = 1` (Safe Async · แชร์รถตู้ + รอถึงที่หมาย)",
                "พักรวมใน Buffer แล้ว Flush เป็น Part เดียว + Client รอจนลง Disk",
                "ไม่พังเรื่อง Parts และข้อมูลไม่หาย (Error รู้ตัวและ Retry ได้) แลกกับรอเพิ่มนิดหน่อยตาม Timeout",
                "ยิงถี่ๆ ทีละน้อยจากหลาย Service โดยข้อมูลหายไม่ได้",
            ],
            [
                "`async_insert = 1` +\n`wait = 0` (Fire & Forget · ขึ้นรถตู้แล้วเดินหนี)",
                "โยนเข้า Buffer ปุ๊บ ตอบ OK ทันที ไม่รอ Flush",
                "เร็วสุด Latency ต่ำสุด แต่ถ้า Server ดับหรือ Data ผิด Format ข้อมูลหายเงียบ",
                "Log, Telemetry, Metrics ที่ยอมรับการตกหล่นได้บ้าง",
            ],
        ],
        col_widths=[2.6, 2.7, 3.63, 2.9],
        footnote="🚐 **จำง่ายๆ:** `async_insert = 1` = จับ Client 100 คนขึ้นรถตู้คันเดียวกันออกเป็น Part เดียว · `wait_for_async_insert = 1` = รอจนรถตู้ส่งของลง Disk เรียบร้อยค่อยตอบ OK",
        notes="ใช้ภาพ 'แชร์รถตู้ vs แท็กซี่คนละคัน': 100 client เรียกแท็กซี่คนละคัน = 100 Parts ถนนติด (Too many parts) แต่พอแชร์รถตู้ (`async_insert = 1`) + รอจนถึงที่หมาย (`wait_for_async_insert = 1`) ก็ออกเป็น Part เดียวโดยที่ข้อมูลไม่หายและมี Backpressure",
    )

    add_lab_slide(
        prs,
        kicker="M03 · Hands-On Lab 3",
        title="Lab 3 — Batch, `async_insert` & Deduplication",
        duration="25 นาที",
        command="make lab3   (labs/03-ingestion/starter.sql)",
        steps=[
            "สร้างตาราง `shopflow.orders` ด้วย `ENGINE = ReplacingMergeTree(version) ORDER BY order_id`",
            "Batch insert คำสั่งซื้อ 50,000 แถว (`status = 'paid', version = 1`) จาก `shopflow.gen_events`",
            "ทดสอบยิง 2 แถวด้วย `SETTINGS async_insert = 1, wait_for_async_insert = 1`",
            "จำลองการส่งซ้ำ/อัปเดตสถานะเป็น `'refunded', version = 2` (`WHERE user_id % 20 = 1`)",
            "เทียบผล query แบบปกติ vs `FINAL` vs `argMax(status, version)`",
        ],
        expected=[
            "ก่อน dedupe (`without_final`): **52,532 แถว** (`paid 50,002` + `refunded 2,530`)",
            "หลัง dedupe (`FINAL` และ `argMax`): **50,002 แถว** (`paid 47,472` + `refunded 2,530`) ตรงกันเป๊ะ",
            "อธิบายได้ว่าทำไม `argMax` มักคุมต้นทุนได้ดีกว่า `FINAL` บนตารางใหญ่มาก",
        ],
        notes="ชี้ให้ดูว่าตอนใช้ UNION ALL + ORDER BY ใน ClickHouse ต้องครอบ subquery ไม่งั้น ORDER BY จะไปจับกับ SELECT ตัวล่าง",
    )

    # ================= M04 & M05 =================
    add_section_slide(
        prs,
        module_code="M04–M05",
        title="SQL for Analytics, Joins & Dictionaries",
        time_str="Day 1 · 14:45–15:20 (บรรยาย 20 นาที + Exercise 15 นาที)",
        objective="ใช้ฟังก์ชันวิเคราะห์เฉพาะทางของ ClickHouse, เข้าใจต้นทุน **Hash Join / `join_use_nulls`** และเลือก Join vs Denormalize vs Dictionary ได้",
        notes="บล็อกนี้รวม M04 + M05 เข้าด้วยกัน 35 นาที เน้นของที่ได้ใช้จริงและ gotcha ที่คนย้ายจาก RDBMS พลาดบ่อยที่สุด",
    )

    add_code_slide(
        prs,
        kicker="M04 · ClickHouse SQL Idioms",
        title="ฟังก์ชันวิเคราะห์ที่ทำให้ ClickHouse เหนือกว่า SQL ทั่วไป",
        subtitle="ตัวอย่างบน `shopflow.events_v2` — เร็ว ประหยัด RAM และเขียนสั้นกว่ามาก",
        code="""
-- 1) DAU: เทียบแม่นยำ (uniqExact) vs ประมาณการเร็วและกิน RAM น้อยกว่ามาก (uniq / HLL)
SELECT toDate(event_time) AS d, uniqExact(user_id) AS dau_exact, uniq(user_id) AS dau_approx
FROM shopflow.events_v2 GROUP BY d ORDER BY d;

-- 2) Funnel: page_view -> add_to_cart -> purchase ภายใน 7 วัน (604,800 วินาที)
SELECT level, count() AS users FROM (
    SELECT user_id,
           windowFunnel(604800)(event_time, event_type='page_view', event_type='add_to_cart', event_type='purchase') AS level
    FROM shopflow.events_v2 GROUP BY user_id
) GROUP BY level ORDER BY level;

-- 3) Aggregate Combinator (-If) + Percentile (quantilesIf) + Top-K
SELECT country, countIf(event_type = 'purchase') AS orders,
       quantilesIf(0.5, 0.95)(amount, event_type = 'purchase') AS p50_p95,
       topK(5)(product_id) AS hot_items
FROM shopflow.events_v2 GROUP BY country;""",
        takeaway="💡 **ตรวจสอบต้นทุนทุกครั้ง:** ใช้ `EXPLAIN indexes = 1` และเช็ก `read_rows` / `memory_usage` ใน `system.query_log`",
        notes="เน้นให้เห็นว่า `uniq()` ใช้ HyperLogLog คลาดเคลื่อน ~1-2% แต่ประหยัด RAM และเร็วกว่า `uniqExact()` มากสำหรับ Dashboard",
    )

    add_two_col_slide(
        prs,
        kicker="M04 · Before vs After",
        title="Standard SQL (RDBMS) vs ClickHouse Idioms — ต่างกันแค่ไหน?",
        left_title="🐢 Standard SQL (Postgres / MySQL)",
        left_items=[
            "**Q1 (DAU):** `COUNT(DISTINCT user_id)` — เก็บ Hash Set เต็มใน RAM โตเป็นเส้นตรงจนเสี่ยง OOM บนข้อมูล 50M+ users",
            "**Q2 (Funnel 7 วัน):** ต้องเขียน 3 CTEs + 2 Range Self-JOIN (~35 บรรทัด, สแกนตาราง 3 รอบ) และต้องคอยดัก `NULL` / `toDateTime(0)` เอง",
            "**Q3 (Stats + Top-5):** `SUM(CASE WHEN ...)` ยาวเหยียด + `PERCENTILE_CONT` (ต้อง sort) + แยก Subquery หา Top-5 สินค้ามา JOIN กลับ",
        ],
        right_title="⚡ ClickHouse Idioms",
        right_items=[
            "**Q1 (DAU):** `uniq(user_id)` กิน RAM คงที่หลักสิบ KB — แยกยิงเทียบกับ `uniqExact` แล้วเช็ก `memory_usage` ใน `system.query_log`",
            "**Q2 (Funnel 7 วัน):** `windowFunnel(604800)(...)` แค่ **6 บรรทัด สแกนรอบเดียว** ไม่มี JOIN เพิ่มด่านที่ 4 แค่เติม 1 เงื่อนไข",
            "**Q3 (Stats + Top-5):** `countIf` + `quantilesIf` + `topK(5)` **จบในสแกนเดียว** ไม่ต้องเขียน `CASE WHEN` หรือ Subquery ซ้อน",
        ],
        footer_note="📌 โค้ดเทียบเต็มทั้ง 3 คู่ (Q1 Benchmark RAM, Q2 Self-JOIN 35 บรรทัด, Q3 CASE WHEN) อยู่ใน `teaching/day-1/M04-sql-analytics.md`",
        notes="ใช้สไลด์นี้สรุปให้เห็นคุณค่าทันที: ไม่ใช่แค่เขียนสั้นลง แต่ลดจำนวนรอบสแกนตารางและลด RAM ลงมหาศาล (Q1 บน 2M แถวก็เห็น RAM ต่าง ~42% แล้ว: 41.68 MiB vs 29.37 MiB)",
    )

    add_two_col_slide(
        prs,
        kicker="M05 · Joins & Enrichment",
        title="JOIN ใน ClickHouse ต่างจาก PostgreSQL / MySQL อย่างไร",
        left_title="กติกา & กับดักของ JOIN",
        left_items=[
            "**Hash Join:** โหลดฝั่ง Build (ขวา) เข้า RAM → ควรวางตารางเล็กไว้ขวาเสมอ *(ใน `26.8` มี `query_plan_join_swap_table = 'auto'` ช่วยสลับให้อัตโนมัติ แต่จะพลาดได้เมื่อเป็น Subquery/CTE)*",
            "**`join_use_nulls = 0` (Live Demo #4):** `LEFT JOIN` ที่ไม่เจอคู่จะได้ `0` หรือ `''` ไม่ใช่ `NULL`!",
            "**ใหญ่ทั้ง 2 ฝั่ง (Fact × Fact):** สลับข้างไหนก็เกิน RAM → ใช้ `join_algorithm = 'grace_hash'` หรือ `'partial_merge'` (spill ลงดิสก์)",
            "**Distributed Table:** ต้องใช้ `GLOBAL JOIN` เพื่อลดการส่งตารางซ้ำข้ามทุก shard",
        ],
        right_title="ทางเลือกที่เร็วกว่า JOIN",
        right_items=[
            "**1) Denormalize (อันดับ 1):** ฝัง `category` / `country` ลงตาราง Fact ตั้งแต่ตอน ingest",
            "**2) Dictionaries (3 นาที):** แคชตาราง Dimension (`dim_products`) ใน RAM แล้วเรียก `dictGet()` เร็วกว่า JOIN หลายเท่า",
            "**3) `ASOF JOIN`:** สำหรับจับคู่ timestamp ใกล้เคียงสุดในงาน Time-series / Finance",
        ],
        left_color=C_RED,
        right_color=C_GREEN,
        footer_note="🎯 **Exercise (15 นาที):** รัน `EXPLAIN` ดู auto-swap ของ `dim_products JOIN events_v2` และทดสอบ `SETTINGS join_use_nulls = 1`",
        notes="1) ย้ำความต่างใน 26.8: query_plan_join_swap_table='auto' ช่วยสลับตารางเล็กไปขวาให้แล้ว (เช็กได้ด้วย EXPLAIN) แต่ Subquery/CTE หรือ Fact×Fact ยัง OOM ได้\n2) รัน Live Demo #4 ให้เห็นกับตาว่า LEFT JOIN คืนค่า 0 ไม่ใช่ NULL — จุดนี้ทำรายงานการเงินเพี้ยนมานักต่อนักแล้ว",
    )

    # ================= M06 =================
    add_section_slide(
        prs,
        module_code="M06",
        title="Mutations & Upsert Alternatives",
        time_str="Day 1 · 15:20–15:35 (15 นาที · Live Demo)",
        objective="แยกต้นทุนระหว่าง **Heavy Mutation**, **Lightweight DELETE/UPDATE** และ **Append-Only Engine** ได้อย่างถูกต้อง",
        notes="15 นาทีสั้นๆ แต่สำคัญมากสำหรับคนที่ติดนิสัย UPDATE/DELETE จาก RDBMS",
    )

    add_table_slide(
        prs,
        kicker="M06 · Comparison (ClickHouse 26.8 LTS)",
        title="4 วิธีแก้ไข/ลบข้อมูลใน ClickHouse — เลือกใช้อะไรเมื่อไหร่?",
        headers=["วิธี", "กลไกเบื้องหลัง", "ข้อควรระวัง / ต้นทุน", "เหมาะกับงาน"],
        rows=[
            ["`ALTER TABLE ... UPDATE/DELETE`", "Heavy Mutation (Async) เขียน Part ใหม่ทั้งก้อน", "แพงมาก I/O สูง, ตอบ OK ทันทีแต่ยังไม่เสร็จ (เช็ก `system.mutations`)", "แก้ข้อมูลนานๆ ครั้ง (backfill/GDPR)"],
            ["`DELETE FROM ...` (Lightweight)", "เขียน mask `_row_exists = 0`", "ยังนับเป็น mutation, พื้นที่คืนจริงตอน background merge", "ลบข้อมูลเฉพาะจุดเป็นครั้งคราว"],
            ["`UPDATE ... SET` (Patch Parts)", "เขียน Patch Part เฉพาะแถวที่แก้ (เห็นผลทันที)", "คุ้มเฉพาะแก้ ≤ ~10%, นับรวม part limit, ปิด Skip Index/Projection ระหว่างค้าง merge", "แก้แถวจำนวนน้อยที่ไม่ถี่"],
            ["`ReplacingMergeTree` / `CoalescingMergeTree`", "Append-only Insert version ใหม่", "Dedupe ตอน merge (ต้อง `FINAL` หรือ `argMax`)", "Upsert ต่อเนื่องระดับ Production"],
        ],
        col_widths=[2.5, 2.9, 3.63, 2.8],
        footnote="🔥 **Live Demo #5:** รัน `ALTER TABLE shopflow.orders DELETE ...` แล้วเช็ก `system.mutations.is_done` เทียบกับการลบทั้ง Partition (`DROP PARTITION`)",
        notes="ย้ำเรื่อง Lightweight UPDATE (Patch Parts) ใน 26.8: แม้จะเร็วกว่า Heavy Mutation แต่ก็ยังไม่ใช่ OLTP ไม่เหมาะกับการอัปเดตถี่ระดับพันครั้ง/วินาที",
    )

    # ================= M07 =================
    add_section_slide(
        prs,
        module_code="M07",
        title="Materialized Views & Real-Time Rollups",
        time_str="Day 1 · 15:35–16:00 (25 นาที) · Lab 5 ทำต่อเช้า Day 2",
        objective="ออกแบบ **Incremental Materialized View** ด้วย `AggregatingMergeTree` (`-State`/`-Merge`) และหลีกเลี่ยงกับดัก **MV เงียบ** ได้",
        notes="ปิดท้าย Day 1 ด้วยหนึ่งในอาวุธที่ทรงพลังที่สุดของ ClickHouse สำหรับ Sub-second Dashboard",
    )

    add_bullets_slide(
        prs,
        kicker="M07 · How MV Works",
        title="Materialized View ใน ClickHouse คือ “Insert Trigger” ไม่ใช่ Cache!",
        bullets=[
            "**ทำงานเฉพาะตอน `INSERT` เข้า Source Table:** คำนวณเฉพาะบล็อกใหม่ที่เพิ่งไหลเข้า แล้วเขียนผลย่อยลง Target Table",
            "**ไม่ Backfill ข้อมูลเก่าให้อัตโนมัติ:** ข้อมูลที่มีอยู่ก่อนสร้าง MV จะไม่ถูกคำนวณ (ห้ามใช้ `POPULATE` ใน Prod เพราะมี race condition)",
            "**ไม่รับรู้ `UPDATE` / `DELETE` / `DROP PARTITION` บน Source Table**",
            "**Live Demo #6 (“MV เงียบ”):** ถ้ามีอีกท่อแอบเขียนข้อมูลลง Target หรือตารางอื่นโดยไม่ผ่าน Source → MV จะไม่ทำงานเลย!",
        ],
        callout=("info", "การอ่านต้องใช้ `-Merge` เสมอ", "Target Table (`AggregatingMergeTree`) เก็บ intermediate state (`uniqState`) → ตอนอ่านต้องรวมด้วย `uniqMerge()`"),
        notes="เน้นคำว่า 'Insert Trigger' ซ้ำ 2 รอบ เพราะ 90% ของคนที่มาจาก Postgres/Oracle จะเข้าใจผิดว่า MV คือ view ที่ refresh เองได้",
    )

    add_code_slide(
        prs,
        kicker="M07 · Pattern Preview (Lab 5 ใน Day 2)",
        title="โครงสร้าง MV + AggregatingMergeTree ที่ใช้จริงใน Production",
        subtitle="จับคู่ `SimpleAggregateFunction` (sum/count) + `AggregateFunction` (`uniqState`/`uniqMerge`)",
        code="""
-- Target Table: เก็บสรุปรายชั่วโมง (สังเกต Decimal(38, 2) ตาม return type ของ sum(Decimal))
CREATE TABLE shopflow.hourly_revenue (
    hour_bucket  DateTime,
    country      LowCardinality(String),
    event_count  SimpleAggregateFunction(sum, UInt64),
    unique_users AggregateFunction(uniq, UInt32),
    revenue      SimpleAggregateFunction(sum, Decimal(38, 2))
) ENGINE = AggregatingMergeTree ORDER BY (country, hour_bucket);

-- Incremental MV (ไม่ใช้ POPULATE — Backfill แยกทีหลังอย่างปลอดภัย)
CREATE MATERIALIZED VIEW shopflow.mv_hourly_revenue TO shopflow.hourly_revenue AS
SELECT toStartOfHour(event_time) AS hour_bucket, country,
       count() AS event_count, uniqState(user_id) AS unique_users,
       sum(toDecimal64(amount, 2)) AS revenue
FROM shopflow.mv_raw_events WHERE event_type = 'purchase'
GROUP BY hour_bucket, country;""",
        takeaway="✅ **Day 1 Wrap-up:** พรุ่งนี้ Day 2 เราจะขึ้น **Cluster 2×2 + Keeper 3 โหนด**, ลงมือทำ **Lab 5 (MV Pipeline)** และ **Incident Drill 4 เคส**!",
        notes=(
            "1) ชี้จุด Decimal(38, 2): sum(Decimal(10,2)) ขยายเป็น Decimal128 (38,2) อัตโนมัติเพื่อกัน Overflow — ถ้าใส่ Decimal(18, 2) จะเจอ Code 36 BAD_ARGUMENTS ทันที\n"
            "2) ทริคตอนสร้าง Target Table ไม่ต้องเดา Type เอง: รัน SELECT toTypeName(sum(amount)), toTypeName(count()), toTypeName(uniqState(user_id)) FROM shopflow.events_v2 LIMIT 1 แล้วก๊อป Type ไปใส่ CREATE TABLE ได้เลย!"
        ),
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    save_presentation(prs, out_path)
    print(f"Saved {out_path} ({len(prs.slides)} slides)")


if __name__ == "__main__":
    build_day1(Path(__file__).parent / "day-1.pptx")
