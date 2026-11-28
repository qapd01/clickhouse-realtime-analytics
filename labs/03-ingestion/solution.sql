-- Lab 03: Batch + Streaming Ingest (Solution)
CREATE DATABASE IF NOT EXISTS lab03;

CREATE TABLE IF NOT EXISTS lab03.events_stream
(
    event_time DateTime,
    user_id    UInt64,
    event_type LowCardinality(String)
)
ENGINE = MergeTree
ORDER BY (event_type, event_time);

CREATE TABLE IF NOT EXISTS lab03.kafka_events
(
    event_time DateTime,
    user_id    UInt64,
    event_type String
)
ENGINE = Kafka
SETTINGS
    kafka_broker_list = 'redpanda:9092',
    kafka_topic_list = 'events',
    kafka_group_name = 'ch_lab03_group',
    kafka_format = 'JSONEachRow';

CREATE MATERIALIZED VIEW IF NOT EXISTS lab03.mv_kafka_to_events
TO lab03.events_stream
AS SELECT
    event_time,
    user_id,
    event_type
FROM lab03.kafka_events;
