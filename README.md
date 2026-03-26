# Memory Graph Library v1.0

A high-performance, hierarchical AI memory infrastructure for multi-agent systems. Built on Neo4j for deep relationship reasoning and vector/fulltext hybrid retrieval.

## Features (v1.0 Production)

- **Hierarchical Memory**: Logical scoping using Namespaces and Projects.
- **Hybrid Retrieval**: Seamlessly blend Vector (Semantic) and Fulltext (Keyword) search with RRF reranking.
- **Graph Hygiene**: Automated importance decay and retention policies (Archive/Delete).
- **Proactive Insights**: Background reflection service that promotes episodic memories into persistent facts and rules.
- **Operator Metrics**: Real-time health snapshots, dashboard integration, and SLA monitoring.
- **Portable Bundles**: CLI-based export/import for migration and backups.

## Getting Started

### Prerequisites
- Python 3.13+
- Neo4j 5.26+

### Installation
```bash
pip install -e .
```

### Quick Start
1. **Initialize Schema**:
   ```bash
   memory-graph-cli bootstrap
   ```
2. **Start the API**:
   ```bash
   uvicorn src.api:app --host 0.0.0.0 --port 8000
   ```
3. **Run Maintenance**:
   ```bash
   memory-graph-cli maintenance run --namespace global
   ```

## Documentation
- [Architecture Overview](docs/architecture_overview.md)
- [Operator Guide](docs/operator-guide.md)
- [Deployment Profiles](docs/deployment-profiles.md)

## Security
- All sensitive configurations are managed via `.env` or environment variables.
- Namespacing provides strong logical isolation for multi-tenant applications.

## License
MIT
