curl -X POST "http://localhost:8080/pipeline/episode" \
  -H "Content-Type: application/json" \
  -d '{
    "namespace": "project_memory_graph_library",
    "episode_id": "episode_alpha_001",
    "reflect_first": true,
    "semantic_threshold": 0.80,
    "core_threshold": 0.85
  }'
