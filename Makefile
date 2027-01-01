# Unified commands. `make` lists them. Works with GNU Make 3.81 (macOS) and later.
PIPELINES = uv run --locked python -m pipelines
PNPM = pnpm --dir apps/web

.DEFAULT_GOAL := help
.PHONY: help install import validate schemas export report sync snapshot dev build preview \
	format lint types test test-python test-web e2e audit check

help: ## List the commands
	@grep -hE '^[a-z0-9-]+:.*##' $(MAKEFILE_LIST) | awk -F ':.*## ' '{printf "  %-12s %s\n", $$1, $$2}'

install: ## Install Python and web dependencies from the lockfiles
	uv sync --locked
	$(PNPM) install --frozen-lockfile
	$(PNPM) exec playwright install chromium

import: ## Import the pinned upstream snapshot and write the migration report
	$(PIPELINES) import

report: import ## Same as import: the report and the manifest are in reports/

validate: ## Validate schemas, identifiers, taxonomy and references
	$(PIPELINES) validate

schemas: ## Generate the JSON Schemas from the models
	$(PIPELINES) schemas

export: ## Validate and write the JSON exports that feed the website
	$(PIPELINES) export

sync: ## Report upstream changes without applying them (network)
	$(PIPELINES) sync

snapshot: ## Pin the latest upstream revision; run `make import` next (network)
	$(PIPELINES) snapshot

dev: export ## Start the development server (full-text search needs `make preview`)
	$(PNPM) run dev

build: export ## Build the static site and its search index
	$(PNPM) run build

preview: build ## Serve the production build on http://localhost:4321
	$(PNPM) run preview

format: ## Format all the code
	uv run --locked ruff format .
	uv run --locked ruff check --fix .
	$(PNPM) run format

lint: ## Check style in Python and web code
	uv run --locked ruff format --check .
	uv run --locked ruff check .
	$(PNPM) run lint

types: export ## Type-check the web application
	$(PNPM) run check

test-python: ## Unit and integration tests of the pipelines
	uv run --locked pytest -q

test-web: ## Unit tests of the web application
	$(PNPM) run test

test: test-python test-web ## All the unit and integration tests

e2e: build ## Browser and accessibility tests against the production build
	$(PNPM) run e2e

audit: ## Look for known vulnerabilities in the dependencies (network)
	uv run --locked pip-audit
	$(PNPM) audit --audit-level high

check: lint types test e2e ## Everything CI checks, except the audit
	$(PIPELINES) schemas --check
