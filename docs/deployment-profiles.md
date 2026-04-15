# Deployment Profiles

## Default profile

Runs the normal app stack:
- neo4j
- api

Command:
```bash
docker compose up --build -d
```

## Ops profile

Adds the operator CLI container for one-off commands.

Load schema and seeds:
```bash
docker compose --profile ops run --rm cli load-graph
```

Export a bundle:
```bash
docker compose --profile ops run --rm cli export-bundle \
  --namespace project_memory_graph_library \
  --project-id project_memory_graph_library \
  --output /tmp/mgl-bundle.json
```

Run hygiene:
```bash
docker compose --profile ops run --rm cli maintenance \
  --namespace project_memory_graph_library \
  --project-id project_memory_graph_library
```
