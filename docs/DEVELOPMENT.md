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
docker compose up                              # postgres and litellm
```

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
