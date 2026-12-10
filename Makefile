# ---------------------------------------------------------------------------
# Threat Triage — tareas de desarrollo (requiere `uv` y `make`).
# En Windows se recomienda ejecutarlo desde WSL o Git Bash.
# ---------------------------------------------------------------------------
.PHONY: install dev test lint format bench up down clean

# Permite resolver el paquete desde src incluso si el editable install no se
# resuelve (por ejemplo, en rutas de Windows con caracteres no ASCII).
export PYTHONPATH := src

install: ## Instala el proyecto y las dependencias de desarrollo.
	uv sync --extra dev

dev: ## Levanta la API con recarga automática.
	uv run uvicorn threat_triage.interfaces.api:app --reload --port 8000

test: ## Ejecuta la suite de pruebas.
	uv run pytest

lint: ## Analiza el código con Ruff.
	uv run ruff check .

format: ## Formatea el código con Ruff.
	uv run ruff format .

bench: ## Ejecuta el benchmark comparativo de matchers.
	uv run python benchmarks/bench_matchers.py

up: ## Construye y levanta API + frontend con Docker Compose.
	docker compose up --build

down: ## Detiene y elimina los contenedores.
	docker compose down

clean: ## Elimina entornos, cachés y artefactos locales.
	rm -rf .venv .pytest_cache .ruff_cache .mypy_cache htmlcov .coverage
	find . -type d -name "__pycache__" -prune -exec rm -rf {} +
	rm -rf frontend/node_modules frontend/dist
