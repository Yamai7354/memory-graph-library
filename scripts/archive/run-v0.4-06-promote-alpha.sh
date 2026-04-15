curl -X POST "http://localhost:8080/promote" \
  -H "Content-Type: application/json" \
  -d '{
    "namespace": "project_memory_graph_library",
    "episode_id": "episode_alpha_001",
    "auto_apply": true
  }'
