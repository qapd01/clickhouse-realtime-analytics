@echo off
setlocal enabledelayedexpansion

REM Windows helper script (equivalent to Makefile — no make/bash/ExecutionPolicy required)
REM Usage: run.bat <command>   (or .\run.bat <command> in PowerShell)

if "%~1"=="" goto :help

set "CMD=%~1"

if /I "%CMD%"=="up-1" goto :up1
if /I "%CMD%"=="up-streaming" goto :up_streaming
if /I "%CMD%"=="down-1" goto :down1
if /I "%CMD%"=="up-cluster" goto :up_cluster
if /I "%CMD%"=="down-cluster" goto :down_cluster
if /I "%CMD%"=="setup" goto :setup
if /I "%CMD%"=="client" goto :client
if /I "%CMD%"=="lab1" goto :lab1
if /I "%CMD%"=="lab2" goto :lab2
if /I "%CMD%"=="lab3" goto :lab3
if /I "%CMD%"=="lab4" goto :lab4
if /I "%CMD%"=="lab5" goto :lab5
if /I "%CMD%"=="lab6" goto :lab6
if /I "%CMD%"=="lab7" goto :lab7
if /I "%CMD%"=="seed-incidents" goto :seed_incidents
if /I "%CMD%"=="seed-incidents-cluster" goto :seed_incidents_cluster
if /I "%CMD%"=="slides" goto :slides
goto :help

:up1
docker compose -f compose/single-node.yml up -d
echo ClickHouse Play UI: http://localhost:8123/play
exit /b %errorlevel%

:up_streaming
docker compose -f compose/single-node.yml --profile streaming up -d
echo ClickHouse Play UI: http://localhost:8123/play
exit /b %errorlevel%

:down1
docker compose -f compose/single-node.yml --profile streaming down -v
exit /b %errorlevel%

:up_cluster
docker compose -f compose/cluster-2x2.yml up -d
echo Cluster Play UI: http://localhost:8123/play (s1-r1) .. http://localhost:8126/play (s2-r2)
exit /b %errorlevel%

:down_cluster
docker compose -f compose/cluster-2x2.yml down -v
exit /b %errorlevel%

:setup
docker exec -i ch-single clickhouse-client --multiquery < sql\00_setup.sql
exit /b %errorlevel%

:client
docker exec -it ch-single clickhouse-client
exit /b %errorlevel%

:lab1
docker exec -i ch-single clickhouse-client --multiquery < labs\01-anatomy\solution.sql || exit /b 1
docker exec -i ch-single clickhouse-client --multiquery < labs\01-anatomy\checkpoint.sql
exit /b %errorlevel%

:lab2
docker exec -i ch-single clickhouse-client --multiquery < labs\02-modeling\solution.sql || exit /b 1
docker exec -i ch-single clickhouse-client --multiquery < labs\02-modeling\checkpoint.sql
exit /b %errorlevel%

:lab3
docker exec -i ch-single clickhouse-client --multiquery < labs\03-ingestion\solution.sql || exit /b 1
docker exec -i ch-single clickhouse-client --multiquery < labs\03-ingestion\checkpoint.sql
exit /b %errorlevel%

:lab4
docker exec -i ch-s1-r1 clickhouse-client --multiquery < labs\04-cluster\solution.sql || exit /b 1
docker exec -i ch-s1-r1 clickhouse-client --multiquery < labs\04-cluster\checkpoint.sql
exit /b %errorlevel%

:lab5
docker exec -i ch-single clickhouse-client --multiquery < labs\05-mv-pipeline\solution.sql || exit /b 1
docker exec -i ch-single clickhouse-client --multiquery < labs\05-mv-pipeline\checkpoint.sql
exit /b %errorlevel%

:lab6
docker exec -i ch-single clickhouse-client --multiquery < labs\06-incident-drill\starter.sql
exit /b %errorlevel%

:lab7
docker exec -i ch-single clickhouse-client --multiquery < labs\07-ttl-backup\solution.sql || exit /b 1
docker exec -i ch-single clickhouse-client --multiquery < labs\07-ttl-backup\checkpoint.sql
exit /b %errorlevel%

:seed_incidents
call :do_seed ch-single no
exit /b %errorlevel%

:seed_incidents_cluster
call :do_seed ch-s1-r1 yes
exit /b %errorlevel%

:do_seed
set "TARGET=%~1"
set "WITH_LAG=%~2"
echo Seeding incidents on container: %TARGET%

