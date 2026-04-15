# Demo Flow

This is the cleanest story to show someone why the app matters in under ten minutes.

## 1. Start infrastructure

```bash
docker compose up -d neo4j
```

Wait until Neo4j is reachable on `bolt://localhost:7687`.

## 2. Load schema and seeds

```bash
mgl load-graph
```

This applies the graph schema and any repo seed data.

## 3. Run the API

```bash
uvicorn src.api:app --host 0.0.0.0 --port 8000 --reload
```

Open:

- `http://localhost:8000/` for the product overview
- `http://localhost:8000/docs` for Swagger
- `http://localhost:8000/dashboard` for operator metrics

## 4. Show the core memory loop

1. Create or verify a namespace with `POST /namespaces`.
2. Ingest a chat episode with `POST /ingest/chat`.
3. Run consolidation with `POST /pipeline/episode` or `POST /reflect/{episode_id}` then `POST /promote`.
4. Retrieve with `GET /retrieve`.
5. Open the explainability endpoints to show why a memory was surfaced or promoted.

## 5. Show operator controls

- `GET /metrics`
- `POST /maintenance/run`
- `GET /automation/jobs`
- `GET /alerts`
- `GET /bundle/export`

This helps reposition the app from "graph experiment" to "operable memory infrastructure."

## 6. Close with the value proposition

Use this script:

> This isn’t just storing notes in Neo4j. It’s a reusable memory layer for agents that need scoped recall, lifecycle governance, and operator visibility.
