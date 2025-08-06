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
	uv run ruff format src tests 
	uv run ruff check  src tests  --fix

lint: ## Run code linters
	uv run ruff format src tests migrations --check
	uv run ruff check  src tests migrations
	uv run mypy src tests migrations

test:  ## Run tests with coverage
	uv run pytest --cov --last-failed

test-ci:
	uv run pytest tests

run:
	uv run python -m src
