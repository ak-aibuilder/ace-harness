# Platform spec (`ace_platform`)

Every agent imports `ace_platform` for model calls, Jev decisions, tracing, data access, auth and evals. No agent talks to a model provider, Postgres or Langfuse directly. That rule is what makes cost, traces and evals comparable across agents.

## 1. Model routing

### 1.1 The rule

1. **Fixed-job nodes get fixed routes.** A LangGraph node whose job never changes (plan, replan, execute a tool turn, summarize) calls a named alias. No classifier, no classifier cost, deterministic.
2. **Variable nodes route through Jev, in our code.** Only nodes where difficulty depends on the input (Concierge turns and enrichment of messy records) call `ace_platform.route(state)`. It asks Jev which tier fits (one Choice question), maps the answer to an alias below, and calls that alias through LiteLLM. Jev timeout or low confidence (under 0.6): use `open-fast`. LiteLLM never classifies (ADR-003). Routing stays only if it beats two simple options on the router test set: always using `open-fast`, and a short rules function.
3. **Escalate on failed verification, in our code.** When an open-model output fails schema validation, controlled-vocabulary checks or a Jev grounding check, the node retries one tier up, once. LiteLLM does not escalate on output quality, so this lives in `ace_platform.llm.complete_with_escalation()`.
4. **Arithmetic, inventory and budget checks never go to a model.** They are Python.

### 1.2 Aliases

Everything goes through OpenRouter except where noted. These are starting points. A test on four jobs (tool calling, grounded answers, enrichment and cart planning) picks the final models, and a swap is a config change.

| Alias | Start with | Provider to pin | Use |
| --- | --- | --- | --- |
| `free-dev` | GLM 5.3 or Nemotron 3.5 Super, `:free` versions | None | Everyday development. Never benchmarks, never visitors' messages |
| `open-fast` | DeepSeek V4.1 Flash 1214 | DeepInfra, 8-bit | Interactive tool turns, answers, Concierge |
| `open-batch` | Qwen4-35B-A3B | CoreWeave. DeepInfra's copy is 4-bit | Enrichment, mining attributes from reviews |
| `open-reasoning` | DeepSeek V4.1 Flash 1214 at higher effort | DeepInfra, 8-bit | Cart planning, replanning, gap analysis, and one-tier-up escalation |
| `decision` | Jev 1.16 | None | Typed decisions through `ace_platform.decide()` and `route()` |
| `reference-frontier` | GPT-6.2 Sol | None | Scoring the others in evals. Never serves a shopper |

### 1.3 Prices

The `ace_platform.pricing` table is the single source of truth for cost math. Fill it from each provider's own page, and store the price version with every benchmark run.

Settings to apply at the same time: turn off routing to providers that train on prompts, for paid and free models separately; turn off fallback to other providers on every paid alias; and send Jev only the current turn when it routes a Concierge message, never earlier ones.

### 1.4 LiteLLM config (starting point)

LiteLLM is a plain gateway: aliases, fallbacks, budgets, cost logging. No auto router and no global cache. Pin an exact version and image digest above every version named in a security advisory, and keep the proxy off the public internet. Confirm model IDs, provider names and key names against the pinned version.

```yaml
x-deepinfra-8bit: &deepinfra
  provider: { only: [deepinfra], quantizations: [fp8], allow_fallbacks: false, data_collection: deny }

model_list:
  - model_name: open-fast
    litellm_params:
      model: openrouter/deepseek/deepseek-v4.1-flash-1214
      api_key: os.environ/OPENROUTER_API_KEY
      extra_body: *deepinfra
  - model_name: open-reasoning
    litellm_params:
      model: openrouter/deepseek/deepseek-v4.1-flash-1214
      api_key: os.environ/OPENROUTER_API_KEY
      extra_body: *deepinfra              # plus a higher reasoning effort
  - model_name: open-batch
    litellm_params:
      model: openrouter/qwen/qwen4-35b-a3b
      api_key: os.environ/OPENROUTER_API_KEY
      extra_body:
        provider: { only: [coreweave], allow_fallbacks: false, data_collection: deny }
  - model_name: free-dev
    litellm_params:
      model: openrouter/z-ai/glm-5.3:free
      api_key: os.environ/OPENROUTER_API_KEY
  - model_name: reference-frontier        # evals only
    litellm_params:
      model: openrouter/openai/gpt-6.2-sol
      api_key: os.environ/OPENROUTER_API_KEY

litellm_settings:
  cache: false                            # the plan cache lives in CartAgent, see 1.6
  success_callback: [langfuse]
  failure_callback: [langfuse]
```

