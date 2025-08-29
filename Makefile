.PHONY: help install install-dev clean test format lint type-check run run-dry-run setup-env

help: ## Show this help message
	@echo "Linkwarden Organizer - Available Commands:"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

install: ## Install production dependencies
	poetry install --only main

install-dev: ## Install all dependencies including development
	poetry install --with dev

clean: ## Clean up Python cache and build files
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type f -name "*.pyd" -delete
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info/
	rm -rf .pytest_cache/
	rm -rf .mypy_cache/
	rm -rf .coverage
	rm -rf htmlcov/

test: ## Run tests
	poetry run pytest

test-verbose: ## Run tests with verbose output
	poetry run pytest -v

test-coverage: ## Run tests with coverage report
	poetry run pytest --cov=linkwarden_organizer --cov-report=html --cov-report=term

format: ## Format code using black and isort
	poetry run black .
	poetry run isort .

format-check: ## Check code formatting without making changes
	poetry run black --check .
	poetry run isort --check-only .

lint: ## Run linting checks
	poetry run flake8 linkwarden_organizer/

type-check: ## Run type checking with mypy
	poetry run mypy linkwarden_organizer/

check-all: format-check lint type-check test ## Run all quality checks

run: ## Run the organizer (will apply changes)
	poetry run python -m linkwarden_organizer.main --dry-run false

run-dry-run: ## Run the organizer in dry-run mode (default)
	poetry run python -m linkwarden_organizer.main --dry-run true

setup-env: ## Copy example environment file
	cp env.example .env
	@echo "Environment file created. Please edit .env with your actual values."

shell: ## Activate Poetry shell
	poetry shell

build: ## Build the package
	poetry build

publish: ## Publish to PyPI (if configured)
	poetry publish

update-deps: ## Update all dependencies
	poetry update

lock: ## Update poetry.lock file
	poetry lock

install-hooks: ## Install pre-commit hooks
	poetry run pre-commit install

run-hooks: ## Run pre-commit hooks on all files
	poetry run pre-commit run --all-files

# Development workflow shortcuts
dev-setup: install-dev setup-env install-hooks ## Complete development setup
	@echo "Development environment setup complete!"

quick-check: format lint type-check ## Quick quality check (no tests)

# Docker commands (if needed)
docker-build: ## Build Docker image
	docker build -t linkwarden-organizer .

docker-run: ## Run in Docker container
	docker run --env-file .env linkwarden-organizer

# Backup and restore
backup: ## Create backup of current state
	@echo "Creating backup..."
	@mkdir -p backups
	@cp -r linkwarden_organizer backups/$(shell date +%Y%m%d_%H%M%S)

restore: ## Restore from latest backup
	@echo "Restoring from latest backup..."
	@cp -r backups/$(shell ls -t backups | head -1)/* linkwarden_organizer/
