# Makefile for PasokWatch

.PHONY: help install dev docker-up docker-down test lint format migrate migrate-down clean run-api run-worker run-beat

help: ## Show this help message
	@echo 'Usage: make [target]'
	@echo ''
	@echo 'Available targets:'
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "  %-15s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

install: ## Install dependencies
	pip install -r requirements.txt

dev: ## Install development dependencies
	pip install -r requirements.txt
	playwright install

docker-up: ## Start Docker services (db, redis)
	docker-compose up -d db redis
	@echo "Waiting for services..."
	@sleep 5

docker-down: ## Stop Docker services
	docker-compose down

docker-all: ## Start all Docker services (including API and workers)
	docker-compose up -d

test: ## Run tests
	pytest -v

test-cov: ## Run tests with coverage
	pytest -v --cov=app --cov-report=html

lint: ## Run linter
	ruff check app tests

format: ## Format code
	black app tests
	ruff check --fix app tests

migrate: ## Run database migrations
	alembic upgrade head

migrate-down: ## Rollback last migration
	alembic downgrade -1

migrate-new: ## Create new migration
	@read -p "Enter migration name: " name; \
	alembic revision --autogenerate -m "$$name"

clean: ## Clean up
	rm -rf .pytest_cache .coverage htmlcov/
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

run-api: ## Run the API server
	uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

run-worker: ## Run Celery worker
	celery -A app.worker.celery worker --loglevel=info

run-beat: ## Run Celery beat scheduler
	celery -A app.worker.celery beat --loglevel=info

shell: ## Open Python shell with app context
	python -c "from app.config import settings; print('PasokWatch Shell'); print(f'Version: {settings.APP_VERSION}')"

db-shell: ## Connect to PostgreSQL
	docker-compose exec db psql -U postgres -d pasokwatch

logs: ## View Docker logs
	docker-compose logs -f

logs-api: ## View API logs
	docker-compose logs -f api

logs-worker: ## View worker logs
	docker-compose logs -f worker

health: ## Check service health
	curl -s http://localhost:8000/health | jq

docs: ## Open API documentation
	@echo "Opening API docs at http://localhost:8000/docs"
	@python -m webbrowser http://localhost:8000/docs
