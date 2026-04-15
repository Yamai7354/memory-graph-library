# Operator Guide

## Install locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .[dev]
```

## Main commands

Verify connectivity:
```bash
mgl bootstrap
```

Load graph files:
```bash
mgl load-graph
```

Run API:
```bash
mgl serve-api --reload
```

Export namespace bundle:
```bash
mgl export-bundle \
  --namespace project_memory_graph_library \
  --project-id project_memory_graph_library \
  --output ./exports/mgl.json
```

Import bundle:
```bash
mgl import-bundle --input ./exports/mgl.json
```

Run hygiene:
```bash
mgl maintenance \
  --namespace project_memory_graph_library \
  --project-id project_memory_graph_library
```

## API docs

Swagger UI:
`/docs`

ReDoc:
`/redoc`

OpenAPI schema:
`/openapi.json`
