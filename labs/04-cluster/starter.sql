-- Lab 04: Cluster 2x2 + Keeper 3 โหนด + ตั้ง Setting 3 ระดับ (ShopFlow)
-- รันบน `ch-s1-r1` หลังจาก `make up-cluster`

-- TODO 1: ตรวจว่า cluster_2x2 และ Keeper พร้อม (system.clusters, system.zookeeper)
-- TODO 2: สร้าง database shopflow และตาราง events_local (ReplicatedMergeTree) ON CLUSTER cluster_2x2
-- TODO 3: สร้างตาราง events_dist (Distributed, sharding key = cityHash64(user_id)) ON CLUSTER cluster_2x2
-- TODO 4: Insert ข้อมูล 200,000 แถวผ่าน events_dist แล้วเช็คการกระจายข้าม shard (shardNum(), hostName())
-- TODO 5 (วัดผล M10): ลองตั้ง max_threads ที่ระดับ session (SET) และระดับ query (SETTINGS) แล้วเทียบค่าใน system.settings
-- TODO 6: ทดสอบ failover โดย docker stop ch-s1-r2 -> insert เพิ่ม -> docker start ch-s1-r2 -> ดู system.replicas
