"""Generate slides/th/day-2.pptx (M08–M12 + Lab 4, 5, 6, 7 + Quiz & Capstone, Thai)."""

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


def build_day2(out_path: Path):
    prs = new_presentation()

    # 1. Cover
    add_cover_slide(
        prs,
        title="Real-Time Analytics with ClickHouse",
        subtitle="Day 2 · Distributed Cluster, Scaling, Data Lifecycle & Production Ops",
        meta="From Zero to Production (2-Day Hands-On Workshop)  |  ClickHouse 26.8 LTS  |  Cluster 2×2 + Keeper ×3",
        notes=(
            "ยินดีต้อนรับสู่ Day 2 ครับ วันนี้เราจะยกระดับจาก single-node ไปสู่ระบบ Production: "
            "Sharding & Replication, Config & Security, Deploy Cluster 2×2 + Failover, "
            "Data Lifecycle (TTL & Backup), Lab 5 MV Pipeline, Incident Drill 4 เคส และ Production Readiness"
        ),
    )

    # 2. Day 2 Agenda
    add_table_slide(
        prs,
        kicker="Day 2 Overview",
        title="แผนการเรียนรู้ Day 2 (09:00–16:00 + Buffer 30 นาที)",
        headers=["เวลา", "Module", "หัวข้อหลัก", "กิจกรรม"],
        rows=[
            ["09:00–09:50", "M08", "Recap Day 1 + Sharding, Replication & Keeper", "Topology Design"],
            ["09:50–10:05", "M10", "Configuration Layers, Precedence & TLS", "เตรียม config Lab 4"],
            ["10:20–11:15", "M11", "Deploying Cluster 2×2 + Keeper 3 โหนด", "**Lab 4** + Failover (55m)"],
            ["11:15–11:45", "M09", "Managing Data: Partition, TTL & Backup", "Demo (+ **Lab 7** HW)"],
            ["11:45–12:45", "M07", "Real-Time MV Pipeline (`-State`/`-Merge`)", "**Lab 5** (60m)"],
            ["13:30–14:50", "M12", "Observability & Incident Playbook", "**Lab 6 Incident Drill** (45m)"],
            ["15:05–16:00", "M12+", "Production Readiness, Rolling Upgrade & Quiz", "**Quiz 10 ข้อ** + Capstone"],
        ],
        col_widths=[1.8, 1.3, 5.2, 3.53],
        footnote="หมายเหตุ: พักกลางวัน Day 2 อยู่ที่ **12:45–13:30** เพื่อให้ Lab 5 จบก่อนพัก",
        notes="ทบทวนสั้นๆ 5 นาทีจาก Day 1: Columnar + MergeTree Parts + ORDER BY + MV Trigger แล้วเข้าสู่โลก Distributed",
    )

    # ================= M08 =================
    add_section_slide(
        prs,
        module_code="M08",
        title="Sharding, Replication & ClickHouse Keeper",
        time_str="Day 2 · 09:00–09:50 (Recap 10m + บรรยาย 40m)",
        objective="แยกบทบาท **Shard vs Replica**, อธิบายเหตุผลที่ Keeper ต้องมี **3 โหนด (Raft Quorum)** และออกแบบ Topology 2×2 ได้",
        notes="เริ่มด้วยการล้างความสับสนระหว่างคำว่า Cluster, Shard และ Replica ให้ขาดตั้งแต่ต้น",
    )

    add_two_col_slide(
        prs,
        kicker="M08 · Core Distinction",
        title="Shard vs Replica — แก้คนละปัญหา!",
        left_title="Shard (แบ่งข้อมูลออกเป็นคนละก้อน)",
        left_items=[
            "**Storage Scale-out:** เก็บข้อมูลเกินขีดจำกัดของดิสก์เครื่องเดียว",
            "**Parallel Query:** ทุก Shard ช่วยกันสแกนส่วนของตัวเองพร้อมกัน",
            "**Write Throughput:** กระจายภาระ CPU/Disk I/O ของ Insert & Merge",
            "Trade-off: `JOIN` ข้าม Shard ซับซ้อนขึ้น ต้องคิด Sharding Key ดีๆ",
        ],
        right_title="Replica (สำเนาข้อมูลชุดเดียวกัน)",
        right_items=[
            "**High Availability (HA):** เครื่องหนึ่งล่ม อีกเครื่องยังให้บริการต่อได้",
            "**Read Concurrency:** กระจายโหลดคน query พร้อมกันหลายๆ คน",
            "ซิงก์ข้อมูลกันผ่าน `ReplicatedMergeTree` + **ClickHouse Keeper**",
            "**กฎใน Production:** เริ่มจาก **1 Shard × 2–3 Replicas** ก่อนเสมอ!",
        ],
        left_color=C_BLUE,
        right_color=C_GOLD,
        footer_note="💡 **จำง่ายๆ:** อยากกันล่ม/รับคนอ่านเยอะ → เพิ่ม **Replica**  |  อยากเก็บเยอะขึ้น/เร่ง query ใหญ่ → เพิ่ม **Shard**",
        notes="ย้ำว่าถ้าข้อมูลยังไหวใน 1 เครื่อง อย่าเพิ่งรีบแตก Shard เพราะการมีหลาย Shard เพิ่ม overhead ทั้ง JOIN และ Resharding",
    )

    add_table_slide(
        prs,
        kicker="M08 · ClickHouse Keeper & Raft Quorum",
        title="ทำไมต้องมี ClickHouse Keeper 3 โหนด? (Quorum = ⌊N/2⌋ + 1)",
        headers=["จำนวน Keeper", "Quorum ที่ต้องได้", "ทนโหนดล่มได้", "ผลกระทบใน Production"],
        rows=[
            ["**1 โหนด**", "1", "0 โหนด", "ใช้แค่ dev/test — ล่มตัวเดียว Replication + `ON CLUSTER` หยุดทั้งคลัสเตอร์"],
            ["**2 โหนด**", "2", "0 โหนด", "**แย่กว่า 1 โหนด!** โอกาสพังสูงขึ้นแต่ล่มแค่ 1 ตัวก็เสีย Quorum ทันที"],
            ["**3 โหนด**", "2", "**1 โหนด**", "**มาตรฐานขั้นต่ำสำหรับ HA** — ล่มได้ 1 ตัวโดยคลัสเตอร์ทำงานต่อได้ปกติ"],
            ["**5 โหนด**", "3", "**2 โหนด**", "สำหรับคลัสเตอร์ขนาดใหญ่หรือกระจายข้าม 3–5 AZ"],
        ],
        col_widths=[2.0, 2.0, 2.0, 5.83],
        footnote="หน้าที่ของ Keeper: เก็บ Metadata ของ Replication (ใครมี Part ไหน), เลือก Leader, และคิว `ON CLUSTER` DDL (`/clickhouse/task_queue/ddl`)",
        notes="อธิบายโปรโตคอล Raft แบบเข้าใจง่าย: ต้องได้เสียงข้างมากเกินครึ่งเพื่อป้องกัน Split-Brain",
    )

    add_bullets_slide(
        prs,
        kicker="M08 · ReplicatedMergeTree vs Distributed",
        title="2 ตารางที่ต้องสร้างคู่กันบน Cluster (`_local` + `_dist`)",
        bullets=[
            "**`events_local` (`ReplicatedMergeTree`):** เก็บข้อมูลจริงบนดิสก์ของแต่ละโหนด ระบุ Keeper path ด้วย macros `'{shard}'` และ `'{replica}'`",
            "**`events_dist` (`Distributed`):** **ไม่ได้เก็บข้อมูลเอง!** ทำหน้าที่เป็นตัว Router กระจาย `INSERT` ตาม Sharding Key และรวมผล `SELECT` จากทุก Shard",
            "**`<internal_replication>true</internal_replication>`:** บอก `Distributed` ให้เขียนลงไปแค่ **1 Replica ต่อ Shard** แล้วปล่อยให้ Keeper ซิงก์ไปอีก Replica เอง",
            "**Sharding Key:** `cityHash64(user_id)` ให้ข้อมูลของ user เดียวกันอยู่ shard เดียวกัน (ช่วย `GROUP BY user_id`) vs `rand()` กระจายเท่ากันสุด",
        ],
        callout=("info", "ClickHouse Cloud Note", "บน Cloud ใช้ `SharedMergeTree` แยก Compute ออกจาก Object Storage (S3/GCS) ทำให้ไม่ต้องจัดการ Disk Replication เอง"),
        notes="ชี้ให้เห็นว่า Distributed table เป็นแค่ 'หน้ากาก' สำหรับ route query — ข้อมูลจริงอยู่ที่ `_local` เสมอ",
    )

    # ================= M10 =================
    add_section_slide(
        prs,
        module_code="M10",
        title="Configuration Layers, Precedence & Security",
        time_str="Day 2 · 09:50–10:05 (15 นาที · ลงมือวัดผลใน Lab 4)",
        objective="แยก `config.d` vs `users.d`, เข้าใจลำดับความสำคัญของ Setting 3 ระดับ และรู้เรื่อง Auth/TLS บน ClickHouse `26.8`",
        notes="เนื้อหาสั้น 15 นาที แต่ช่วยป้องกัน bug ที่เจอบ่อยที่สุดเวลา deploy ClickHouse ขึ้น Docker/Production",
    )

    add_two_col_slide(
        prs,
        kicker="M10 · Config & Precedence",
        title="โครงสร้างไฟล์ Config และลำดับการทับค่า (Precedence)",
        left_title="อย่าแก้ไฟล์หลัก — ให้ใช้ `.d/` แทน",
        left_items=[
            "`config.d/*.xml` — ตั้งค่าระดับ Server (cluster, keeper, ports, prometheus)",
            "`users.d/*.xml` — ตั้งค่า User, Profile, Quota (หรือใช้ **SQL RBAC** แทน — ห้ามปนกันบน user เดียวกัน)",
            "โหลดค่าใหม่ได้โดยไม่ restart ด้วย `SYSTEM RELOAD CONFIG`",
            "ค่า RAM สำคัญ: `max_server_memory_usage_to_ram_ratio = 0.9` (รองรับ cgroup)",
        ],
        right_title="ลำดับความสำคัญของ Setting (ต่ำ → สูง)",
        right_items=[
            "1. **Server Default** (เช่น `max_threads = auto(8)`)",
            "2. **Profile / User** (`users.d` หรือ `SETTINGS PROFILE`)",
            "3. **Session (`SET max_threads = 2`)**",
            "4. **Query (`SETTINGS max_threads = 1`)** ← ชนะทุกชั้น!",
        ],
        left_color=C_BLUE,
        right_color=C_GOLD,
        footer_note="🔐 **ClickHouse 26.8 Docker Gotcha:** ถ้าไม่ตั้ง `CLICKHOUSE_USER`, `default-user.xml` จะล็อกไว้เฉพาะ `127.0.0.1`! และควรใส่ `<secret>` ใน `<remote_servers>`",
        notes="เล่าจากของจริงที่เราเพิ่งเจอตอนเทสต์ Lab 4 บน 26.8: ลืมใส่ CLICKHOUSE_USER ทำให้ Distributed query ข้ามโหนดติด Code 516 AUTHENTICATION_FAILED",
    )

    # ================= M11 / Lab 4 =================
    add_section_slide(
        prs,
        module_code="M11",
        title="Lab 4 — Deploy Cluster 2×2 + Keeper 3 โหนด",
        time_str="Day 2 · 10:20–11:15 (55 นาที · Hands-On + Failover Drill)",
        objective="รัน Cluster 2 Shard × 2 Replica + Keeper 3 โหนด, สร้างตาราง `ON CLUSTER`, ตั้ง Setting 3 ระดับ และทดสอบ **Replica Failover** ได้จริง",
        notes="ให้ผู้เรียนปิด single-node (`make down-1`) ก่อนเปิดคลัสเตอร์ (`make up-cluster`) เพื่อไม่ให้พอร์ต 8123/9000 ชนกัน",
    )

    add_code_slide(
        prs,
        kicker="M11 · Cluster Topology (cluster-2x2.xml)",
        title="ผัง Cluster 2×2 + Macros แยกตัวตนแต่ละโหนด",
        subtitle="ทั้ง 4 โหนด (`ch-s1-r1`, `ch-s1-r2`, `ch-s2-r1`, `ch-s2-r2`) ใช้ไฟล์ `cluster-2x2.xml` เดียวกันผ่าน env `SHARD`/`REPLICA`",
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
        takeaway="⚙️ **Keeper 3 โหนด:** `keeper-1`, `keeper-2`, `keeper-3` คุย Raft กันที่พอร์ต `9234` และรับ ClickHouse client ที่พอร์ต `9181`",
        notes="ชี้ให้เห็นความฉลาดของ `from_env` ใน `<macros>` ทำให้ไม่ต้องก๊อปไฟล์ config 4 ไฟล์แยกกัน",
    )

    add_lab_slide(
        prs,
        kicker="M11 · Hands-On Lab 4",
        title="Lab 4 — Cluster 2×2, Setting 3 ระดับ & Failover Drill",
        duration="55 นาที",
        command="make down-1 && make up-cluster && make lab4",
        steps=[
            "ตรวจความพร้อมด้วย `system.clusters`, `system.zookeeper` และ `system.macros` บน `ch-s1-r1`",
            "สร้าง `shopflow.events_local` (`ReplicatedMergeTree`) และ `events_dist` (`Distributed`) `ON CLUSTER cluster_2x2`",
            "Insert 200,000 แถวผ่าน `events_dist` ด้วย `SETTINGS insert_distributed_sync = 1` แล้วดูการกระจาย 2 Shard",
            "ทดสอบ Setting 3 ระดับ (`default` → `SET max_threads = 2` → `SETTINGS max_threads = 1`)",
            "**Failover Drill (Demo #7):** `docker stop ch-s1-r2` → insert เพิ่ม → `docker start ch-s1-r2` → ดู `system.replicas` catch up",
        ],
        expected=[
            "ข้อมูลกระจาย ~100k ต่อ Shard และ `count()` จาก `events_dist` = **200,000 แถว**",
            "`max_threads` 3 ระดับแสดง `auto(8)` → `2` → `1` ตามลำดับ precedence",
            "`system.replicas`: `is_readonly = 0`, `absolute_delay = 0`, `queue_size = 0`",
            "หลัง `ch-s1-r2` กลับมา ข้อมูลตามทันอัตโนมัติโดยไม่ต้องซิงก์มือ",
        ],
        notes="อธิบายด้วยว่าทำไมต้องใส่ `insert_distributed_sync = 1`: เพราะค่า default ของ Distributed insert เป็น async (ส่งลง shard ปลายทางใน background)",
    )

    # ================= M09 =================
    add_section_slide(
        prs,
        module_code="M09",
        title="Managing Data: Partition, TTL & Native Backup",
        time_str="Day 2 · 11:15–11:45 (30 นาที · Demo + Lab 7 Homework)",
        objective="ตั้งค่า **TTL (`ttl_only_drop_parts = 1`)**, จัดการ Partition และใช้ **Native `BACKUP`/`RESTORE`** ได้อย่างปลอดภัย",
        notes="เชื่อมจาก M02 เรื่อง PARTITION BY — ตอนนี้จะได้เห็นประโยชน์จริงของ Partition ในการลบข้อมูลเก่าและ Backup",
    )

    add_bullets_slide(
        prs,
        kicker="M09 · Lifecycle & Backup",
        title="คุมขนาดดิสก์และสำรองข้อมูลระดับ Production",
        bullets=[
            "**Partition Management:** `DETACH` / `ATTACH` / `DROP PARTITION` ทำงานเกือบทันทีระดับ metadata (ไม่ rewrite part)",
            "**TTL (`ttl_only_drop_parts = 1`):** บังคับให้ลบเฉพาะเมื่อ **ทั้ง Part** หมดอายุ — ลด CPU/Disk I/O มหาศาลเทียบกับการ rewrite ทีละแถว",
            "**Tiered Storage (Concept):** ใช้ `TTL ... TO VOLUME 'cold'` ย้ายข้อมูลเก่าไป S3/HDD อัตโนมัติ *(ห้ามตั้ง S3 Lifecycle ลบไฟล์เองเด็ดขาด!)*",
            "**Native `BACKUP` / `RESTORE`:** รองรับ `File(...)`, `Disk(...)`, `S3(...)` — บน S3 รุ่น 26.8 ใช้ directory prefix หรือ `.tar.gz` (ไม่ใช้ `.zip`)",
        ],
        callout=("tip", "Homework · Lab 7 (`make lab7`)", "สร้าง `shopflow.events_ttl` (TTL 15 วัน) → `BACKUP TABLE` → `RESTORE` เป็น `events_restored` ยืนยันครบ **99,698 แถว**เท่ากัน"),
        notes="ย้ำคำเตือนสำคัญเรื่อง Tiered Storage: ห้ามตั้ง S3 Object Lifecycle rule ลบไฟล์ใต้ถุน ClickHouse เอง เพราะ metadata จะพัง ให้ใช้ TTL ของ ClickHouse เท่านั้น",
    )

    # ================= Lab 5 (M07 Execution) =================
    add_lab_slide(
        prs,
        kicker="M07 · Hands-On Lab 5 (Day 2 · 11:45–12:45)",
        title="Lab 5 — Real-Time Materialized View Pipeline",
        duration="60 นาที",
        command="make down-cluster && make up-1 && make setup && make lab5",
        steps=[
            "สร้าง `shopflow.mv_raw_events` (`TTL 30 DAY`, `ttl_only_drop_parts = 1`) และ `shopflow.hourly_revenue` (`AggregatingMergeTree`)",
            "ใส่ข้อมูลเก่า 50,000 แถว (< 15 วันก่อน) เข้า `mv_raw_events` **ก่อน** สร้าง MV",
            "สร้าง `shopflow.mv_hourly_revenue` (ไม่ใช้ `POPULATE`!) แล้วใส่ข้อมูลใหม่ 50,000 แถว → MV ทำงานอัตโนมัติ",
            "**Backfill:** `INSERT INTO hourly_revenue SELECT ... WHERE event_time < now() - INTERVAL 15 DAY`",
            "รัน `checkpoint.sql` เทียบ `from_raw` กับ `from_mv` (`sum`, `uniqMerge`)",
        ],
        expected=[
            "ก่อน Backfill: `from_mv` จะมีแค่ครึ่งหลัง (พิสูจน์ว่า MV ไม่ย้อนอ่านข้อมูลเก่า)",
            "หลัง Backfill: `from_raw` และ `from_mv` **ตรงกันเป๊ะ**: **99,529** orders · **94,804** buyers · **52,086,337** revenue",
            "อธิบายได้ว่าทำไม `revenue` ต้องเป็น `SimpleAggregateFunction(sum, Decimal(38, 2))`",
        ],
        notes="Lab 5 จบตอน 12:45 แล้วพักกลางวัน 45 นาที (12:45–13:30) ใครเสร็จเร็วให้ทำ Stretch เรื่องเปรียบเทียบเวลา query บน raw vs hourly_revenue",
    )

    # ================= M12 =================
    add_section_slide(
        prs,
        module_code="M12",
        title="Operating, Monitoring & Incident Drill",
        time_str="Day 2 · 13:30–14:50 (Operating 35m + Lab 6 Incident Drill 45m)",
        objective="อ่าน `system.*` tables และ Prometheus metrics เพื่อวินิจฉัยและแก้ **4 อาการยอดฮิตใน Production** ได้อย่างถูกต้อง",
        notes="นี่คือช่วงที่มีคุณค่าสูงสุดของ Day 2 — เอาความรู้ทั้งหมดตั้งแต่วันแรกมาใช้แก้เหตุการณ์จริง",
    )

    add_table_slide(
        prs,
        kicker="M12 · Observability Cheat Sheet",
        title="เกิดปัญหาต้องเปิด `system.*` ตารางไหนก่อน?",
        headers=["อาการที่เจอ", "System Table หลัก", "คอลัมน์ที่ต้องดู", "Prometheus / Action"],
        rows=[
            ["Insert ช้า / Error `Too many parts`", "`system.parts` · `system.merges`", "`active`, `count()`, `progress`", "เช็ก merges หยุดไหม / เปลี่ยนเป็น batch"],
            ["Query ตาย `MEMORY_LIMIT_EXCEEDED`", "`system.query_log` · `system.processes`", "`exception_code = 241`, `memory_usage`", "ลด `max_threads` / `grace_hash` / `KILL QUERY`"],
            ["`ALTER UPDATE/DELETE` ค้างไม่จบ", "`system.mutations`", "`is_done = 0`, `parts_to_do`, `latest_fail_reason`", "เช็ก merges / `KILL MUTATION`"],
            ["ข้อมูล Replica ไม่ตรง / ดีเลย์", "`system.replicas` · `replication_queue`", "`is_readonly`, `absolute_delay`, `queue_size`", "เช็ก Keeper / `SYSTEM START FETCHES`"],
        ],
        col_widths=[2.8, 2.7, 3.2, 3.13],
        footnote="📊 **Prometheus Endpoint:** พอร์ต `:9363/metrics` (**ปิดไว้เป็น default** ใน `config.xml` — ต้องเปิดเองดูตัวอย่างใน `compose/config/prometheus.xml`)",
        notes="ให้ผู้เรียนจำตารางนี้เป็น Playbook ติดตัวไปทำงานจริงเลย",
    )

    add_lab_slide(
        prs,
        kicker="M12 · Hands-On Lab 6 (45 นาที)",
        title="Lab 6 — Incident Drill (4 เคสจำลอง Production)",
        duration="45 นาที",
        command="make seed-incidents   (และ make seed-incidents-cluster สำหรับ Case 4)",
        steps=[
            "**Case 1 (Too Many Parts):** หาว่าทำไม `incidents.too_many_parts` มี 60 parts → แก้โดย **ห้ามรัน `OPTIMIZE FINAL`**",
            "**Case 2 (OOM):** หา query ต้นเหตุ (`exception_code = 241`) ใน `system.query_log` และเสนอวิธีแก้",
            "**Case 3 (Stuck Mutation):** ตรวจ `system.mutations` ว่าทำไม `incidents.stuck_mutation` ค้าง `is_done = 0`",
            "**Case 4 (Replica Lag บน Cluster):** ตรวจ `system.replicas` บน `ch-s1-r2` (`queue_size = 1`) แล้วแก้ด้วย `SYSTEM START FETCHES`",
        ],
        expected=[
            "Case 1: สั่ง `SYSTEM START MERGES incidents.too_many_parts` → part ยุบลงเอง",
            "Case 2: ชี้ `query_id`, `memory_usage` (`~8.89 MiB`) และ `groupArray` ที่กิน RAM",
            "Case 3: สั่ง `SYSTEM START MERGES` หรือ `KILL MUTATION` จน `is_done = 1`",
            "Case 4: สั่ง `SYSTEM START FETCHES incidents.repl_lag` → `queue_size` ลดเหลือ `0`",
        ],
        notes="แบ่งผู้เรียนเป็นคู่ สลับบทบาท Query Owner / Cluster Owner และให้วินิจฉัยก่อนดูเฉลยใน `labs/06-incident-drill/solution.sql`",
    )

    # ================= Production Readiness =================
    add_bullets_slide(
        prs,
        kicker="M12 · Production Readiness (15:05–15:30)",
        title="Checklist ก่อนขึ้น Production & Rolling Upgrade Order",
        bullets=[
            "**HA Topology:** เริ่มจาก **1 Shard × 2–3 Replicas + 3 Keepers** (แยก Keeper อยู่คนละเครื่อง/AZ กับ ClickHouse Server)",
            "**Rolling Upgrade Order (สำคัญมาก):** อัปเกรด **`clickhouse-server` ให้ครบทุกโหนดก่อน** แล้วค่อยอัปเกรด **`clickhouse-keeper`** (รองรับ compatibility ย้อนหลัง 1 ปี / 2 LTS)",
            "**Network & TLS Ports:** HTTPS `8443` · Native TLS `9440` · Inter-server `9010` · Keeper TLS `9281` · Raft TLS `9444`",
            "**Kubernetes:** รองรับ Official **ClickHouse Kubernetes Operator** (`ClickHouseCluster` + `KeeperCluster` CRDs)",
            "**5 Alerts ขั้นต่ำ:** Active Parts สูง · Replica `is_readonly = 1` · `absolute_delay` สูง · Keeper Latency/Down · Disk > 80%",
        ],
        callout=("warn", "อย่าลืมทดสอบ Restore!", "Backup ที่ไม่เคยลอง `RESTORE` = ยังไม่มี Backup — ต้องซ้อม Restore เป็นรอบๆ เสมอ"),
        notes="ย้ำลำดับ Rolling Upgrade (server ก่อน keeper) และกติกาห้าม downgrade หลังเปิดฟีเจอร์ storage format ใหม่ (เช่น Packed Storage)",
    )

    # ================= Quiz & Capstone =================
    add_table_slide(
        prs,
        kicker="Final Assessment (15:30–16:00)",
        title="Quiz 10 ข้อ (Trade-Off Scenarios) — วัดความเข้าใจระดับ Production",
        headers=["#", "โจทย์สถานการณ์", "ประเด็นที่วัด"],
        rows=[
            ["1–2", "เลือก OLAP vs OLTP & ออกแบบ `ORDER BY` ให้ Query หลัก", "M00, M02"],
            ["3–4", "แอปยิง 5,000 events/s ทีละแถว & จัดการ Duplicate จาก Kafka", "M01, M03"],
            ["5–6", "JOIN ตาราง 100M × 50M จน OOM & รายงาน `LEFT JOIN` ได้ `0` แทน `NULL`", "M05"],
            ["7–8", "ต้องแก้ข้อมูล 30% ของตาราง vs สร้าง Dashboard รายชั่วโมงให้ตอบ < 200ms", "M06, M07"],
            ["9–10", "ออกแบบ HA Cluster (Keeper กี่ตัว?) & แก้ `Too many parts` + Rolling Upgrade", "M08, M12"],
        ],
        col_widths=[1.0, 8.63, 2.2],
        footnote="ดูโจทย์เต็ม 10 ข้อพร้อมเฉลยละเอียดสำหรับผู้สอนได้ใน `teaching/day-2/M12-operating.md`",
        notes="ใช้เวลา 15 นาทีทำ Quiz + 10 นาทีเฉลยแบบอภิปรายเหตุผล (เน้น 'ทำไมถึงเลือกอันนี้' ไม่ใช่ท่องจำ)",
    )

    add_two_col_slide(
        prs,
        kicker="Take-Home Capstone (90 นาที)",
        title="Capstone & Rubric — นำกลับไปต่อยอดกับงานจริง",
        left_title="สิ่งที่ส่ง (6 รายการ)",
        left_items=[
            "1. **Schema (`CREATE TABLE`)** + เหตุผล `ORDER BY`/`PARTITION BY`/Types",
            "2. **Ingestion Pipeline** (Batch + Streaming & แผนจัดการ Duplicate)",
            "3. **Analytical Queries 3 ข้อ** พร้อมผล `EXPLAIN indexes = 1`",
            "4. **Materialized View 1 ตัว** (`-State`/`-Merge`) + แผน Backfill",
            "5. **Ops Plan 1 หน้า** (TTL, Backup, 5 Alerts) + **Trade-off Memo**",
        ],
        right_title="Rubric ประเมินผล 4 ด้าน",
        right_items=[
            "**40% Correctness:** ผลลัพธ์ตรง, ใช้ `-Merge`/`FINAL`/Dedup ถูกต้อง",
            "**25% Performance Reasoning:** อธิบาย `read_rows`, granule, RAM ได้มีหลักฐาน",
            "**20% Operability:** มีแผน TTL, Backup/Restore, Monitoring, HA ชัดเจน",
            "**15% Communication:** อธิบาย Trade-off ให้ทั้งทีม Dev และ Ops เข้าใจได้",
        ],
        left_color=C_BLUE,
        right_color=C_GREEN,
        footer_note="🎉 **ขอบคุณทุกท่านครับ!** Q&A & ช่วง Buffer (16:00–16:30) — พร้อมตอบคำถามและช่วยออกแบบเคสจริงของแต่ละทีม",
        notes="ปิดคอร์สอย่างสวยงาม เปิดช่วง Q&A 16:00–16:30 สำหรับคนที่อยากปรึกษาเคสของบริษัทตัวเอง",
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    save_presentation(prs, out_path)
    print(f"Saved {out_path} ({len(prs.slides)} slides)")


if __name__ == "__main__":
    build_day2(Path(__file__).parent / "day-2.pptx")
