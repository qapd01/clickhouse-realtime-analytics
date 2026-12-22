# การตรวจสอบกับ ClickHouse Documentation

วันที่ตรวจ: 26 พ.ย. 2026 · แหล่งอ้างอิง: clickhouse.com/docs (markdown) + source code บน GitHub

## ตรวจแล้ว — ยืนยันตรงกับ docs/source

| ข้อความในไฟล์ | ค่าจริง | แหล่ง |
|---|---|---|
| `index_granularity` default | `8192` | `MergeTreeSettings.cpp` (GitHub master) |
| `parts_to_throw_insert` default | `3000` ต่อ partition (ไม่ใช่ ~300) | `MergeTreeSettings.cpp` |
| `parts_to_delay_insert` default | `1000` | `MergeTreeSettings.cpp` |
| เงื่อนไข "too many parts" | ทำงานเมื่อ part เฉลี่ยเล็กกว่า `max_avg_part_size_for_too_many_parts` | `MergeTreeSettings.cpp` |
| `join_use_nulls` default | `0` (เติม default value ไม่ใช่ NULL) | docs: reference/settings/session-settings/join |
| Lightweight `DELETE` | เขียน mask `_row_exists`, ยังเป็น mutation, แถวจริงหายตอน merge | docs: sql-reference/statements/delete |
| `lightweight_deletes_sync` | มีจริง ใช้ควบคุมการรอ | docs: sql-reference/statements/delete |
| `BACKUP ... TO Disk(...)` | syntax ถูก (`BACKUP TABLE x TO Disk('backups','1.zip')`) | docs: operations/backup/overview |
| BACKUP/RESTORE มีตั้งแต่ | 22.8 | docs: operations/backup/overview (ตัวอย่าง error จาก 22.8.2) |
| Prometheus endpoint | `:9363/metrics` แต่ **ปิดไว้ใน config.xml** ต้องเปิด block `<prometheus>` เอง | `programs/server/config.xml` |
| Distributed engine ไม่เก็บ data | ถูก | docs: engines/table-engines/special/distributed |
| `ReplicatedMergeTree` ใช้ Keeper | ถูก | docs: engines/.../replication |
| Adaptive index granularity | `index_granularity_bytes` default `10485760` (10 MiB), `.mrk` / `.mrk2` / `.mrk3` | docs: guides/clickhouse/data-modelling/sparse-primary-indexes |
| Wide vs Compact part | ถ้า bytes หรือ rows < `min_bytes_for_wide_part` / `min_rows_for_wide_part` → Compact, อื่น ๆ → Wide | docs: knowledge-base/data-management/understanding-part-types-and-storage-formats |
| Packed Storage (v25.10+) | Opt-in (`min_bytes/rows/level_for_full_part_storage` default `0` = Full); ห้าม downgrade หลังใช้ | docs: knowledge-base/data-management/understanding-part-types-and-storage-formats |
| Vertical Merge | `enable_vertical_merge_algorithm = 1`, `vertical_merge_algorithm_min_rows_to_activate = 131072` | docs: reference/settings/merge-tree-settings/vertical-merge |
| Compression Codecs (`ALP`, `ZXC`, `DoubleDelta`, `T64`) | มีจริงตาม docs (`ALP` สำหรับ Float, `ZXC` asymmetric, `DoubleDelta`/`T64` เฉพาะทาง) | docs: reference/statements/create/table/codec |
| Docker Hub version ล่าสุด (28 พ.ย. 2026) | **`26.8` (LTS)** และ `26.9` (ปรับ `compose/` จาก `25.8` → `26.8` แล้ว; `v26.11`/`v26.12` ในไฟล์ Deep Research ยังไม่มี image บน Docker Hub) | Docker Hub `clickhouse/clickhouse-server` & `clickhouse-keeper` |
| `JSON` data type | Production-ready ตั้งแต่ **`25.3`**; parse ตอน `INSERT` และเก็บ subcolumn แบบ columnar แท้ | docs: sql-reference/data-types/newjson |
| `CoalescingMergeTree` | เปิดตัวใน **`25.6`**; รวมแถวที่ sorting key เดียวกันโดยเก็บค่าที่ไม่ใช่ `NULL` ล่าสุดของแต่ละคอลัมน์ | docs: engines/table-engines/mergetree-family/coalescingmergetree |
| Lightweight `UPDATE` (Patch Parts) | `UPDATE t SET ... WHERE ...` เขียน patch parts, เห็นผลทันทีใน `SELECT`, `enable_lightweight_update = 1` (default), บังคับรวมด้วย `ALTER TABLE ... APPLY PATCHES` | docs: sql-reference/statements/update |
| `text` Inverted Index | `ADD INDEX ... TYPE text(tokenizer = splitByNonAlpha)` ใช้กับ `hasToken`, `hasAllTokens`, `hasAnyTokens`, `hasPhrase` | docs: engines/table-engines/mergetree-family/mergetree (text index) |
| Refreshable Materialized Views (RMV) | `CREATE MATERIALIZED VIEW ... REFRESH EVERY ...`, สั่งรันด้วย `SYSTEM REFRESH VIEW`, ตรวจใน `system.view_refreshes` (ต้องใช้ `Atomic`/`Replicated` DB) | docs: sql-reference/statements/create/view (refreshable) |
| `insert_deduplication_token` | ระบุ custom token ต่อ partition ใน `ReplicatedMergeTree` เพื่อ retry batch ได้อย่าง idempotent แม้มี `now()` | docs: operations/settings/settings (`insert_deduplication_token`) |
| `Query Condition Cache` | เพิ่มใน `25.3`, `use_query_condition_cache = 1` (default), ตรวจใน `system.query_condition_cache` (ควรปิดเวลา benchmark/เดโม `EXPLAIN`) | docs: operations/query-condition-cache |
| `ASOF JOIN` & `grace_hash` | `ASOF JOIN` สำหรับจับคู่ค่าใกล้เคียงบน time-series; `grace_hash` เป็น disk-spilling join algorithm (หมายเหตุ: `ASOF` ไม่รองรับ spilling บางแบบ) | docs: sql-reference/statements/select/join |
| `SharedMergeTree` | Engine ของ ClickHouse Cloud แยก storage (S3/GCS/Azure) กับ compute, leaderless replication ผ่าน Keeper | docs: cloud/reference/shared-merge-tree |
| Official ClickHouse Kubernetes Operator | `clickhouse-operator` ทางการ รองรับ `ClickHouseCluster` และ `KeeperCluster` CRDs (เพิ่มจาก Altinity operator) | docs: clickhouse-operator |
| Mark files (Wide vs Compact) | Wide Part ใช้ `.mrk` / `.mrk2` (adaptive); Compact Part ใช้ `.mrk3` | docs: guides/clickhouse/data-modelling/sparse-primary-indexes |
| Lightweight `UPDATE` (Patch Parts) prerequisites & limits | ต้องเปิด `enable_block_number_column = 1`, `enable_block_offset_column = 1`; คุ้มเฉพาะแก้ ≤ ~10%, นับรวม part limit, และ Skipping Index/Projections ไม่ถูกใช้ระหว่างมี patch part ค้าง | docs: sql-reference/statements/update |
| Rolling Upgrade Order | อัปเกรด `clickhouse-server` ให้ครบทั้งคลัสเตอร์ก่อน แล้วค่อยพิจารณาอัปเกรด `clickhouse-keeper` + กฎ compatibility 1 ปี (2 LTS) | docs: operations/upgrade |
| TLS Ports บน Production | HTTPS `8443`, Native TLS `9440`, Inter-server replication HTTPS `9010`, Keeper client TLS `9281`, Keeper Raft TLS `9444` | docs: guides/sre/network-ports |
| `OPTIMIZE TABLE` กับ `Too many parts` | ห้ามใช้ `OPTIMIZE TABLE ... FINAL` แก้ `Too many parts` — ซ้ำเติม I/O และ merge backlog | docs: knowledge-base/troubleshooting/too-many-parts |

