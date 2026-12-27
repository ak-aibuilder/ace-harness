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
.github/workflows/   ci.yml, main.yml, promote.yml (reusable)
docs/                PRD, specs, ADRs and results
```

## Commands

```bash
uv sync
uv run ruff check . && uv run mypy ace_platform concierge
uv run pytest -q
uv run pytest tests/contract
uv run deepeval test run tests/evals --subset fast
uv run python benchmark/run.py --set small     # full set only before a release
docker compose up                              # postgres and litellm
```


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
