# Makefile for Text2SQL Analytics System

.PHONY: help install setup test coverage clean run

help:
	@echo "Text2SQL Analytics System - Available Commands"
	@echo ""
	@echo "  make install      - Install dependencies"
	@echo "  make setup        - Setup database and configuration"
	@echo "  make test         - Run all tests"
	@echo "  make coverage     - Run tests with coverage report"
	@echo "  make clean        - Clean up generated files"
	@echo "  make run          - Run example script"
	@echo "  make lint         - Run code quality checks"
	@echo "  make docker-up    - Start PostgreSQL with Docker"
	@echo "  make docker-down  - Stop Docker containers"
	@echo ""

install:
	pip install --upgrade pip
	pip install -r requirements.txt
	pip install -e .

setup:
	@echo "Setting up database..."
	python scripts/setup_database.py

test:
	@echo "Running tests..."
	pytest -v

coverage:
	@echo "Running tests with coverage..."
	pytest --cov=src --cov-report=html --cov-report=term-missing
	@echo "Opening coverage report..."
	open htmlcov/index.html || xdg-open htmlcov/index.html

clean:
	@echo "Cleaning up..."
	rm -rf __pycache__
	rm -rf .pytest_cache
	rm -rf htmlcov
	rm -rf .coverage
	rm -rf *.egg-info
	rm -rf build dist
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	@echo "Cleanup complete!"

run:
	@echo "Running example..."
	python example.py

lint:
	@echo "Running code quality checks..."
	flake8 src tests --max-line-length=100 --ignore=E203,W503
	black --check src tests
	mypy src --ignore-missing-imports

format:
	@echo "Formatting code..."
	black src tests
	@echo "Code formatted!"

docker-up:
	@echo "Starting PostgreSQL with Docker..."
	docker-compose up -d
	@echo "Waiting for database to be ready..."
	sleep 5
	@echo "Database is ready!"

docker-down:
	@echo "Stopping Docker containers..."
	docker-compose down
	@echo "Containers stopped!"

docker-logs:
	docker-compose logs -f postgres

evaluate:
	@echo "Running evaluation..."
	python scripts/run_evaluation.py

