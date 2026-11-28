-- Lab 03: Batch + Streaming Ingest (Starter)
CREATE DATABASE IF NOT EXISTS lab03;

-- TODO: 1. Create target MergeTree table lab03.events_stream
-- TODO: 2. Create Kafka engine table lab03.kafka_events (broker: redpanda:9092, topic: events, format: JSONEachRow)
-- TODO: 3. Create Materialized View lab03.mv_kafka_to_events