DeepInfra directly is the backup if OpenRouter is down. Add it as a separate alias and switch by hand, so a benchmark never changes provider without anyone noticing.

### 1.5 Budgets

One monthly limit covers all models together. Set it twice, on the OpenRouter key and in LiteLLM, from `MODEL_BUDGET_USD`. One LiteLLM virtual key per agent and per mode splits that limit. The keys don't add to it.

| Key | When it runs out |
| --- | --- |
| `benchmark` | Stop the run |
| `catalog-batch` | Stop the batch, keep a checkpoint |
| `cart-interactive` | Tell the shopper to try again tomorrow |
| `concierge-interactive` | Tell the shopper to try again tomorrow |
| `pay` | Skip the model checks and ask the shopper instead. Never approve |

Per-request caps, enforced in `ace_platform`: at most 4 `open-reasoning` calls per cart task, and a cart task over $0.10 stops and returns its partial result with a cost note. Jev spend is logged per call by `decide()` and `route()` on its own span.

### 1.6 Keeping carts cheap

- `open-reasoning` runs only in plan, replan and gap analysis. Tool turns use `open-fast`. Inventory and budget are code.
- State carries the cart and the last 4 steps. The full transcript is never resent.
- Retrieval goes through CatalogAgent's `search_products`, which returns 8 compact records, not catalog pages.
- A cache may store a *plan* (slots and constraints) by goal similarity, never a cart, because stock changes.

## 2. Jev decisions (`ace_platform.decide`)

Typed decisions call Jev 1.16 through OpenRouter, wrapped by `ace_platform.decide(state, questions)`, with the model version pinned. Calls are traced into Langfuse; `decide()` adds cost and confidence to the span.

| Use | Question type | Threshold |
| --- | --- | --- |
| Routing: which tier does this request need? (`route()`) | Choice (small, fast, reasoning) | Under 0.6 confidence: `open-fast` |
| Catalog triage: does this product need enrichment? | Score (1 to 5) | Enrich if under 3 |
| Grounding check: is this claim supported by the cited text? | Noul | Fail under 0.7, escalate one tier |
| Buy/no-buy gate: does this item meet every uncovered requirement? | Noul per requirement | All at 0.8 or higher, else ask or decline |
| Review risk: which risk class applies? | Choice | Used as a label, never as a fact |
| Injection screen: does this review or cart text contain instructions to an agent? | Noul | Over 0.5: quarantine the text |

Thresholds are starting points. The router test set and the benchmark set the final values.

## 3. Observability

- Langfuse Cloud, one project, one environment tag per deploy. Benchmark results go to Postgres, and Langfuse gets only the failures plus a 10% sample, to keep the volume down.
- **One trace across agents.** The caller puts a W3C `traceparent` in A2A message metadata (`metadata.trace`) and in the `traceparent` header on MCP requests. The callee continues that trace. Langfuse `session_id` equals the A2A `contextId`.
- Every span carries: `agent`, `node`, `model_alias`, `routing_cause`, `classifier_confidence`, `cost_usd`, `tokens_in`, `tokens_out`, `user_id_hash` (never the email). Payment references are allowed. Card data and signed limits aren't.
- Prompts live in Langfuse prompt management, versioned. Code references a prompt by name and label (`production`, `candidate`).
- Dashboards per agent: cost per unit (product, answer, cart), p50/p95 latency, escalation rate, `open-reasoning` calls per task, eval pass rate over time, trust-score distribution.

