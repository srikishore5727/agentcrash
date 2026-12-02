.PHONY: help install test smoke build docker run clean

help:
	@echo "AgentCrash commands:"
	@echo "  make install  - install backend + dev dependencies"
	@echo "  make test     - run pytest suite"
	@echo "  make smoke    - run end-to-end smoke test"
	@echo "  make build    - build the React dashboard"
	@echo "  make docker   - build the Docker image"
	@echo "  make run      - start the app at http://localhost:8000"
	@echo "  make clean    - remove caches"

install:
	pip install -r backend/requirements.txt -r requirements-dev.txt

test:
	python -m pytest -q

smoke:
	python scripts/smoke_test.py

build:
	cd frontend && npm ci && npm run build

docker:
	docker build -t agentcrash .

run:
	python backend/run.py

clean:
	rm -rf .pytest_cache frontend/dist/assets
	find . -type d -name __pycache__ -exec rm -rf {} +
