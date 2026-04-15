#!/bin/bash
curl -X POST "http://localhost:8080/maintenance/run" \
  -H "Content-Type: application/json" \
  -d '{
    "namespace": "project_memory_graph_library",
    "project_id": "project_memory_graph_library",
    "decay_window_days": 30,
    "decay_weight": 0.5,
    "dry_run": false,
    "resolve_duplicates": true,
    "apply_retention": true,
    "snapshot_health": true
  }'
