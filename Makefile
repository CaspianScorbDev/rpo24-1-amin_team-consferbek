.PHONY: install test test-backend test-frontend build dev-api dev-frontend docker-build docker-up

install:
	uv sync --locked
	npm --prefix frontend ci

test: test-backend test-frontend

test-backend:
	uv run python -m unittest discover -s tests -v

test-frontend:
	npm --prefix frontend test

build:
	npm --prefix frontend run build

dev-api:
	uv run uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

dev-frontend:
	npm --prefix frontend run dev

docker-build:
	docker build -t consferbek:local .

docker-up:
	docker compose up --build
