-- Lab 04: Cluster 2x2 + Keeper (Starter)
-- Run against ch-s1-r1 (port 9000)

-- TODO: 1. Create database lab04 ON CLUSTER cluster_2x2
-- TODO: 2. Create ReplicatedMergeTree table lab04.events_local ON CLUSTER cluster_2x2
-- TODO: 3. Create Distributed table lab04.events_dist ON CLUSTER cluster_2x2
-- TODO: 4. Insert data into lab04.events_dist and check shard distribution
