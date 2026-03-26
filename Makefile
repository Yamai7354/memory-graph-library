# ============================================================
# Multi-Agent Memory Graph — Makefile
# ============================================================

.PHONY: up down reset normalize import schema test demo clean help

PYTHON    ?= python3
NEO4J_URI ?= bolt://localhost:7687
PROJECT   := $(shell pwd)
BUILD_DIR := build

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-14s\033[0m %s\n", $$1, $$2}'

up: ## Start Neo4j via Docker Compose
	docker compose -f docker/docker-compose.yml up -d
	@echo "⏳ Waiting for Neo4j at http://localhost:7474 ..."
	@until docker exec memory-graph-neo4j cypher-shell "RETURN 1" 2>/dev/null; do sleep 2; done
	@echo "✅ Neo4j is ready"

down: ## Stop Neo4j
	docker compose -f docker/docker-compose.yml down

reset: ## Stop Neo4j + delete all volumes (DESTRUCTIVE)
	docker compose -f docker/docker-compose.yml down -v

normalize: ## Normalize JSONL → CSVs into build/
	@mkdir -p $(BUILD_DIR)
	$(PYTHON) src/etl/jsonl_to_csv.py sample_data/logs_v2.jsonl $(BUILD_DIR)

schema: ## Apply constraints and indexes
	@echo "Applying constraints..."
	@cat src/graph/constraints.cypher | docker exec -i memory-graph-neo4j cypher-shell
	@echo "Applying indexes..."
	@cat src/graph/indexes.cypher | docker exec -i memory-graph-neo4j cypher-shell
	@echo "✅ Schema applied"

import: normalize ## Normalize + import into Neo4j (CSVs are mounted)
	@cat src/etl/import.cypher | docker exec -i memory-graph-neo4j cypher-shell
	@echo "✅ Data imported"

test: ## Run pytest suite (requires Neo4j running + data imported)
	$(PYTHON) -m pytest tests/ -v -m integration

demo: ## Run the end-to-end demo script
	$(PYTHON) src/demo/demo.py --neo4j-uri $(NEO4J_URI)

clean: ## Remove generated CSVs
	rm -rf $(BUILD_DIR)
