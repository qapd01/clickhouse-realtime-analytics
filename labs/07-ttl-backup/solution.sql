-- Lab 07: TTL & Native Backup (Solution)
CREATE DATABASE IF NOT EXISTS lab07;

DROP TABLE IF EXISTS lab07.logs;

CREATE TABLE lab07.logs
(
    event_time DateTime,
    level      LowCardinality(String),
    message    String
)
ENGINE = MergeTree
PARTITION BY toYYYYMMDD(event_time)
ORDER BY (level, event_time)
TTL event_time + INTERVAL 7 DAY DELETE
SETTINGS ttl_only_drop_parts = 1;

INSERT INTO lab07.logs
SELECT
    now() - (number * 3600),
    arrayElement(['INFO', 'WARN', 'ERROR'], (number % 3) + 1),
    concat('log_', toString(number))
FROM numbers(500);

-- Local File backup (.zip works on local disk; on S3 in 26.8 use a directory prefix or .tar.gz, not .zip)
BACKUP TABLE lab07.logs TO File('lab07_logs_backup.tar.gz');
