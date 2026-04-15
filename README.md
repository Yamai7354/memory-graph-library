# Memory Graph Library v1.0

Memory Graph Library is a graph-native memory layer for AI agents and multi-agent systems. It combines Neo4j-backed structure, hybrid retrieval, promotion workflows, and operator tooling so your app can remember durable context without turning into prompt spaghetti.

## Why this is worth finishing

- Hybrid retrieval: combine vector, fulltext, and graph-aware ranking instead of betting on one retrieval mode.
- Scoped memory: isolate by namespace and project so multiple agents or tenants can share a database safely.
- Memory lifecycle: ingest, reflect, promote, review, retain, archive, and explain what happened.
- Ops ready: metrics, alerts, scheduler jobs, hygiene runs, and bundle export/import are already built in.

## What is already in the app

- FastAPI service with ingestion, reflection, promotion, retrieval, maintenance, automation, alerting, analytics, and bundle endpoints
- Operator dashboard and OpenAPI docs
- CLI for bootstrap, graph loading, hygiene, and bundle workflows
- Neo4j schema and index scripts
- Example usage notes for chatbots, coding agents, and orchestrators

## Quick start

### Prerequisites

- Python 3.11+
- Docker Desktop or a reachable Neo4j 5.26+ instance

### Local setup

```bash
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .[dev]
Copy-Item .env.example .env
```

### Start Neo4j

```bash
docker compose up -d neo4j
```

### Load schema and seeds

```bash
mgl load-graph
```

### Run the API

```bash
uvicorn src.api:app --host 0.0.0.0 --port 8000 --reload
```

Then open:

- Product overview: `http://localhost:8000/`
- Swagger UI: `http://localhost:8000/docs`
- Operator dashboard: `http://localhost:8000/dashboard`

## Core commands

```bash
mgl bootstrap
mgl load-graph
mgl maintenance --namespace global
mgl export-bundle --namespace global --output ./exports/global.json
mgl import-bundle --input ./exports/global.json
```

## Embeddings configuration

By default, the library uses deterministic hash embeddings so you can develop without an external model.
To use a real embedding model through an OpenAI-compatible endpoint such as LM Studio:

```env
EMBEDDING_PROVIDER=lmstudio
EMBEDDING_BASE_URL=http://127.0.0.1:1234
EMBEDDING_MODEL=text-embedding-nomic-embed-text-v1.5
# EMBEDDING_API_KEY=
EMBEDDING_DIMENSION=768
```

Notes:

- `EMBEDDING_DIMENSION` is the initial dimension used when creating vector indexes.
- If indexes already exist with a different dimension, recreate vector indexes and re-embed nodes.

## Launch checklist

- Start Neo4j before running tests or the API.
- Copy `.env.example` into `.env` for local development and Docker Compose parity.
- Decide whether your first launch story is coding agents, chat memory, or multi-agent orchestration.
- Record a short demo that walks through ingest, promote, retrieve, and explain.
- Use the docs below to tighten positioning and outreach.

## Documentation

- [Architecture Overview](docs/architecture_overview.md)
- [Operator Guide](docs/operator-guide.md)
- [Deployment Profiles](docs/deployment-profiles.md)
- [Demo Flow](docs/demo_flow.md)
- [Launch Checklist](docs/launch-checklist.md)
- [Go-To-Market Guide](docs/go-to-market.md)

## Security

- Sensitive configuration is environment-driven through `.env` or runtime variables.
- Namespacing provides strong logical isolation for multi-tenant deployments.
- Retention exceptions, audit traces, and review workflows help support governed memory operations.

## License

MIT