## ยังไม่ได้ตรวจ (ใช้ด้วยความระวัง)

- `TTL ... TO VOLUME` syntax และ `move_factor` — โครงถูก แต่ตัวอย่างใน lab ยังไม่ได้รันจริง
- ตัวเลข capacity planning (compression ratio, merge headroom) — เป็น heuristic ไม่ใช่ค่าคงที่จาก docs
- ฟีเจอร์ที่อ้างถึง `v26.11`/`v26.12` ในไฟล์ Deep Research — ยังไม่อ้างอิงในคอร์สเพราะ Docker target คือ `26.8` (LTS)

## ทดสอบบนเครื่องจริง

- ทดสอบแล้ววันที่ 29 พ.ย. 2026 บน Docker `29.9.2` + ClickHouse `26.8.49.6` LTS
- ผ่านครบทั้ง `compose/single-node.yml` (Lab 0, 1, 2, 3, 5, 6, 7) และ `compose/cluster-2x2.yml` (Lab 4 + Incident Case 4 replica lag)
- บั๊กที่พบและแก้แล้ว:
  1. `compose/single-node.yml`: ลบ mount `../data:ro` ใต้ `/var/lib/clickhouse` ที่ทำให้ entrypoint `chown` ล้มเหลว
  2. `labs/03-ingestion/solution.sql`: ครอบ `UNION ALL` ด้วย subquery ก่อน `ORDER BY mode, status`
  3. `labs/05-mv-pipeline/solution.sql`: ใช้ `SimpleAggregateFunction(sum, Decimal(38, 2))` ตาม return type ของ `sum(Decimal)`
  4. `compose/cluster-2x2.yml` & `compose/config/cluster-2x2.xml`: ตั้ง `CLICKHOUSE_USER=default` + `CLICKHOUSE_DEFAULT_ACCESS_MANAGEMENT=1` และเพิ่ม `<secret>` ใน `<cluster_2x2>` (26.8 default-user ล็อกไว้เฉพาะ `127.0.0.1`)
  5. `labs/04-cluster/solution.sql`: เพิ่ม `SETTINGS insert_distributed_sync = 1` ใน `INSERT INTO events_dist`

## วิธีอัปเดตไฟล์นี้

ทุกครั้งที่แก้ตัวเลขหรือพฤติกรรมใน `teaching/` ให้เพิ่มแถวในตารางแรกพร้อม URL ของหน้าที่ใช้ยืนยัน
