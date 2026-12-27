# ADR-003: Open models do the work, and routing lives in our code

Status: Accepted

## Context

Frontier models are the biggest cost risk in a shopping agent, and most steps don't need one. The choice of model has to be testable, and a benchmark is only fair if the model behind it doesn't change without notice.

## Decision

1. **LiteLLM is the only path to a language model.** It's a plain gateway: named aliases, budgets and cost logging. It doesn't classify requests.
2. **OpenRouter is the platform behind it**, with DeepInfra as the backup. Leaving is a config change.
3. **Open models serve every shopper**, planning included. A frontier model is only a reference in evals.
4. **A test picks the models,** using this project's own jobs, not a leaderboard.
5. **Fixed-job nodes get fixed routes.** No classifier for a step whose job never changes.
6. **A small decision model (Jev) routes only where difficulty varies,** through `ace_platform.route()`. It also makes typed decisions such as grounding checks and buy or no-buy gates, through `ace_platform.decide()`. It has to beat simple rules on a labeled test set, or it comes out.
7. **Escalate once.** When an output fails verification, retry one tier up, one time. This lives in our code.
8. **Every paid alias names one provider at 8-bit precision or better,** with fallback to other providers off, and never a provider that trains on prompts.

## Alternatives rejected

- **LiteLLM's auto router.** It's beta, its settings change between releases, and routing logic in YAML can't be unit tested.
- **Classifying every call.** Adds time and cost to calls whose tier is already known.
- **A frontier model everywhere.** Costs many times more per cart.
- **The cheapest listing for each model.** Those are often 4-bit copies, which would skew results.

## Consequences

- Open models fail more often than frontier ones, so thresholds come from evals, not intuition.
- The router has its own test set and regression gate.
- Pin LiteLLM and the decision model's version, and rerun the router tests on any upgrade.
