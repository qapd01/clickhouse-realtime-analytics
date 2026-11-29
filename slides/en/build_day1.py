"""Generate slides/en/day-1.pptx (M00–M07, English) using Clean Light theme."""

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


def _add_en_lab_slide(*args, **kwargs):
    return add_lab_slide(
        *args,
        steps_heading="Hands-On Steps",
        expected_heading="Expected Output & Checkpoint",
        **kwargs,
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
            "Welcome to Day 1. Today we build a solid production mental model of ClickHouse: "
            "MergeTree architecture, table design, batch & streaming ingestion, analytical SQL, "
            "joins, mutations, and Materialized Views—all using the unified ShopFlow e-commerce "
            "dataset (10M clickstream events) across both days."
        ),
    )

    # 2. Day 1 Agenda
    add_table_slide(
        prs,
        kicker="Day 1 Overview",
        title="Day 1 Schedule (09:00–16:00 + 30m Buffer)",
        headers=["Time", "Module", "Core Topics", "Activity"],
        rows=[
            ["09:00–09:45", "M00", "Orientation & Mental Model", "Baseline Quiz + L0 Setup"],
            ["09:45–11:35", "M01", "MergeTree, Parts & Sparse Index", "Live Demo + **Lab 1** (45m)"],
            ["11:35–13:40", "M02", "Data Modeling & Compression Codecs", "Lunch + **Lab 2** (40m)"],
            ["13:40–14:30", "M03", "Ingestion: Batch, async_insert & Dedupe", "**Lab 3** (25m)"],
            ["14:45–15:20", "M04–M05", "SQL Analytics & Joins / Dictionaries", "Live Demo + Exercise (15m)"],
            ["15:20–16:00", "M06–M07", "Mutations & Materialized Views", "Live Demo (Silent MV)"],
        ],
        col_widths=[1.8, 1.4, 5.1, 3.53],
        footnote="Shared Dataset: `shopflow` (generated via SQL with `make setup` in ~2 seconds — no large file downloads required)",
        notes="Walk through the Day 1 roadmap. Emphasize that M01 (Parts & Merge) is the foundation we will refer back to throughout all two days.",
    )

    # ================= M00 =================
    add_section_slide(
        prs,
        module_code="M00",
        title="ClickHouse & Real-Time Analytics",
        time_str="Day 1 · 09:00–09:45 (45 min)",
        objective="Explain why **Columnar Storage** + **Vectorized Execution** are fast, separate **Freshness** from **Latency**, and identify right-fit vs. wrong-fit workloads for ClickHouse.",
        notes="Open with the hook: Product wants purchase totals for the last 15 minutes by channel. Ask the room how 'stale data' differs from a 'slow query'.",
    )

    add_two_col_slide(
        prs,
        kicker="M00 · Mental Model",
        title="Real-Time Analytics = Freshness + Query Latency",
        left_title="Data Freshness",
        left_items=[
            "Time elapsed from when an event occurs until it is **visible to queries**",
            "If a dashboard loads in 100 ms but data is 10 minutes stale → the bottleneck is the **Ingestion pipeline**",
            "ClickHouse sustains hundreds of thousands to millions of rows/sec of continuous writes without blocking reads",
        ],
        right_title="Query Latency",
        right_items=[
            "Time elapsed from executing `SELECT` until results return to the client",
            "Real-time analytics target: **sub-second (< 1s) response times**",
            "Achieved via Columnar Storage + Compression + Sparse Index + SIMD",
        ],
        left_color=C_BLUE,
        right_color=C_GOLD,
        footer_note="💡 **ShopFlow Dataset:** `dim_products` (50k) · `dim_users` (1M) · `gen_events` (10M clickstream events over 30 days)",
        notes="Clarify both concepts before Lab 0. In production, teams often blame the database for slowness when the real lag is in ETL or Kafka consumers.",
    )

    add_bullets_slide(
        prs,
        kicker="M00 · Why ClickHouse is Fast",
        title="4 Core Reasons ClickHouse Excels at Analytics",
        bullets=[
            "**Columnar Storage (Column Pruning):** Reads only the 2–3 columns referenced by a query out of a 30+ column table",
            "**High Compression Ratio:** Homogeneous values stored contiguously compress 5–10× with `LZ4`/`ZSTD`, slashing Disk I/O",
            "**3-Layer Pruning:** Eliminates data early via Partition Pruning → Sparse Primary Index (Granule) → Min-Max / Skipping Indexes",
            "**Vectorized Execution (SIMD):** Processes data in columnar blocks (vectors) using CPU SIMD instructions instead of row-by-row",
        ],
        callout=("info", "Mental Picture", "Computing `sum(amount)` over 100M rows → a row store scans every column of every row; ClickHouse reads only the compressed `amount.bin` file."),
        notes="Sketch Row vs. Column layout on the whiteboard briefly, then run the 5-question baseline quiz before L0.",
    )

    add_two_col_slide(
        prs,
        kicker="M00 · Architecture Fit",
        title="When to Use — and When NOT to Use — ClickHouse",
        left_title="✅ Ideal Fit (OLAP / Analytics)",
        left_items=[
            "Real-time dashboards & product analytics (DAU, Funnels, Retention)",
            "Observability at scale: Logs, Metrics, and Distributed Traces",
            "Clickstream, IoT telemetry, and financial tick data",
            "Append-heavy ingestion + aggregations across millions to billions of rows",
        ],
        right_title="❌ Poor Fit (OLTP / Transactional)",
        right_items=[
            "Inventory deduction or payments requiring **ACID multi-row transactions**",
            "Frequent single-row updates or deletes (`UPDATE ... WHERE id = 1`)",
            "High-concurrency key-value point lookups at tens of thousands of QPS",
            "Drop-in replacement for PostgreSQL / MySQL as a core application DB",
        ],
        left_color=C_GREEN,
        right_color=C_RED,
        footer_note="🚀 **L0 First Contact:** Run `make up-1 && make setup`, then verify `dim_products` (50k), `dim_users` (1M), and `gen_events` (10M)",
        notes="Stress that ClickHouse is designed to sit *alongside* PostgreSQL/MySQL, not replace your transactional database.",
    )

    # ================= M01 =================
    add_section_slide(
        prs,
        module_code="M01",
        title="MergeTree, Parts & Sparse Primary Index",
        time_str="Day 1 · 09:45–10:35 (Lecture) · 10:50–11:35 (Lab 1)",
        objective="Trace the **INSERT → Immutable Part → Background Merge** lifecycle, interpret `EXPLAIN indexes = 1`, and predict the impact of **Part Explosion**.",
        notes="Never cut this module. Parts and background merges underpin Mutations, TTL, Replication, and the Day 2 Incident Drill.",
    )

    add_bullets_slide(
        prs,
        kicker="M01 · Storage Anatomy",
        title="On-Disk Hierarchy: Table → Partition → Part → Granule",
        bullets=[
            "**Partition (Logical):** Defined by `PARTITION BY` (e.g., monthly) — **parts from different partitions are never merged together**",
            "**Part (Physical, Immutable):** Every `INSERT` creates a new sorted part ordered by `ORDER BY`",
            "**Wide vs. Compact Parts:** Small parts use `Compact` format (single `.bin` + `.mrk3`); large parts use `Wide` (one file per column + `.mrk2`)",
            "**Granule (Smallest Read Unit):** Default `8,192` rows or `10 MiB` (`index_granularity_bytes` adaptive granularity)",
            "**Background Merge:** Asynchronously combines smaller parts into larger ones without blocking reads (Snapshot Isolation)",
        ],
        callout=("warn", "Part Names Tell the Story", "Example: `202611_1_9_2` = Partition `202611` · Block Range `1..9` · Merge Level `2` (newly inserted parts start at `0`)"),
        notes="Highlight that merging happens in the background, not on read—newly inserted parts are immediately queryable.",
    )

    add_bullets_slide(
        prs,
        kicker="M01 · Sparse Primary Index",
        title="Why ClickHouse's Primary Index Fits Easily in RAM",
        bullets=[
            "**Not a row-level B-Tree** — stores only **1 index entry per Granule** (every 8,192 rows) in `primary.idx`",
            "A 100M-row table produces only ~12,200 index marks (~a few hundred KB in memory)",
            "**Search Algorithms in `EXPLAIN indexes = 1`:** `binary search` (leading `ORDER BY` column) vs. `generic exclusion search` (secondary columns)",
            "**Mark Files (`.mrk2` / `.mrk3`):** Map each granule index to exact compressed byte offsets on disk",
        ],
        callout=("tip", "Benchmarking Rule", "ClickHouse 25.3+ enables `use_query_condition_cache = 1` by default — always set it to `0` when benchmarking or reading `EXPLAIN`."),
        notes="Use the phonebook analogy: writing down only the first name on each page (granule) keeps the index tiny, provided the book is sorted for your query.",
    )

    add_bullets_slide(
        prs,
        kicker="M01 · Part Explosion",
        title="The Danger of Tiny Inserts: Too Many Parts",
        bullets=[
            "Firing 1,000 single-row `INSERT`s/sec creates 1,000 parts/sec → background merges fall behind immediately",
            "**Actual Thresholds (ClickHouse 26.8):** `parts_to_delay_insert = 1000` · `parts_to_throw_insert = 3000` per partition",
            "**Proper Fixes:** Batch client-side (`10,000–100,000` rows/batch) or enable `async_insert = 1` + `wait_for_async_insert = 1`",
        ],
        callout=("warn", "Never Do This!", "Do NOT fix `Too many parts` with `OPTIMIZE TABLE ... FINAL` — it compounds Disk I/O saturation and stalls the merge queue."),
        notes="Note the real 26.8 default is 3,000 per partition (older blog posts still quote 300). This sets up Lab 1 and Incident Drill Case 1.",
    )

    _add_en_lab_slide(
        prs,
        kicker="M01 · Hands-On Lab 1",
        title="Lab 1 — MergeTree Anatomy & Part Explosion",
        duration="45 min",
        command="make lab1   (labs/01-anatomy/starter.sql)",
        steps=[
            "**Predict before running:** How many parts will `events_tiny` (5 single-row inserts with merges stopped) vs. `events_v1` (1M-row batch) create?",
            "Create `shopflow.events_v1` and `shopflow.events_tiny` (`ORDER BY event_time`)",
            "Run `SYSTEM STOP MERGES shopflow.events_tiny`, then execute 5 single-row `INSERT ... LIMIT 1` statements (`async_insert = 0`)",
            "Batch-insert 1,000,000 rows from `shopflow.gen_events` into `events_v1` and compare both tables in `system.parts`",
            "Re-enable `SYSTEM START MERGES` and run `EXPLAIN indexes = 1` (`use_query_condition_cache = 0`)",
        ],
        expected=[
            "`events_tiny` = **5 Compact parts** (`~9.83 KiB` for just 5 rows!)",
            "`events_v1` = **1 Wide part** (`~18.31 MiB` for 1,000,000 rows)",
            "After `SYSTEM START MERGES` → `events_tiny` collapses into **1 part** (`2.02 KiB`)",
            "`EXPLAIN` shows `binary search` scanning only **5 / 123 granules**",
        ],
        notes="Have learners predict outcomes before running each block. The 'aha' moment is seeing 5 rows consume 9.83 KiB across 5 parts due to per-part metadata overhead.",
    )

    # ================= M02 =================
    add_section_slide(
        prs,
        module_code="M02",
        title="Data Modeling & Compression Codecs",
        time_str="Day 1 · 11:35–12:15 (Lecture) · 13:00–13:40 (Lab 2)",
        objective="Design `ORDER BY`, `PARTITION BY`, column data types, and compression codecs to measurably reduce both disk footprint and `read_rows`.",
        notes="Bridge from M01: now that we understand how the sparse index scans granules, let's design schemas that maximize pruning.",
    )

    add_bullets_slide(
        prs,
        kicker="M02 · ORDER BY vs PARTITION BY",
        title="Design Rules for ORDER BY and PARTITION BY",
        bullets=[
            "**`ORDER BY` (Sorting Key) comes first:** Lead with the most-filtered `WHERE` columns ordered from **low → high cardinality** (e.g., `(event_type, toDate(event_time), user_id)`)",
            "**`ORDER BY` is NOT a unique constraint:** Duplicate rows are allowed; rows are sorted independently within each part",
            "**`PARTITION BY` is for lifecycle (DROP / TTL), not query speed:** Monthly `toYYYYMM(event_time)` is the standard default",
            "**Avoid over-partitioning:** `PARTITION BY user_id` spawns tens of thousands of partitions → instant `Too many parts`",
        ],
        callout=("tip", "Rule of Thumb", "Partition = lifecycle scissors (aim for 10–100 partitions)  |  ORDER BY = primary query accelerator"),
        notes="Explain why low-to-high cardinality works: the leading column narrows the range, letting subsequent columns binary-search effectively inside each prefix.",
    )

    add_two_col_slide(
        prs,
        kicker="M02 · Data Types & Codecs",
        title="Choosing Data Types & Codecs for RAM & Disk Efficiency",
        left_title="Essential Data Types",
        left_items=[
            "**`LowCardinality(String)`:** Dictionary-encodes repeating strings (< ~10k distinct values like `country`, `event_type`, `device`) to shrink storage and speed up `GROUP BY`",
            "**Avoid unnecessary `Nullable(T)`:** Adds a separate `.null.bin` file and is disallowed in `ORDER BY` by default",
            "**`JSON` type (Production-ready in 25.3+):** Stores dynamic subcolumns in true columnar format for semi-structured payloads",
            "Right-size numeric types (`UInt32` vs. `UInt64`, `Decimal(10, 2)` for currency)",
        ],
        right_title="Compression Codecs (26.8 LTS)",
        right_items=[
            "**Default (`LZ4`):** Ultra-fast decompression; ideal general-purpose default",
            "**`ZSTD(3)`:** Significantly higher compression ratio for modest write CPU",
            "**`DoubleDelta, ZSTD`:** Best for `DateTime` timestamps and monotonic counters",
            "**`T64` / `ALP`:** `T64` for narrow-range integers; `ALP` for `Float` time-series & metrics",
        ],
        left_color=C_BLUE,
        right_color=C_GOLD,
        footer_note="💡 **Denormalization:** Embedding frequently queried attributes directly into fact tables eliminates expensive large-scale joins.",
        notes="Emphasize the Nullable trap—it is the #1 habit engineers carry over from PostgreSQL/MySQL.",
    )

    _add_en_lab_slide(
        prs,
        kicker="M02 · Hands-On Lab 2",
        title="Lab 2 — Schema A/B Benchmark (`events_v1` vs `events_v2`)",
        duration="40 min",
        command="make lab2   (labs/02-modeling/starter.sql)",
        steps=[
            "Create `events_v1` (Naive: `String`, `ORDER BY event_time`) and `events_v2` (`LowCardinality`, `DoubleDelta+ZSTD`, `PARTITION BY toYYYYMM`, `ORDER BY (event_type, toDate(event_time), user_id)`)",
            "Load the exact same 2,000,000 rows into both tables",
            "Run **Q1** (`event_type = 'purchase'` + 1-day window) on `v1` and `v2` with `use_query_condition_cache = 0` and a `log_comment`",
            "Run **Q2** (`WHERE user_id = 12345`) on `v2` to observe non-leading `ORDER BY` column behavior",
            "Compare compressed size in `system.parts` and `read_rows` in `system.query_log`",
        ],
        expected=[
            "Disk size: `v1` **36.61 MiB** → `v2` **24.42 MiB** (~33% smaller)",
            "Q1: `v1` scans **90,112 rows** (`1.35 MiB`) → `v2` scans **15,194 rows** (`186.49 KiB`, ~6× fewer)",
            "`EXPLAIN` on `v2` shows all 3 layers: Min-Max → Partition → PrimaryKey (**3 / 229 granules**)",
            "Q2 scans **1,000,576 rows** because `user_id` is in the 3rd position of `ORDER BY`",
        ],
        notes="All reference numbers are verified on ClickHouse 26.8.49.6 so learners can directly compare their terminal results.",
    )

    # ================= M03 =================
    add_section_slide(
        prs,
        module_code="M03",
        title="Ingestion: Batch, async_insert & Dedupe",
        time_str="Day 1 · 13:40–14:05 (Lecture) · 14:05–14:30 (Lab 3)",
        objective="Select ingestion patterns that prevent part explosion, reason about **At-Least-Once** delivery, and deduplicate records with `ReplacingMergeTree`.",
        notes="Connect M01's Part Explosion directly to production ingestion architectures.",
    )

    add_bullets_slide(
        prs,
        kicker="M03 · Ingestion Patterns",
        title="Ingesting Data Quickly and Safely into ClickHouse",
        bullets=[
            "**Batch Inserts (Gold Standard):** Send `10,000–100,000` rows per request (~1 insert/sec/table) using `Native`, `Parquet`, or `JSONEachRow`",
            "**`async_insert = 1` + `wait_for_async_insert = 1`:** Buffers small concurrent inserts server-side and flushes them as one part (fast + durable)",
            "**At-Least-Once & Deduplication:** Retries create duplicates — `ReplicatedMergeTree` deduplicates identical blocks via `insert_deduplication_token`",
            "**Kafka Engine (5-min Overview):** Streams topics into target tables via MV — **not inherently Exactly-Once**; design downstream tables for idempotency",
        ],
        callout=("warn", "Common Pitfall", "`ReplacingMergeTree` deduplicates **eventually (during background merges)** — until merge completes, duplicates remain visible unless queried with `FINAL` or `argMax()`."),
        notes="Explain why `wait_for_async_insert = 1` matters: setting it to 0 returns OK before flushing to disk, risking data loss on node crash.",
    )

    _add_en_lab_slide(
        prs,
        kicker="M03 · Hands-On Lab 3",
        title="Lab 3 — Batch, `async_insert` & Deduplication",
        duration="25 min",
        command="make lab3   (labs/03-ingestion/starter.sql)",
        steps=[
            "Create `shopflow.orders` using `ENGINE = ReplacingMergeTree(version) ORDER BY order_id`",
            "Batch-insert 50,000 orders (`status = 'paid', version = 1`) from `shopflow.gen_events`",
            "Insert 2 single rows with `SETTINGS async_insert = 1, wait_for_async_insert = 1`",
            "Simulate retries/updates by inserting `'refunded', version = 2` (`WHERE user_id % 20 = 1`)",
            "Compare plain `SELECT` vs. `FINAL` vs. `argMax(status, version)`",
        ],
        expected=[
            "Before dedupe (`without_final`): **52,532 rows** (`50,002 paid` + `2,530 refunded`)",
            "After dedupe (`FINAL` and `argMax`): **50,002 rows** (`47,472 paid` + `2,530 refunded`) — exact match",
            "Articulate why `argMax` often scales more predictably than `FINAL` on very large tables",
        ],
        notes="Point out the ClickHouse SQL quirk: wrap `UNION ALL` in a subquery before applying a final `ORDER BY`.",
    )

    # ================= M04 & M05 =================
    add_section_slide(
        prs,
        module_code="M04–M05",
        title="SQL for Analytics, Joins & Dictionaries",
        time_str="Day 1 · 14:45–15:20 (20m Lecture + 15m Exercise)",
        objective="Leverage ClickHouse-native analytical functions, manage **Hash Join / `join_use_nulls`** pitfalls, and choose between Join, Denormalization, and Dictionaries.",
        notes="Combined 35-minute block covering high-value analytical idioms and the join gotchas that trip up RDBMS veterans.",
    )

    add_code_slide(
        prs,
        kicker="M04 · ClickHouse SQL Idioms",
        title="Analytical Functions That Outperform Standard SQL",
        subtitle="Examples on `shopflow.events_v2` — faster, lower memory footprint, and far more concise",
        code="""-- 1) DAU: Exact distinct count (uniqExact) vs fast low-RAM HyperLogLog (uniq)
SELECT toDate(event_time) AS d, uniqExact(user_id) AS dau_exact, uniq(user_id) AS dau_approx
FROM shopflow.events_v2 GROUP BY d ORDER BY d;

-- 2) Funnel: page_view -> add_to_cart -> purchase within 7 days (604,800 sec)
SELECT level, count() AS users FROM (
    SELECT user_id,
           windowFunnel(604800)(event_time, event_type='page_view', event_type='add_to_cart', event_type='purchase') AS level
    FROM shopflow.events_v2 GROUP BY user_id
) GROUP BY level ORDER BY level;

-- 3) Aggregate Combinator (-If) + Percentiles (quantiles) + Top-K
SELECT country, countIf(event_type = 'purchase') AS orders,
       quantiles(0.5, 0.95)(amount) AS p50_p95, topK(5)(product_id) AS hot_items
FROM shopflow.events_v2 GROUP BY country;""",
        takeaway="💡 **Always verify query cost:** Run `EXPLAIN indexes = 1` and inspect `read_rows` / `memory_usage` in `system.query_log`.",
        notes="Highlight that `uniq()` uses HyperLogLog (~1–2% error) while consuming a fraction of the RAM required by `uniqExact()`—ideal for dashboards.",
    )

    add_two_col_slide(
        prs,
        kicker="M05 · Joins & Enrichment",
        title="How ClickHouse JOINs Differ from PostgreSQL / MySQL",
        left_title="JOIN Rules & Gotchas",
        left_items=[
            "**Hash Join (default):** Loads the **entire right-hand table into RAM** → always place the smaller table on the right!",
            "**`join_use_nulls = 0` (Live Demo #4):** Unmatched `LEFT JOIN` rows return `0` or `''`, NOT `NULL`!",
            "**Right table exceeds RAM:** Switch to `join_algorithm = 'grace_hash'` or `'partial_merge'` to spill to disk",
            "**Distributed tables:** Use `GLOBAL JOIN` to avoid broadcasting the right-hand subquery repeatedly across shards",
        ],
        right_title="Faster Alternatives to JOIN",
        right_items=[
            "**1) Denormalize (#1 choice):** Embed `category` / `country` into the fact table at ingestion time",
            "**2) Dictionaries (3-min demo):** Cache dimension tables (`dim_products`) in RAM and call `dictGet()` — orders of magnitude faster",
            "**3) `ASOF JOIN`:** Match nearest timestamps cleanly for time-series and financial analytics",
        ],
        left_color=C_RED,
        right_color=C_GREEN,
        footer_note="🎯 **Exercise (15 min):** Compare `events_v2 JOIN dim_products` (right vs. left placement) and test `SET join_use_nulls = 1`",
        notes="Run Live Demo #4 to prove that LEFT JOIN yields 0 instead of NULL by default—a classic source of silent financial reporting bugs.",
    )

    # ================= M06 =================
    add_section_slide(
        prs,
        module_code="M06",
        title="Mutations & Upsert Alternatives",
        time_str="Day 1 · 15:20–15:35 (15 min · Live Demo)",
        objective="Differentiate the cost and mechanics of **Heavy Mutations**, **Lightweight DELETE/UPDATE**, and **Append-Only Engines**.",
        notes="Short 15-minute session, but critical for breaking OLTP UPDATE/DELETE habits.",
    )

    add_table_slide(
        prs,
        kicker="M06 · Comparison (ClickHouse 26.8 LTS)",
        title="4 Ways to Modify or Delete Data — Choosing the Right Tool",
        headers=["Approach", "Underlying Mechanism", "Cost & Trade-Offs", "Best Use Case"],
        rows=[
            ["`ALTER TABLE ... UPDATE/DELETE`", "Heavy async mutation rewriting entire parts", "Very expensive I/O; returns OK immediately while running async (`system.mutations`)", "Rare bulk fixes (backfills, GDPR)"],
            ["`DELETE FROM ...` (Lightweight)", "Writes `_row_exists = 0` mask", "Still counts as a mutation; disk space reclaimed only on background merge", "Occasional targeted row deletes"],
            ["`UPDATE ... SET` (Patch Parts)", "Writes lightweight Patch Part (immediately visible)", "Efficient only for ≤ ~10% rows; counts toward part limits; disables skip indexes/projections until merged", "Infrequent small-batch updates"],
            ["`ReplacingMergeTree` / `CoalescingMergeTree`", "Append-only insert of newer version", "Deduplicates during background merge (query with `FINAL` or `argMax`)", "Continuous production upserts"],
        ],
        col_widths=[2.5, 2.9, 3.63, 2.8],
        footnote="🔥 **Live Demo #5:** Run `ALTER TABLE shopflow.orders DELETE ...`, inspect `system.mutations.is_done`, and contrast with `DROP PARTITION`.",
        notes="Clarify Lightweight UPDATE (Patch Parts) in 26.8: much faster than heavy mutations, but still not OLTP—never use it for thousands of single-row updates/sec.",
    )

    # ================= M07 =================
    add_section_slide(
        prs,
        module_code="M07",
        title="Materialized Views & Real-Time Rollups",
        time_str="Day 1 · 15:35–16:00 (25 min) · Lab 5 continues on Day 2 morning",
        objective="Architect **Incremental Materialized Views** with `AggregatingMergeTree` (`-State`/`-Merge`) and avoid the **Silent MV** trap.",
        notes="Close Day 1 with one of ClickHouse's most powerful features for sub-second production dashboards.",
    )

    add_bullets_slide(
        prs,
        kicker="M07 · How MV Works",
        title="A ClickHouse Materialized View Is an “Insert Trigger,” Not a Cache",
        bullets=[
            "**Fires ONLY on `INSERT` into the source table:** Aggregates only the newly inserted block and writes partial state to the target table",
            "**Does NOT backfill existing data:** Pre-existing rows are ignored (never use `POPULATE` in production due to race conditions)",
            "**Ignores `UPDATE`, `DELETE`, and `DROP PARTITION` on the source table**",
            "**Live Demo #6 (“Silent MV”):** If another pipeline writes directly to the target or a different table bypassing the source, the MV never fires!",
        ],
        callout=("info", "Always Query with `-Merge`", "An `AggregatingMergeTree` target stores intermediate binary states (`uniqState`) → combine them at query time with `uniqMerge()`."),
        notes="Repeat 'Insert Trigger' twice—90% of engineers coming from Postgres or Oracle assume a Materialized View refreshes itself.",
    )

    add_code_slide(
        prs,
        kicker="M07 · Pattern Preview (Lab 5 on Day 2)",
        title="Production MV + AggregatingMergeTree Pattern",
        subtitle="Combine `SimpleAggregateFunction` (sum/count) with `AggregateFunction` (`uniqState`/`uniqMerge`)",
        code="""-- Target table: hourly rollups (note Decimal(38, 2) matches sum(Decimal) return type)
CREATE TABLE shopflow.hourly_revenue (
    hour_bucket  DateTime,
    country      LowCardinality(String),
    event_count  SimpleAggregateFunction(sum, UInt64),
    unique_users AggregateFunction(uniq, UInt32),
    revenue      SimpleAggregateFunction(sum, Decimal(38, 2))
) ENGINE = AggregatingMergeTree ORDER BY (country, hour_bucket);

-- Incremental MV (no POPULATE — backfill historical data safely afterward)
CREATE MATERIALIZED VIEW shopflow.mv_hourly_revenue TO shopflow.hourly_revenue AS
SELECT toStartOfHour(event_time) AS hour_bucket, country,
       count() AS event_count, uniqState(user_id) AS unique_users,
       sum(toDecimal64(amount, 2)) AS revenue
FROM shopflow.mv_raw_events WHERE event_type = 'purchase'
GROUP BY hour_bucket, country;""",
        takeaway="✅ **Day 1 Wrap-Up:** Tomorrow on Day 2 we deploy a **2×2 Cluster + 3 Keepers**, build **Lab 5 (MV Pipeline)**, and run a **4-Case Incident Drill**!",
        notes="Highlight `Decimal(38, 2)`—on ClickHouse 26.8, declaring `Decimal(18, 2)` here triggers Code 36 BAD_ARGUMENTS.",
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    save_presentation(prs, out_path)
    print(f"Saved {out_path} ({len(prs.slides)} slides)")


if __name__ == "__main__":
    build_day1(Path(__file__).parent / "day-1.pptx")
