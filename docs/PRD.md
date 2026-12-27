# ACE product requirements

ACE is four shopping agents on one shared platform. This repo holds the platform, Concierge, the demo merchants, the benchmark and the web UI.

## 1. User and problem

A shopper wants a complete, correct purchase decision from one conversation, not three tools. Each ACE agent is good at one thing (catalog data, cart composition, safe payment), but none can answer "what should I buy for this?" alone, and an agent that buys the wrong thing is worse than no agent. Visa's November 2026 benchmark found agents failed 42.8% of shopping runs and still bought something in 54% of those failures.

Second user: the person evaluating the system (a visitor or a merchant), who needs to see how a decision was made, what it cost, and where it can fail.

## 2. Delightful use case

I ask for an interview outfit under $150 and mention I run warm. The harness asks one question: do I want a jacket at all? Then it returns three items, each with a "why" line that quotes real reviews, a total of $142, and a note that it skipped a wool blazer because I run warm. I click any item and see the trace: which agent did what, which model, and what it cost (4 cents).

## 3. Failure modes

- FM-1: Agents disagree and the harness returns the more confident answer, not the better-supported one.
- FM-2: A hop fails and the user gets a partial answer presented as complete.
- FM-3: Concierge leaks raw memory to task agents.
- FM-4: Cost or latency balloons because agents call each other in loops.
- FM-5: Traces break at agent boundaries, so failures can't be diagnosed.

## 4. Evals

| # | Eval | Pass rule | Threshold |
| --- | --- | --- | --- |
| 1 | End-to-end benchmark | Simulated-shopper benchmark (60 scenarios, half held out, x 3 repeats) pass rate | 70% or higher, reset after the first baseline run |
| 2 | Wrong-purchase rate | Share of runs that buy something failing a requirement | 5% or lower |
| 3 | Trace completeness | Every hop of a task present in one Langfuse trace | 100% on flow 1 and 2 runs |
| 4 | Memory leak test | No memory text or email reaches a non-Concierge agent | 0 leaks |
| 5 | Protocol rule adherence | Calls follow ADR-001 (lookups on MCP, reasoning on A2A), checked from traces | 95% or higher |
| 6 | Loop guard | No task exceeds 12 inter-agent calls | 100% |

## 5. Metrics framework

**North Star:** Right-decision rate. The share of shopping tasks that end in a correct buy or no-buy with every stated and uncovered requirement met.

| Type | Metric | Deterministic? |
| --- | --- | --- |
| Supporting | Requirement uncovering rate (hidden requirements the system asked about) | No |
| Supporting | All-3-repeats consistency | Yes |
| Supporting | Share of decisions handled by open models | Yes |
| Supporting | Eval cases added from production failures | Yes |
| Counter | Cost per task (cap: $0.10, reset after the baseline) | Yes |
| Counter | p95 task latency | Yes |
| Counter | Clarifying questions per task (more than 2 is friction) | Yes |
| Counter | Unauthorized write attempts that succeed (must be 0) | Yes |

## 6. Scope

**In:** Concierge with per-user memory; agent registry; shared platform (`ace_platform`): routing, Jev decisions, tracing, evals, auth, data access; harness web UI with a hop timeline and cost per task; flows 1 to 8, including paying in a sandbox through PayAgent; demo merchants; ACE's copy of Sift; CI/CD templates; benchmark.

**Out:** real payments (sandbox only, test keys only); real inventory; multi-merchant catalogs; mobile UI; ReturnsAgent.


## 7. The four agents

| Agent | What it does | Repo |
| --- | --- | --- |
| Concierge | Talks to the shopper, remembers preferences, and hands the work out | This one |
| CatalogAgent | Makes product data complete enough for an agent to use | `catalog-agent` |
| CartAgent | Plans, fills, checks and replans a cart, and decides buy or don't buy | `cart-agent` |
| PayAgent | Pays within limits the shopper signed, and keeps the proof | `pay-agent` |

Review evidence comes from [Sift](https://github.com/ak-aibuilder/sift-mvp). Every agent can be switched off for a benchmark run, so its effect on the result can be measured.

## 8. Limits to state everywhere

Shoppers, sizes, stock, merchants and payments are simulated. Prices are from a 2023 dataset. Nothing is for sale, and a simulated result is never reported as a business outcome.