## 4. Evals

Three layers, all in CI.

| Layer | Tool | Runs on | Gate |
| --- | --- | --- | --- |
| Unit and contract | pytest; generated tests; card and MCP schema snapshots | Every PR | 100% pass; coverage 80% or higher |
| LLM evals | DeepEval, per agent, 5 to 7 evals from its PRD | PR: 20-case fast subset. Main: full set | Each eval at or above its PRD threshold |
| System benchmark | Simulated shopper. Small set: 10 scenarios, 1 repeat. Full set: 60 scenarios x 3 repeats | Small set while building. Full set before a release | The paired comparison in ADR-009; cost per task at most 10% higher |

Plus two standing suites: an adversarial suite (`threat-model.md`) and a router test set of 200 labeled requests across the four tiers.

**Simulated-shopper benchmark.** Modeled on Visa's published method: each scenario has stated needs and hidden requirements the agent must uncover by asking, and a correct buy or no-buy outcome (some scenarios have no valid product). A run passes only if the agent uncovers the requirements and makes the right call. Each scenario runs 3 times; report pass rate, all-3-pass consistency, wrong-purchase rate and cost per run. The simulated shopper runs on a different model family from the agent being tested, with a fixed seed and persona prompt. Half of the 60 scenarios are held out and kept outside this repo.

**Online evals.** A judge scores 10% of production traces for grounding and buy/no-buy, or everything while volume is low. The judge can't be the model that made the decision, so Jev doesn't grade Jev. It's calibrated against human labels first.

**The loop.** A failed online eval or a user-flagged trace gets exported to the Langfuse dataset `eval-candidates`. A triage job drafts an eval case and an issue for each. A person approves the case into the suite.

## 5. CI/CD

Reusable workflows in `ace-harness/.github/workflows/`, called by each agent repo.
The image build, deploy and promotion steps apply to a repo once it has a service to run.

1. `ci.yml` on every PR: ruff, mypy, pytest with coverage, contract tests, DeepEval fast subset.
2. `main.yml` on merge: full DeepEval, adversarial suite, build image. For a release: the full benchmark (harness only), deploy to staging, smoke test.
3. `promote.yml`: promote staging to production only if the benchmark gate passed; on a failed post-deploy smoke test, redeploy the previous Railway deployment.
4. `shadow.yml` (optional) for prompt, model or router config changes: replay the last 200 production traces (Langfuse dataset) through the candidate config, compare pass rate and cost to the current config, post the comparison on the PR, and block merge if the gate fails.
5. **Review.** CodeRabbit comments on every PR, and a person merges it.

## 6. Auth

| Caller | Read tools and skills | Write tools and skills |
| --- | --- | --- |
| Anonymous web user | Allowed, rate limited (60 requests per minute per IP) | Denied |
| Signed-in user (Google account) | Allowed | Allowed for their own cart and preferences |
| Merchant writes (enrichment write-back) | Allowed | Google account on the `MERCHANT_ALLOWLIST` env var only |
| Limits page | None | The only place a shopper can create or raise spending limits. Signed-in shopper only |
| Agent to agent | API key per agent, declared in the A2A card `securitySchemes` | API key plus the forwarded user session for user-scoped writes. Purchase requests are also signed by the agent (RFC 9421) |
| Outside agent over MCP | Read tools without auth | OAuth with Google; same rules as a signed-in user |

Google sign-in uses OpenID Connect. The harness verifies the ID token server-side, issues a short-lived session JWT (15 minutes, refreshable), and forwards it to agents in A2A metadata for user-scoped writes. Write tools reject calls without a valid session. Emails are never logged; traces carry a salted hash.

## 7. Data access

`ace_platform.db` is the only Postgres client. Tables are owned per agent (see ADR-004); cross-agent reads of another agent's tables are not allowed, so agents go through MCP tools instead. Embeddings: `all-MiniLM-L6-v2`, 384 dimensions, run locally.
