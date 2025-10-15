.PHONY: help install test lint format check clean run

help:
	@echo "Aviation Discord Bot - Available Commands"
	@echo "======================================"
	@echo "make install     - Install dependencies with uv"
	@echo "make test        - Run all tests with pytest"
	@echo "make lint        - Run ruff linter"
	@echo "make format      - Format code with ruff"
	@echo "make check       - Run linter and tests"
	@echo "make clean       - Remove build artifacts and cache"
	@echo "make run         - Start Discord bot"

install:
	uv sync --all-groups

test:
	uv run pytest tests/ -v

lint:
	uv run ruff check src/ tests/

format:
	uv run ruff check --fix src/ tests/
	uv run ruff format src/ tests/

check: lint test

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".ruff_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	rm -f conversations.db

run:
	uv run main.py
