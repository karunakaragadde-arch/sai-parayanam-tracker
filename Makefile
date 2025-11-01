.PHONY: install install-dev run test clean migrate upgrade init-db

# Install production dependencies
install:
	pip install -r requirements.txt

# Install development dependencies
install-dev:
	pip install -r requirements-dev.txt

# Run the development server
run:
	python sai_parayanam_tracker.py

# Run tests
test:
	pytest tests/ -v

# Run tests with coverage
test-cov:
	pytest tests/ -v --cov=app --cov-report=html

# Clean up cache files (Windows compatible)
clean:
	@echo "Cleaning up cache files..."
	@for /r %%i in (*.pyc) do @del "%%i" 2>nul || echo >nul
	@for /d /r %%i in (__pycache__) do @rmdir /s /q "%%i" 2>nul || echo >nul
	@rmdir /s /q .pytest_cache 2>nul || echo >nul
	@rmdir /s /q htmlcov 2>nul || echo >nul
	@echo "Cleanup complete!"

# Database migration commands
init-db:
	flask db init

migrate:
	flask db migrate -m "$(msg)"

upgrade:
	flask db upgrade

# Custom CLI commands
reset-db:
	flask reset-db

seed-db:
	flask seed-db

# Docker commands
docker-build:
	docker-compose build

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

docker-logs:
	docker-compose logs -f

# Development setup
setup: install-dev init-db upgrade
	@echo "Development environment setup complete!"
	@echo "Copy .env.example to .env and configure your settings"

# Code formatting
format:
	black app/ tests/
	isort app/ tests/

# Code linting
lint:
	flake8 app/ tests/