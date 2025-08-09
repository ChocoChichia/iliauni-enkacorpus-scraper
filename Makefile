.PHONY: help
.DEFAULT_GOAL := help

help:
	python3 -m src --help

install: ## Install requirements
	uv sync

lock: ## Lock project dependencies
	uv lock

update: ## Update project dependencies
	uv lock --upgrade
	uv sync

format: ## Run code formatters
	uv run ruff format src  
	uv run ruff check  src --fix

lint: ## Run code linters
	uv run ruff format src  --check
	uv run ruff check  src  
	uv run mypy src 

run:
	uv run python -m src run

run-from:
	uv run python -m src run --start-at-batch $(BATCH)

combine:
	uv run python -m src combine
