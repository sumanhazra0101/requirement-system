.PHONY: up services down fresh seed status test flows clean serve run

# uv uses the project's .venv; an unrelated virtualenv active in the shell would only print a warning
unexport VIRTUAL_ENV

up:        ## everything in one command: services, tables, demo data, then the API and UI; earlier cases are kept (Ctrl-C stops the servers)
	@echo "==> 1/3 Starting the services (Postgres, LocalStack S3, Collector, Jaeger) and creating the tables"
	@$(MAKE) --no-print-directory services
	@echo "==> 2/3 Loading the demo data (past data of the earlier case, the knowledge base)"
	@$(MAKE) --no-print-directory seed
	@echo "==> 3/3 Starting the API (:8000) and the UI: open http://localhost:5173 and submit a package"
	@$(MAKE) --no-print-directory serve

services:  ## start the Docker services and create the tables, keeping earlier data
	@docker compose up -d --wait
	@uv run python -m reqagent.stack up

down:      ## stop everything, keeping the data
	uv run python -m reqagent.stack save
	docker compose stop

fresh:     ## start over: delete every case, record and stored file
	@docker compose up -d --wait
	@uv run python -m reqagent.stack fresh
	@rm -rf var/s3-snapshot

seed:      ## load the demo data: the earlier case's past data, and the knowledge base (data/knowledge)
	@REQAGENT_EMBEDDINGS=$(EMBEDDINGS) uv run python -m reqagent.stack seed
	@mkdir -p var; for d in data/knowledge/*/; do name=$$(basename $$d); REQAGENT_EMBEDDINGS=$(EMBEDDINGS) uv run reqagent knowledge index $$name $$d > var/knowledge-$$name.log && echo "knowledge base: $$name indexed"; done
	@REQAGENT_EMBEDDINGS=$(EMBEDDINGS) uv run python -m reqagent.stack evals  # the agents' golden sets and the retrieval golden queries

status:    ## what is running and what data is there
	docker compose ps
	uv run python -m reqagent.stack status

test:      ## all tests
	uv run pytest -q

# REQAGENT_MOCK_MODEL from .env (the mock model when there is no .env); MOCK=true|false overrides it
MOCK ?= $(or $(shell sed -n 's/^REQAGENT_MOCK_MODEL=\([a-z]*\).*/\1/p' .env 2>/dev/null),true)
# EMBEDDINGS=ollama once Ollama serves qwen3-embedding
EMBEDDINGS ?= hash
CASE ?= dataset/cases/RC-2026-0142/package-1
REVIEWS ?= dataset/reviews/RC-2026-0142
run:       ## run a package end to end into outputs/ (CASE=<folder> for unseen input; REVIEWS= to review it yourself in the UI)
	@REQAGENT_MOCK_MODEL=$(MOCK) REQAGENT_EMBEDDINGS=$(EMBEDDINGS) uv run reqagent run $(CASE) $(if $(REVIEWS),--reviews $(REVIEWS),)

flows:     ## flow check against the master diagram: var/flow-check/latest.md
	uv run reqagent conformance --report

serve:     ## backend API on :8000 and the UI on :5173 (Ctrl-C stops both)
	@[ -d ui/node_modules ] || npm --prefix ui install
	@trap 'kill 0' EXIT; REQAGENT_MOCK_MODEL=$(MOCK) REQAGENT_EMBEDDINGS=$(EMBEDDINGS) uv run reqagent serve & npm --prefix ui run dev -- --strictPort  # port 5173, or stop with a clear message if it's taken

clean:     ## remove the services and all their data
	docker compose down -v
	rm -rf var/s3-snapshot
