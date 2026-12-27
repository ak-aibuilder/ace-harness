# ADR-009: Three eval layers gate CI, and production failures feed the suite

Status: Accepted

## Context

Visa's November 2026 benchmark found agents failed 42.8% of shopping runs and still bought something in 54% of those failures. "Does the agent buy the right thing" is the eval that matters most.

## Decision

1. **Unit and contract tests** on every PR, with at least 80% coverage.
2. **LLM evals** (DeepEval) per agent, defined in its PRD. A fast subset runs on PRs, the full set on main.
3. **A simulated-shopper benchmark:** 60 scenarios with hidden requirements and a correct buy or no-buy, 3 repeats each, before a release. A 10-scenario set runs during development.
4. **Standing suites:** adversarial tests and the router test set.
5. **Online evals:** a judge scores production traces for grounding and buy or no-buy. The judge can't be the model that made the decision, and it's calibrated against human labels first.
6. **The loop:** failed online evals and flagged traces become draft eval cases. A person approves each one.
7. **A release is compared with the last one on the same scenarios.** It's blocked if the right-decision rate falls 10 points or more, or if the 95% interval of the paired difference is entirely below zero. Cost may rise at most 10%.

## Alternatives rejected

- **A one-off eval report.** It goes stale with the next change.
- **A model as judge for everything.** Code checks come first (budget math, SKU existence, star counts). Judges are for meaning.
- **A fixed 1-point threshold.** It's smaller than the noise.

## Consequences

- The full benchmark costs a few dollars, so it runs before a release and not on every merge.
- Results are stored in `harness.benchmark_runs` and charted over time.
- Half the scenarios are held out. They aren't in this repo, so nobody can tune to them.
