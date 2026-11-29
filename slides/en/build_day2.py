"""Generate slides/en/day-2.pptx (M08–M12 + Lab 4, 5, 6, 7 + Quiz & Capstone, English)."""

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


def build_day2(out_path: Path):
    prs = new_presentation()

    # 1. Cover
    add_cover_slide(
        prs,
        title="Real-Time Analytics with ClickHouse",
        subtitle="Day 2 · Distributed Cluster, Scaling, Data Lifecycle & Production Ops",
        meta="From Zero to Production (2-Day Hands-On Workshop)  |  ClickHouse 26.8 LTS  |  Cluster 2×2 + Keeper ×3",
        notes=(
            "Welcome to Day 2. Today we move from single-node fundamentals to production operations: "
            "Sharding & Replication, Configuration & Security, deploying a 2×2 Cluster with failover, "
            "Data Lifecycle (TTL & Backup), Lab 5 MV Pipeline, a 4-case Incident Drill, and Production Readiness."
        ),
    )

    # 2. Day 2 Agenda
    add_table_slide(
        prs,
        kicker="Day 2 Overview",
        title="Day 2 Schedule (09:00–16:00 + 30m Buffer)",
        headers=["Time", "Module", "Core Topics", "Activity"],
        rows=[
            ["09:00–09:50", "M08", "Day 1 Recap + Sharding, Replication & Keeper", "Topology Design"],
            ["09:50–10:05", "M10", "Configuration Layers, Precedence & TLS", "Prep Lab 4 Config"],
            ["10:20–11:15", "M11", "Deploying a 2×2 Cluster + 3 Keepers", "**Lab 4** + Failover (55m)"],
            ["11:15–11:45", "M09", "Managing Data: Partitions, TTL & Backup", "Demo (+ **Lab 7** HW)"],
            ["11:45–12:45", "M07", "Real-Time MV Pipeline (`-State`/`-Merge`)", "**Lab 5** (60m)"],
            ["13:30–14:50", "M12", "Observability & Incident Playbook", "**Lab 6 Incident Drill** (45m)"],
            ["15:05–16:00", "M12+", "Production Readiness, Rolling Upgrades & Quiz", "**10-Q Quiz** + Capstone"],
        ],
        col_widths=[1.8, 1.3, 5.2, 3.53],
        footnote="Note: Day 2 lunch break is scheduled at **12:45–13:30** so Lab 5 wraps cleanly before lunch.",
        notes="Start with a crisp 5-minute recap of Day 1 (Columnar + MergeTree Parts + ORDER BY + MV Insert Trigger), then transition into distributed architecture.",
    )

    # ================= M08 =================
    add_section_slide(
        prs,
        module_code="M08",
        title="Sharding, Replication & ClickHouse Keeper",
        time_str="Day 2 · 09:00–09:50 (10m Recap + 40m Lecture)",
        objective="Distinguish **Shard vs. Replica**, explain why Keeper requires **3 nodes (Raft Quorum)**, and design a 2×2 cluster topology.",
        notes="Clear up the common confusion between Cluster, Shard, and Replica right away.",
    )

    add_two_col_slide(
        prs,
        kicker="M08 · Core Distinction",
        title="Shard vs. Replica — Solving Different Problems",
        left_title="Shard (Horizontal Data Partitioning)",
        left_items=[
            "**Storage Scale-Out:** Store datasets larger than a single node's disk capacity",
            "**Parallel Query Execution:** Every shard scans its subset of data concurrently",
            "**Write Throughput:** Distributes insert and background merge CPU/Disk I/O",
            "Trade-off: Cross-shard `JOIN`s add complexity; sharding key choice matters",
        ],
        right_title="Replica (Redundant Copy of a Shard)",
        right_items=[
            "**High Availability (HA):** Survives node failure with zero downtime",
            "**Read Concurrency:** Spreads concurrent dashboard/user queries across replicas",
            "Synchronized automatically via `ReplicatedMergeTree` + **ClickHouse Keeper**",
            "**Production Rule:** Always start with **1 Shard × 2–3 Replicas** first!",
        ],
        left_color=C_BLUE,
        right_color=C_GOLD,
        footer_note="💡 **Quick Guide:** Need HA / higher read concurrency → add **Replicas**  |  Need more storage / faster huge scans → add **Shards**",
        notes="Emphasize not sharding prematurely: if data fits on one beefy node, avoid the operational and JOIN overhead of multiple shards.",
    )

    add_table_slide(
        prs,
        kicker="M08 · ClickHouse Keeper & Raft Quorum",
        title="Why 3 ClickHouse Keeper Nodes? (Quorum = ⌊N/2⌋ + 1)",
        headers=["Keeper Nodes", "Quorum Needed", "Fault Tolerance", "Production Impact"],
        rows=[
            ["**1 node**", "1", "0 nodes", "Dev/test only — losing it halts replication and `ON CLUSTER` DDL cluster-wide"],
            ["**2 nodes**", "2", "0 nodes", "**Worse than 1 node!** Double the failure surface, yet losing 1 node breaks quorum"],
            ["**3 nodes**", "2", "**1 node**", "**Minimum HA standard** — survives 1 node failure with normal operations"],
            ["**5 nodes**", "3", "**2 nodes**", "For large clusters or deployments spanning 3–5 Availability Zones"],
        ],
        col_widths=[2.0, 2.0, 2.0, 5.83],
        footnote="Keeper responsibilities: replication metadata (which replica holds which part), leader election, and `ON CLUSTER` DDL queue (`/clickhouse/task_queue/ddl`).",
        notes="Explain Raft majority voting simply: quorum prevents split-brain when a network partition occurs.",
    )

    add_bullets_slide(
        prs,
        kicker="M08 · ReplicatedMergeTree vs Distributed",
        title="The Two-Table Cluster Pattern (`_local` + `_dist`)",
        bullets=[
            "**`events_local` (`ReplicatedMergeTree`):** Stores actual data on each node's disk, using macros `'{shard}'` and `'{replica}'` in its Keeper path",
            "**`events_dist` (`Distributed`):** **Stores no data itself!** Acts as a router fanning out `INSERT`s by sharding key and merging `SELECT`s across shards",
            "**`<internal_replication>true</internal_replication>`:** Directs `Distributed` to write to **1 replica per shard** and lets Keeper replicate to peers",
            "**Sharding Key:** `cityHash64(user_id)` co-locates user data on one shard (accelerating `GROUP BY user_id`) vs. `rand()` for even spread",
        ],
        callout=("info", "ClickHouse Cloud Note", "ClickHouse Cloud uses `SharedMergeTree`, decoupling compute from Object Storage (S3/GCS) and removing manual disk replication."),
        notes="Remind learners that a Distributed table is strictly a routing veneer—physical data always lives in `_local` tables.",
    )

    # ================= M10 =================
    add_section_slide(
        prs,
        module_code="M10",
        title="Configuration Layers, Precedence & Security",
        time_str="Day 2 · 09:50–10:05 (15 min · Verified in Lab 4)",
        objective="Separate `config.d` vs. `users.d`, trace 3-tier setting precedence, and apply ClickHouse `26.8` authentication and TLS best practices.",
        notes="Brief 15-minute module that prevents the most frequent Docker and production deployment misconfigurations.",
    )

    add_two_col_slide(
        prs,
        kicker="M10 · Config & Precedence",
        title="Configuration Structure & Setting Precedence",
        left_title="Never Edit Base Files — Use `.d/` Overrides",
        left_items=[
            "`config.d/*.xml` — Server-level settings (clusters, keeper, ports, prometheus)",
            "`users.d/*.xml` — Users, profiles, quotas (or use **SQL RBAC** — never mix both for the same user)",
            "Apply changes without restart via `SYSTEM RELOAD CONFIG`",
            "Key memory guard: `max_server_memory_usage_to_ram_ratio = 0.9` (cgroup-aware)",
        ],
        right_title="Setting Precedence (Lowest → Highest)",
        right_items=[
            "1. **Server Default** (e.g., `max_threads = auto(8)`)",
            "2. **Profile / User** (`users.d` or `SETTINGS PROFILE`)",
            "3. **Session (`SET max_threads = 2`)**",
            "4. **Query (`SETTINGS max_threads = 1`)** ← Always wins!",
        ],
        left_color=C_BLUE,
        right_color=C_GOLD,
        footer_note="🔐 **ClickHouse 26.8 Docker Gotcha:** Without `CLICKHOUSE_USER`, `default-user.xml` restricts access to `127.0.0.1`! Always configure `<secret>` in `<remote_servers>`.",
        notes="Share the real-world 26.8 gotcha from Lab 4 testing: omitting CLICKHOUSE_USER triggers Code 516 AUTHENTICATION_FAILED on inter-node Distributed queries.",
    )

    # ================= M11 / Lab 4 =================
    add_section_slide(
        prs,
        module_code="M11",
        title="Lab 4 — Deploy a 2×2 Cluster + 3 Keepers",
        time_str="Day 2 · 10:20–11:15 (55 min · Hands-On + Failover Drill)",
        objective="Boot a 2-Shard × 2-Replica cluster with 3 Keepers, execute `ON CLUSTER` DDL, verify 3-tier settings, and run a live **Replica Failover**.",
        notes="Remind everyone to stop single-node (`make down-1`) before starting the cluster (`make up-cluster`) to avoid port 8123/9000 conflicts.",
    )

    add_code_slide(
        prs,
        kicker="M11 · Cluster Topology (cluster-2x2.xml)",
        title="2×2 Cluster Definition + Environment-Driven Macros",
        subtitle="All 4 nodes (`ch-s1-r1`, `ch-s1-r2`, `ch-s2-r1`, `ch-s2-r2`) share one `cluster-2x2.xml` via `SHARD`/`REPLICA` env vars",
        code="""<remote_servers>
  <cluster_2x2>
    <secret>cluster_2x2_secret</secret>
    <shard>
      <internal_replication>true</internal_replication>
      <replica><host>ch-s1-r1</host><port>9000</port></replica>
      <replica><host>ch-s1-r2</host><port>9000</port></replica>
    </shard>
    <shard>
      <internal_replication>true</internal_replication>
      <replica><host>ch-s2-r1</host><port>9000</port></replica>
      <replica><host>ch-s2-r2</host><port>9000</port></replica>
    </shard>
  </cluster_2x2>
</remote_servers>
<macros><shard from_env="SHARD"/><replica from_env="REPLICA"/></macros>""",
        takeaway="⚙️ **3-Node Keeper Quorum:** `keeper-1`, `keeper-2`, `keeper-3` communicate over Raft on port `9234` and serve ClickHouse clients on `9181`.",
        notes="Point out how `from_env` inside `<macros>` eliminates duplicating 4 nearly identical XML configs.",
    )

    _add_en_lab_slide(
        prs,
        kicker="M11 · Hands-On Lab 4",
        title="Lab 4 — 2×2 Cluster, 3-Tier Settings & Failover Drill",
        duration="55 min",
        command="make down-1 && make up-cluster && make lab4",
        steps=[
            "Verify cluster health via `system.clusters`, `system.zookeeper`, and `system.macros` on `ch-s1-r1`",
            "Create `shopflow.events_local` (`ReplicatedMergeTree`) and `events_dist` (`Distributed`) `ON CLUSTER cluster_2x2`",
            "Insert 200,000 rows through `events_dist` with `SETTINGS insert_distributed_sync = 1` and verify 2-shard distribution",
            "Test 3-tier precedence (`default` → `SET max_threads = 2` → `SETTINGS max_threads = 1`)",
            "**Failover Drill (Demo #7):** `docker stop ch-s1-r2` → insert new rows → `docker start ch-s1-r2` → watch `system.replicas` catch up",
        ],
        expected=[
            "Rows split ~100k per shard; `count()` on `events_dist` = **200,000 rows**",
            "`max_threads` resolves as `auto(8)` → `2` → `1` across default, session, and query tiers",
            "`system.replicas` reports `is_readonly = 0`, `absolute_delay = 0`, `queue_size = 0`",
            "Once `ch-s1-r2` restarts, replication catches up automatically without manual intervention",
        ],
        notes="Explain why `insert_distributed_sync = 1` is needed here: Distributed inserts default to async background forwarding to target shards.",
    )

    # ================= M09 =================
    add_section_slide(
        prs,
        module_code="M09",
        title="Managing Data: Partitions, TTL & Native Backup",
        time_str="Day 2 · 11:15–11:45 (30 min · Demo + Lab 7 Homework)",
        objective="Configure safe **TTL (`ttl_only_drop_parts = 1`)**, manage partitions cleanly, and execute **Native `BACKUP` / `RESTORE`** workflows.",
        notes="Tie back to M02's PARTITION BY discussion—here is where monthly partitioning pays off for instant retention drops and backups.",
    )

    add_bullets_slide(
        prs,
        kicker="M09 · Lifecycle & Backup",
        title="Production Disk Governance & Native Backup",
        bullets=[
            "**Partition Operations:** `DETACH` / `ATTACH` / `DROP PARTITION` are near-instant metadata operations (no part rewrites)",
            "**TTL (`ttl_only_drop_parts = 1`):** Drops data only when an **entire part** expires — avoids heavy row-level part rewrites",
            "**Tiered Storage (Concept):** Use `TTL ... TO VOLUME 'cold'` to move aging data to S3/HDD *(never configure S3 Lifecycle rules to delete ClickHouse files directly!)*",
            "**Native `BACKUP` / `RESTORE`:** Supports `File(...)`, `Disk(...)`, and `S3(...)` — on 26.8 S3, use a directory prefix or `.tar.gz` (avoid `.zip`)",
        ],
        callout=("tip", "Homework · Lab 7 (`make lab7`)", "Create `shopflow.events_ttl` (15-day TTL) → `BACKUP TABLE` → `RESTORE` into `events_restored` and confirm exact **99,698 rows** match."),
        notes="Stress the S3 Lifecycle warning: deleting objects underneath ClickHouse corrupts table metadata. Always let ClickHouse TTL manage deletion.",
    )

    # ================= Lab 5 (M07 Execution) =================
    _add_en_lab_slide(
        prs,
        kicker="M07 · Hands-On Lab 5 (Day 2 · 11:45–12:45)",
        title="Lab 5 — Real-Time Materialized View Pipeline",
        duration="60 min",
        command="make down-cluster && make up-1 && make setup && make lab5",
        steps=[
            "Create `shopflow.mv_raw_events` (`TTL 30 DAY`, `ttl_only_drop_parts = 1`) and `shopflow.hourly_revenue` (`AggregatingMergeTree`)",
            "Insert 50,000 historical rows (> 15 days old) into `mv_raw_events` **before** creating the MV",
            "Create `shopflow.mv_hourly_revenue` (no `POPULATE`!) and insert 50,000 recent rows → MV aggregates automatically",
            "**Backfill:** `INSERT INTO hourly_revenue SELECT ... WHERE event_time < now() - INTERVAL 15 DAY`",
            "Run `checkpoint.sql` to reconcile `from_raw` vs. `from_mv` (`sum`, `uniqMerge`)",
        ],
        expected=[
            "Before backfill: `from_mv` contains only the recent half (proving MV ignores pre-existing rows)",
            "After backfill: `from_raw` and `from_mv` **match identically**: **99,529** orders · **94,804** buyers · **52,086,337** revenue",
            "Explain why `revenue` requires `SimpleAggregateFunction(sum, Decimal(38, 2))`",
        ],
        notes="Lab 5 concludes at 12:45 followed by a 45-minute lunch (12:45–13:30). Fast finishers can benchmark query latency on raw vs. `hourly_revenue`.",
    )

    # ================= M12 =================
    add_section_slide(
        prs,
        module_code="M12",
        title="Operating, Monitoring & Incident Drill",
        time_str="Day 2 · 13:30–14:50 (35m Operations + 45m Lab 6 Incident Drill)",
        objective="Use `system.*` tables and Prometheus metrics to diagnose and remediate the **4 most common production incidents**.",
        notes="The highest-impact block of Day 2—putting every concept from the workshop into real incident response.",
    )

    add_table_slide(
        prs,
        kicker="M12 · Observability Cheat Sheet",
        title="Which `system.*` Table Should You Check First?",
        headers=["Symptom", "Primary System Table", "Key Columns", "Prometheus / Remediation"],
        rows=[
            ["Slow inserts / `Too many parts`", "`system.parts` · `system.merges`", "`active`, `count()`, `progress`", "Check stopped merges / switch to batching"],
            ["Query fails `MEMORY_LIMIT_EXCEEDED`", "`system.query_log` · `system.processes`", "`exception_code = 241`, `memory_usage`", "Lower `max_threads` / `grace_hash` / `KILL QUERY`"],
            ["`ALTER UPDATE/DELETE` stuck", "`system.mutations`", "`is_done = 0`, `parts_to_do`, `latest_fail_reason`", "Check merges / `KILL MUTATION`"],
            ["Replica out-of-sync / lagging", "`system.replicas` · `replication_queue`", "`is_readonly`, `absolute_delay`, `queue_size`", "Check Keeper / `SYSTEM START FETCHES`"],
        ],
        col_widths=[2.8, 2.7, 3.2, 3.13],
        footnote="📊 **Prometheus Endpoint:** Port `:9363/metrics` (**disabled by default** in `config.xml` — see `compose/config/prometheus.xml` to enable).",
        notes="Encourage learners to bookmark this table as their day-one production runbook.",
    )

    _add_en_lab_slide(
        prs,
        kicker="M12 · Hands-On Lab 6 (45 min)",
        title="Lab 6 — Incident Drill (4 Production Failure Cases)",
        duration="45 min",
        command="make seed-incidents   (and make seed-incidents-cluster for Case 4)",
        steps=[
            "**Case 1 (Too Many Parts):** Diagnose why `incidents.too_many_parts` has 60 parts → remediate **without `OPTIMIZE FINAL`**",
            "**Case 2 (OOM):** Locate the offending query (`exception_code = 241`) in `system.query_log` and propose a fix",
            "**Case 3 (Stuck Mutation):** Inspect `system.mutations` to find why `incidents.stuck_mutation` is stuck at `is_done = 0`",
            "**Case 4 (Replica Lag on Cluster):** Inspect `system.replicas` on `ch-s1-r2` (`queue_size = 1`) and recover with `SYSTEM START FETCHES`",
        ],
        expected=[
            "Case 1: Run `SYSTEM START MERGES incidents.too_many_parts` → parts merge down automatically",
            "Case 2: Identify `query_id`, `memory_usage` (`~8.89 MiB`), and memory-heavy `groupArray`",
            "Case 3: Run `SYSTEM START MERGES` or `KILL MUTATION` until `is_done = 1`",
            "Case 4: Run `SYSTEM START FETCHES incidents.repl_lag` → `queue_size` drops to `0`",
        ],
        notes="Pair learners up (Query Owner / Cluster Owner) and require diagnosis before opening `labs/06-incident-drill/solution.sql`.",
    )

    # ================= Production Readiness =================
    add_bullets_slide(
        prs,
        kicker="M12 · Production Readiness (15:05–15:30)",
        title="Go-Live Checklist & Rolling Upgrade Order",
        bullets=[
            "**HA Topology:** Start with **1 Shard × 2–3 Replicas + 3 Keepers** (deploy Keepers on dedicated nodes/AZs separate from ClickHouse Server)",
            "**Rolling Upgrade Order (Critical):** Upgrade **`clickhouse-server` on all nodes first**, then upgrade **`clickhouse-keeper`** (1-year / 2-LTS compatibility window)",
            "**Network & TLS Ports:** HTTPS `8443` · Native TLS `9440` · Inter-server `9010` · Keeper TLS `9281` · Raft TLS `9444`",
            "**Kubernetes:** Supported via the official **ClickHouse Kubernetes Operator** (`ClickHouseCluster` + `KeeperCluster` CRDs)",
            "**5 Minimum Alerts:** High Active Parts · Replica `is_readonly = 1` · High `absolute_delay` · Keeper Latency/Down · Disk > 80%",
        ],
        callout=("warn", "Test Your Restores!", "An untested backup is not a backup — schedule recurring `RESTORE` drills into a staging environment."),
        notes="Reinforce the upgrade sequence (server before keeper) and warn against downgrading after enabling new storage formats (e.g., Packed Storage).",
    )

    # ================= Quiz & Capstone =================
    add_table_slide(
        prs,
        kicker="Final Assessment (15:30–16:00)",
        title="10-Question Trade-Off Quiz — Production Readiness Check",
        headers=["#", "Scenario Prompt", "Modules Tested"],
        rows=[
            ["1–2", "OLAP vs. OLTP fit & designing `ORDER BY` for primary query patterns", "M00, M02"],
            ["3–4", "App firing 5,000 single-row inserts/sec & handling Kafka duplicate delivery", "M01, M03"],
            ["5–6", "100M × 50M `JOIN` hitting OOM & `LEFT JOIN` returning `0` instead of `NULL`", "M05"],
            ["7–8", "Updating 30% of a table vs. building a sub-200ms hourly dashboard", "M06, M07"],
            ["9–10", "Designing an HA cluster (how many Keepers?) & fixing `Too many parts` + Rolling Upgrades", "M08, M12"],
        ],
        col_widths=[1.0, 8.63, 2.2],
        footnote="Full 10 questions and detailed instructor answer key are in `teaching/day-2/M12-operating.md`.",
        notes="Allow 15 minutes for the quiz and 10 minutes for interactive debrief—focus on 'why' rather than rote memorization.",
    )

    add_two_col_slide(
        prs,
        kicker="Take-Home Capstone (90 min)",
        title="Capstone Deliverable & Evaluation Rubric",
        left_title="Deliverables (6 Items)",
        left_items=[
            "1. **Schema (`CREATE TABLE`)** with `ORDER BY`, `PARTITION BY`, and type rationale",
            "2. **Ingestion Pipeline** (batch + streaming & deduplication strategy)",
            "3. **3 Analytical Queries** accompanied by `EXPLAIN indexes = 1` evidence",
            "4. **1 Materialized View** (`-State`/`-Merge`) + safe backfill plan",
            "5. **1-Page Ops Plan** (TTL, Backup, 5 Alerts) + **Trade-Off Memo**",
        ],
        right_title="4-Dimension Rubric",
        right_items=[
            "**40% Correctness:** Accurate results; proper `-Merge` / `FINAL` / deduplication",
            "**25% Performance Reasoning:** Evidence-based `read_rows`, granule, and RAM analysis",
            "**20% Operability:** Clear TTL, Backup/Restore, Monitoring, and HA strategy",
            "**15% Communication:** Trade-offs articulated clearly for both Dev and Ops teams",
        ],
        left_color=C_BLUE,
        right_color=C_GREEN,
        footer_note="🎉 **Thank You!** Q&A & Architecture Office Hours (16:00–16:30) — bring your team's real-world use cases.",
        notes="Wrap up the workshop and open the 16:00–16:30 buffer for Q&A and real-world architecture consultations.",
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    save_presentation(prs, out_path)
    print(f"Saved {out_path} ({len(prs.slides)} slides)")


if __name__ == "__main__":
    build_day2(Path(__file__).parent / "day-2.pptx")
