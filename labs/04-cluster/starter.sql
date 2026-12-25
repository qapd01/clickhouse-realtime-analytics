-- Lab 04: Cluster 2x2 + Keeper 3 โหนด + ตั้ง Setting 3 ระดับ (ShopFlow)
-- รันบน `ch-s1-r1` (`http://localhost:8123/play` หรือ `docker exec -it ch-s1-r1 clickhouse-client`)

-- TODO 1: ตรวจว่า cluster_2x2 และ Keeper พร้อม
SELECT cluster, shard_num, replica_num, host_name, port
FROM system.clusters WHERE cluster = 'cluster_2x2';

SELECT name FROM system.zookeeper WHERE path = '/';

-- TODO 2: สร้าง database shopflow และตาราง events_local (ReplicatedMergeTree) ON CLUSTER cluster_2x2
CREATE DATABASE IF NOT EXISTS shopflow ON CLUSTER cluster_2x2;

DROP TABLE IF EXISTS shopflow.events_dist ON CLUSTER cluster_2x2 SYNC;
DROP TABLE IF EXISTS shopflow.events_local ON CLUSTER cluster_2x2 SYNC;

CREATE TABLE shopflow.events_local ON CLUSTER cluster_2x2
(
    event_time DateTime,
    user_id    UInt32,
    product_id UInt32,
    event_type LowCardinality(String),
    device     LowCardinality(String),
    country    LowCardinality(String),
    amount     Decimal(10, 2)
)
ENGINE = /* TODO: ReplicatedMergeTree('/clickhouse/tables/{shard}/shopflow/events_local', '{replica}') */
PARTITION BY toYYYYMM(event_time)
ORDER BY (event_type, toDate(event_time), user_id);

-- TODO 3: สร้างตาราง events_dist (Distributed, sharding key = cityHash64(user_id)) ON CLUSTER cluster_2x2
-- CREATE TABLE shopflow.events_dist ON CLUSTER cluster_2x2
-- AS shopflow.events_local
-- ENGINE = Distributed(cluster_2x2, shopflow, events_local, cityHash64(user_id));

-- TODO 4: Insert ข้อมูล 200,000 แถวผ่าน events_dist (ใส่ SETTINGS insert_distributed_sync = 1)
--         แล้วเช็คการกระจายข้าม shard ด้วย SELECT shardNum(), hostName(), count() FROM shopflow.events_dist GROUP BY 1, 2;

-- TODO 5 (วัดผล M10 — รันใน clickhouse-client terminal เพื่อเก็บ session!):
--         เช็ค default max_threads -> SET max_threads = 2 -> เช็คซ้ำ -> เช็คพร้อม SETTINGS max_threads = 1

-- TODO 6 (Failover Drill):
--         docker stop ch-s1-r2 -> insert เพิ่มเข้า events_dist -> docker start ch-s1-r2
--         -> ตรวจ system.replicas (is_readonly = 0, queue_size = 0) และ count() ที่ ch-s1-r2 (ต้องตามทันเอง!)
