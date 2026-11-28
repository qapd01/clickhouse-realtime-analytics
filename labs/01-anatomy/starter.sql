-- Lab 01: Single-node anatomy & part explosion (Starter)
CREATE DATABASE IF NOT EXISTS lab01;

-- TODO: Create table lab01.events with MergeTree
-- Columns: event_time DateTime, user_id UInt64, event_type LowCardinality(String), payload String
-- ORDER BY (event_type, user_id, event_time)

-- TODO: Insert 1,000,000 synthetic rows in 1 batch using numbers(1000000)

-- TODO: Inspect system.parts for lab01.events
