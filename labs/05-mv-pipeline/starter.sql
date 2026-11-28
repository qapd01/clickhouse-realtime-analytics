-- Lab 05: Materialized View Real-time Pipeline (Starter)
CREATE DATABASE IF NOT EXISTS lab05;

-- TODO: 1. Create raw table lab05.raw_events
-- TODO: 2. Create aggregate table lab05.hourly_stats using AggregatingMergeTree
-- TODO: 3. Create Materialized View lab05.mv_hourly_stats TO lab05.hourly_stats
-- TODO: 4. Insert test data into raw_events and query hourly_stats with -Merge combinators
