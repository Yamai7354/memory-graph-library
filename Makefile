.PHONY: help up down logs bootstrap load-graph serve test export-bundle import-bundle maintenance

PYTHON ?= python
HOST ?= 0.0.0.0
PORT ?= 8000
NAMESPACE ?= global
PROJECT_ID ?= project_memory_graph_library
OUTPUT ?= ./exports/mgl-bundle.json
INPUT ?= ./exports/mgl-bundle.json

help: ## Show available commands
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-16s %s\n", $$1, $$2}'

up: ## Start Neo4j and API with Docker Compose
	docker compose up --build -d

down: ## Stop the Docker Compose stack
	docker compose down

logs: ## Tail Docker Compose logs
	docker compose logs -f --tail=200

bootstrap: ## Verify Neo4j connectivity
	$(PYTHON) -m src.cli bootstrap

load-graph: ## Load schema and seed files into Neo4j
	$(PYTHON) -m src.cli load-graph

serve: ## Run the FastAPI service locally
	$(PYTHON) -m uvicorn src.api:app --host $(HOST) --port $(PORT) --reload

test: ## Run the pytest suite
	$(PYTHON) -m pytest -q

export-bundle: ## Export a namespace or project bundle
	$(PYTHON) -m src.cli export-bundle --namespace $(NAMESPACE) --project-id $(PROJECT_ID) --output $(OUTPUT)

import-bundle: ## Import a bundle file
	$(PYTHON) -m src.cli import-bundle --input $(INPUT)

maintenance: ## Run hygiene maintenance
	$(PYTHON) -m src.cli maintenance --namespace $(NAMESPACE) --project-id $(PROJECT_ID)
