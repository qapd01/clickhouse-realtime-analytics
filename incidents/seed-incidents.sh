#!/usr/bin/env bash
set -euo pipefail

# Seed 4 incident scenarios for Lab 06
# Usage:
#   bash incidents/seed-incidents.sh ch-single
#   bash incidents/seed-incidents.sh ch-s1-r1 --with-replica-lag
CONTAINER="${1:-ch-single}"
WITH_REPLICA_LAG="${2:-}"

echo "Seeding incidents on container: $CONTAINER"

# Case 1: Many small parts (merges stopped + 60 single-row inserts)
docker exec -i "$CONTAINER" clickhouse-client --multiquery <<'SQL'
CREATE DATABASE IF NOT EXISTS incidents;

DROP TABLE IF EXISTS incidents.too_many_parts;
CREATE TABLE incidents.too_many_parts (id UInt64, ts DateTime)
ENGINE = MergeTree
ORDER BY id;
SYSTEM STOP MERGES incidents.too_many_parts;
SQL

for i in $(seq 1 60); do
  docker exec "$CONTAINER" clickhouse-client --query "INSERT INTO incidents.too_many_parts VALUES ($i, now())"
done
echo "[OK] Case 1 seeded: incidents.too_many_parts (60 active parts, merges stopped)"

# Case 2: Memory limit exceeded (recorded in system.query_log)
docker exec -i "$CONTAINER" clickhouse-client --multiquery <<'SQL' || true
SET max_memory_usage = 10000000;
SELECT
    number % 500000 AS k,
    groupArray(toString(number)) AS arr
FROM numbers(1000000)
GROUP BY k
FORMAT Null;
SQL
docker exec "$CONTAINER" clickhouse-client --query "SYSTEM FLUSH LOGS;"
echo "[OK] Case 2 seeded: MEMORY_LIMIT_EXCEEDED logged in system.query_log"

# Case 3: Stuck mutation (merges stopped before ALTER UPDATE)
docker exec -i "$CONTAINER" clickhouse-client --multiquery <<'SQL'
DROP TABLE IF EXISTS incidents.stuck_mutation;
CREATE TABLE incidents.stuck_mutation (id UInt64, status String)
ENGINE = MergeTree
ORDER BY id;

INSERT INTO incidents.stuck_mutation
SELECT number, 'pending' FROM numbers(10000);

SYSTEM STOP MERGES incidents.stuck_mutation;
ALTER TABLE incidents.stuck_mutation UPDATE status = 'done' WHERE id % 2 = 0 SETTINGS mutations_sync = 0;
SQL
echo "[OK] Case 3 seeded: incidents.stuck_mutation (async mutation stuck in system.mutations)"

# Case 4: Replica lag (cluster-2x2 only)
if [[ "$WITH_REPLICA_LAG" == "--with-replica-lag" ]]; then
  docker exec -i "$CONTAINER" clickhouse-client --multiquery <<'SQL'
CREATE DATABASE IF NOT EXISTS incidents ON CLUSTER cluster_2x2;
DROP TABLE IF EXISTS incidents.repl_lag ON CLUSTER cluster_2x2 SYNC;
CREATE TABLE incidents.repl_lag ON CLUSTER cluster_2x2 (id UInt64, payload String)
ENGINE = ReplicatedMergeTree('/clickhouse/tables/{shard}/incidents_repl_lag', '{replica}')
ORDER BY id;
SQL
  docker exec ch-s1-r2 clickhouse-client --query "SYSTEM STOP FETCHES incidents.repl_lag;"
  docker exec "$CONTAINER" clickhouse-client --query "INSERT INTO incidents.repl_lag SELECT number, repeat('x', 50) FROM numbers(50000);"
  echo "[OK] Case 4 seeded: ch-s1-r2 fetches stopped -> check system.replicas on ch-s1-r2"
else
  echo "[SKIP] Case 4 (replica lag) requires cluster-2x2: run 'make seed-incidents-cluster'"
fi
