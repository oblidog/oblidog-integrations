.PHONY: help sync lint format format-check typecheck test check run-demo run-ekartoteka run-iprzedszkole run-nju print-ekartoteka-schema print-iprzedszkole-schema print-nju-schema test-e2e-ekartoteka
.PHONY: register-ekartoteka-schema register-iprzedszkole-schema register-nju-schema
.PHONY: propose-ekartoteka-schema propose-iprzedszkole-schema propose-nju-schema

help:
	@echo "Available targets:"
	@echo "  make sync             Install and synchronize dependencies"
	@echo "  make lint             Run Ruff checks"
	@echo "  make format           Format Python code with Ruff"
	@echo "  make test             Run the test suite"
	@echo "  make typecheck        Check production and script types with ty"
	@echo "  make format-check     Check Ruff formatting"
	@echo "  make check            Run lint, formatting, types and tests"
	@echo "  make run-demo         Run the demo integration"
	@echo "  make run-ekartoteka   Run e-Kartoteka using .env.ekartoteka"
	@echo "  make run-iprzedszkole Run iPrzedszkole using .env.iprzedszkole"
	@echo "  make run-nju          Run NJU Mobile using .env.nju"
	@echo "  make print-ekartoteka-schema  Print the e-Kartoteka category-data JSON Schema"
	@echo "  make print-iprzedszkole-schema Print the iPrzedszkole category-data JSON Schema"
	@echo "  make print-nju-schema         Print the NJU category-data JSON Schema"
	@echo "  make register-ekartoteka-schema   Register the e-Kartoteka category data schema"
	@echo "  make register-iprzedszkole-schema Register the iPrzedszkole category data schema"
	@echo "  make register-nju-schema         Register the NJU category data schema"
	@echo "  make propose-ekartoteka-schema    Propose a schema update for e-Kartoteka"
	@echo "  make propose-iprzedszkole-schema  Propose a schema update for iPrzedszkole"
	@echo "  make propose-nju-schema           Propose a schema update for NJU"
	@echo "    Set SCHEMA_ENV_FILE to use a specific account file"
	@echo "  make test-e2e-ekartoteka  Run read-only e-Kartoteka E2E tests"

sync:
	uv sync

lint:
	uv run ruff check .

format:
	uv run ruff format .

test:
	uv run pytest

format-check:
	uv run ruff format --check .

typecheck:
	uv run ty check --error-on-warning

check: lint format-check typecheck test

run-demo:
	uv run oblidog-integrations demo

run-ekartoteka:
	@test -f .env.ekartoteka || { echo "Missing .env.ekartoteka; copy .env.ekartoteka.example first."; exit 1; }
	@set -a; . ./.env.ekartoteka; set +a; uv run oblidog-integrations ekartoteka

run-iprzedszkole:
	@test -f .env.iprzedszkole || { echo "Missing .env.iprzedszkole; copy .env.iprzedszkole.example first."; exit 1; }
	@set -a; . ./.env.iprzedszkole; set +a; uv run oblidog-integrations iprzedszkole

run-nju:
	@test -f .env.nju || { echo "Missing .env.nju; copy .env.nju.example first."; exit 1; }
	@set -a; . ./.env.nju; set +a; uv run oblidog-integrations nju

print-ekartoteka-schema:
	@uv run python -m oblidog_integrations.integrations.ekartoteka.schema

print-iprzedszkole-schema:
	@uv run python -m oblidog_integrations.integrations.iprzedszkole.schema

print-nju-schema:
	@uv run python -m oblidog_integrations.integrations.nju.schema

define run-schema-command
	@env_file="$(or $(SCHEMA_ENV_FILE),.env.$(1))"; \
	  test -f "$$env_file" || { printf 'Missing account file: %s\n' "$$env_file" >&2; exit 1; }; \
	  env -u OBLIDOG_URL -u OBLIDOG_API_KEY uv run --env-file "$$env_file" oblidog-integrations "$(1)" "$(2)"
endef

register-ekartoteka-schema register-iprzedszkole-schema register-nju-schema: register-%-schema:
	$(call run-schema-command,$*,--register-schema)

propose-ekartoteka-schema propose-iprzedszkole-schema propose-nju-schema: propose-%-schema:
	$(call run-schema-command,$*,--propose-schema)

test-e2e-ekartoteka:
	@test -f .env.ekartoteka || { echo "Missing .env.ekartoteka; copy .env.ekartoteka.example first."; exit 1; }
	@set -a; . ./.env.ekartoteka; set +a; uv run pytest -m ekartoteka_e2e
