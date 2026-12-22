.PHONY: up-1 up-streaming down-1 up-cluster down-cluster setup client lab1 lab2 lab3 lab4 lab5 lab6 lab7 seed-incidents seed-incidents-cluster slides

up-1:
	docker compose -f compose/single-node.yml up -d

up-streaming:
	docker compose -f compose/single-node.yml --profile streaming up -d

down-1:
	docker compose -f compose/single-node.yml --profile streaming down -v

up-cluster:
	docker compose -f compose/cluster-2x2.yml up -d

down-cluster:
	docker compose -f compose/cluster-2x2.yml down -v

setup:
	docker exec -i ch-single clickhouse-client --multiquery < sql/00_setup.sql

client:
	docker exec -it ch-single clickhouse-client

lab1:
	docker exec -i ch-single clickhouse-client --multiquery < labs/01-anatomy/solution.sql
	docker exec -i ch-single clickhouse-client --multiquery < labs/01-anatomy/checkpoint.sql

lab2:
	docker exec -i ch-single clickhouse-client --multiquery < labs/02-modeling/solution.sql
	docker exec -i ch-single clickhouse-client --multiquery < labs/02-modeling/checkpoint.sql

lab3:
	docker exec -i ch-single clickhouse-client --multiquery < labs/03-ingestion/solution.sql
	docker exec -i ch-single clickhouse-client --multiquery < labs/03-ingestion/checkpoint.sql

lab4:
	docker exec -i ch-s1-r1 clickhouse-client --multiquery < labs/04-cluster/solution.sql
	docker exec -i ch-s1-r1 clickhouse-client --multiquery < labs/04-cluster/checkpoint.sql

lab5:
	docker exec -i ch-single clickhouse-client --multiquery < labs/05-mv-pipeline/solution.sql
	docker exec -i ch-single clickhouse-client --multiquery < labs/05-mv-pipeline/checkpoint.sql

lab6:
	docker exec -i ch-single clickhouse-client --multiquery < labs/06-incident-drill/starter.sql

lab7:
	docker exec -i ch-single clickhouse-client --multiquery < labs/07-ttl-backup/solution.sql
	docker exec -i ch-single clickhouse-client --multiquery < labs/07-ttl-backup/checkpoint.sql

seed-incidents:
	bash incidents/seed-incidents.sh ch-single

seed-incidents-cluster:
	bash incidents/seed-incidents.sh ch-s1-r1 --with-replica-lag

slides:
	uv run --with python-pptx python slides/th/build_day1.py
	uv run --with python-pptx python slides/th/build_day2.py
	uv run --with python-pptx python slides/en/build_day1.py
	uv run --with python-pptx python slides/en/build_day2.py