REM Case 1: Many small parts (merges stopped + 60 single-row inserts)
docker exec %TARGET% clickhouse-client --multiquery --query "CREATE DATABASE IF NOT EXISTS incidents; DROP TABLE IF EXISTS incidents.too_many_parts; CREATE TABLE incidents.too_many_parts (id UInt64, ts DateTime) ENGINE = MergeTree ORDER BY id; SYSTEM STOP MERGES incidents.too_many_parts;"
for /L %%i in (1,1,60) do (
    docker exec %TARGET% clickhouse-client --query "INSERT INTO incidents.too_many_parts VALUES (%%i, now())"
)
echo [OK] Case 1 seeded: incidents.too_many_parts (60 active parts, merges stopped)

REM Case 2: Memory limit exceeded (recorded in system.query_log)
docker exec %TARGET% clickhouse-client --multiquery --query "SET max_memory_usage = 10000000; SELECT number %% 500000 AS k, groupArray(toString(number)) AS arr FROM numbers(1000000) GROUP BY k FORMAT Null;"
docker exec %TARGET% clickhouse-client --query "SYSTEM FLUSH LOGS;"
echo [OK] Case 2 seeded: MEMORY_LIMIT_EXCEEDED logged in system.query_log

REM Case 3: Stuck mutation (merges stopped before ALTER UPDATE)
docker exec %TARGET% clickhouse-client --multiquery --query "DROP TABLE IF EXISTS incidents.stuck_mutation; CREATE TABLE incidents.stuck_mutation (id UInt64, status String) ENGINE = MergeTree ORDER BY id; INSERT INTO incidents.stuck_mutation SELECT number, 'pending' FROM numbers(10000); SYSTEM STOP MERGES incidents.stuck_mutation; ALTER TABLE incidents.stuck_mutation UPDATE status = 'done' WHERE id %% 2 = 0 SETTINGS mutations_sync = 0;"
echo [OK] Case 3 seeded: incidents.stuck_mutation (async mutation stuck in system.mutations)

REM Case 4: Replica lag (cluster-2x2 only)
if /I "%WITH_LAG%"=="yes" (
    docker exec %TARGET% clickhouse-client --multiquery --query "CREATE DATABASE IF NOT EXISTS incidents ON CLUSTER cluster_2x2; DROP TABLE IF EXISTS incidents.repl_lag ON CLUSTER cluster_2x2 SYNC; CREATE TABLE incidents.repl_lag ON CLUSTER cluster_2x2 (id UInt64, payload String) ENGINE = ReplicatedMergeTree('/clickhouse/tables/{shard}/incidents_repl_lag', '{replica}') ORDER BY id;"
    docker exec ch-s1-r2 clickhouse-client --query "SYSTEM STOP FETCHES incidents.repl_lag;"
    docker exec %TARGET% clickhouse-client --query "INSERT INTO incidents.repl_lag SELECT number, repeat('x', 50) FROM numbers(50000);"
    echo [OK] Case 4 seeded: ch-s1-r2 fetches stopped -^> check system.replicas on ch-s1-r2
) else (
    echo [SKIP] Case 4 ^(replica lag^) requires cluster-2x2: run 'run.bat seed-incidents-cluster'
)
exit /b 0

:slides
uv run --with python-pptx python slides/th/build_day1.py || exit /b 1
uv run --with python-pptx python slides/th/build_day2.py || exit /b 1
uv run --with python-pptx python slides/en/build_day1.py || exit /b 1
uv run --with python-pptx python slides/en/build_day2.py
exit /b %errorlevel%

:help
echo Usage: run.bat ^<command^>
echo.
echo   up-1                   Start single-node ClickHouse
echo   up-streaming           Start single-node + Redpanda
echo   down-1                 Stop single-node and remove volumes
echo   setup                  Load ShopFlow dataset (sql\00_setup.sql)
echo   client                 Open interactive clickhouse-client
echo   lab1 .. lab7           Run lab solution and checkpoint
echo   seed-incidents         Seed Lab 6 Cases 1-3 on ch-single
echo   up-cluster             Start 2x2 Cluster + 3 Keepers
echo   down-cluster           Stop cluster and remove volumes
echo   seed-incidents-cluster Seed Lab 6 Cases 1-4 on cluster-2x2
echo   slides                 Rebuild TH and EN slides (slides\th and slides\en)
exit /b 0
