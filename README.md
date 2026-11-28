# Real-time Analytics with ClickHouse (2-Day Course Lab)

## Quick Start

```bash
# Single-node (Labs 1, 2, 5, 6, 7)
make up-1

# Single-node + Redpanda (Lab 3)
make up-streaming

# Cluster 2x2 + 3 Keepers (Lab 4)
make up-cluster
```

## Structure

- `compose/` — Docker Compose files (`single-node.yml`, `cluster-2x2.yml`, `config/`)
- `labs/01..07` — `starter.sql`, `solution.sql`, `checkpoint.sql`
- `incidents/` — Seed scripts for Lab 06 incident drill
- `modules/` — Detailed module outlines (M00–M12)
- `course-outline.md` — Master 2-day course outline
- `docs-sources.md` — Verification notes against ClickHouse docs
# clickhouse-realtime-analytics
