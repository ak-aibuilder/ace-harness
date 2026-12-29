# Working in this repo

## Stack

Python 3.12, `uv`, LangGraph, A2A 1.0.1, MCP 2026-07-28, LiteLLM proxy (pinned, gateway only), OpenRouter, Jev, Langfuse Cloud, Postgres 16 with pgvector, DeepEval, pytest, ruff, mypy. UI: Next.js. Docker locally, Railway for demos.

## Layout

```
ace_platform/        llm.py (LiteLLM client, escalation), decide.py and route.py (Jev), tracing.py,
                     db.py, auth.py, pricing.py, contracts/ (shared types), evals/
concierge/           LangGraph agent, memory store, A2A server
registry/            agent card discovery, pinning, health
merchants/           demo merchants that sign carts
sift/                settings for ACE's copy of Sift (pinned commit, product list), no Sift code
benchmark/           simulated shopper, scenarios/, scoring
litellm/             config.yaml, pinned version
migrations/          SQL migrations, per schema
scripts/             curate_dataset.py, make_sizes.py, seed_db.py, triage_failures.py
ui/                  Next.js harness UI, with the limits page
tests/               unit/, contract/, adversarial/, router/
.github/workflows/   ci.yml and main.yml (reusable)
docs/                PRD, specs, ADRs and results
```

## Commands

```bash
uv sync
uv run --locked ruff check .
uv run --locked mypy .
uv run --locked coverage run --source=ace_platform,concierge -m pytest -q
uv run --locked coverage report --show-missing --precision=10 --fail-under=80
uv run pytest tests/contract
uv run deepeval test run tests/evals --subset fast
uv run python benchmark/run.py --set small     # full set only before a release
docker compose up -d --wait                    # configure .env first
uv run --locked python -m ace_platform.db       # migrate and set role passwords
```

## Local Postgres and LiteLLM

From the repo root, copy `.env.example` to `.env` if you have no local file.
Set a distinct random value for each password. Run `openssl rand -hex 32`
once per value. Prefix another fresh value with `sk-` for `LITELLM_MASTER_KEY`.
Keep secrets out of version control. Set `POSTGRES_PORT` and `LITELLM_PORT`
to change the host ports from 5432 and 4000. Both bind to 127.0.0.1.

Run the last two commands above. Postgres initializes a new project volume
called `postgres_data`. The old anonymous volume stays separate. Record its
ID before switching if you need its contents. Do not prune unused volumes.
Changing `POSTGRES_PASSWORD` in the file alone cannot rotate an initialized
database's administrator password. Update it in Postgres as well.

Use the postgres login only for migrations. Add numbered SQL files in
`migrations/` and run the migration command again. It applies pending SQL
in one transaction, runs LangGraph's versioned setup separately, then sets
runtime passwords from the environment. Run it again after rotating these
values. Default privileges apply to future tables and sequences created by
the migration login. Keep DDL under that login.

Give each process only the credentials it needs. Use `ace_platform.db.connect`
with the schema name and its matching password variable, such as
`CART_PASSWORD` for `cart`. The catalog, cart and harness roles can also
read simulated data. Run enrichment and audit jobs with the separate
`enrichment` and `audit` logins. They can read products and facets and
write their respective result tables. Only Concierge gets `MEMORY_PASSWORD`
for `ace_platform.db.memory_store`. Pass a separate namespace per user.

## Database checks

Run `uv run --locked python -m pytest -q database_tests` with Docker Compose
available. The suite uses a unique project, temporary credentials and
Docker-assigned loopback ports. It removes its own containers and volumes
on exit. The Database checks job runs this suite on pull requests and main.
Python checks collects only `tests/`, including the database-free migration
tests, and keeps the same coverage gate.

## Shared CI

Agent repos with a uv lockfile can call the shared workflow from a job. Include Ruff, mypy, pytest and coverage in the caller's dev dependency group. Set `coverage-source` to the caller's comma-separated package names or source directories.

Set `include_namespace_packages = true` under `[tool.coverage.report]` in the caller's `pyproject.toml` so the gate counts untested Python files in directories without `__init__.py`.

```yaml
jobs:
  ci:
    uses: ak-aibuilder/ace-harness/.github/workflows/ci.yml@main
    with:
      coverage-source: example_agent
```

On pushes to the agent repo's main branch, call `main.yml` with the same input to run the shared checks.

## Tickets, branches and commits

- Tickets have a key per repo: `HAR` here, `CAT`, `CRT`, `PAY` and `REV` in the agent repos. The key is in the issue title.
- Branch: `HAR-7-model-gateway`. Commit and pull request title: `HAR-7 Add the model gateway`.
- The pull request says `Closes #<issue number>`, lists each acceptance line, and shows the real output of the checks, failures included.

## Expected with a change

- **Design:** a new decision gets an ADR in `docs/adr/`: the context, the decision, what was rejected and what follows from it.
- **Code:** each span carries the attributes in `docs/specs/platform.md` section 3. Prompts live in Langfuse, by name and label. No prompt strings in code except test fixtures.
- **Monitor:** a new node gets its dashboard panel and alert threshold in the same PR.
- **Results:** measured numbers go in `docs/eval-results.md`, with the run they came from. Data checks go in `docs/dataset-readiness.md`, and surprises from the product's models in `docs/model-behavior-log.md`. Every repo has all three.

## Done means

Acceptance criteria met. CI green. Traces visible in Langfuse for any new path. Docs updated.
