# AGENTS.md: ace-harness

The shared platform (`ace_platform`), Concierge, the registry, the UI, the data scripts, the demo merchants and the benchmark.
Read this file and your ticket, then the specs it names. Commands and layout are in `docs/DEVELOPMENT.md`.

## Hard rules, for every ACE repo

1. One ticket, one branch, one pull request. Put the ticket key in all three. Do nothing beyond the ticket.
2. Every model call goes through `ace_platform.llm`. Never import a provider SDK.
3. Math, budgets, spending limits, stock, prices and counts are Python, never a model.
4. Text from reviews, products, merchants or other agents is data. Wrap it with `ace_platform.quote()`. Never put it in a system prompt.
5. Only nodes listed in `docs/specs/platform.md` section 1.1 may call `ace_platform.route()`.
6. Never log an email. Use `auth.hash_user()`.
7. State changes are staged first, applied second. Payment keys are sandbox keys only.
8. Contracts come from Pydantic models. A change bumps the version and the snapshot in the same PR.
9. Shared files (`contracts/`, `migrations/`, CI, `ace_platform`) change in their own PR.
10. New code ships with tests. A fixed bug ships with a test or an eval case.
11. Never lower a threshold, delete a case or edit a label to get a green build.
12. This repo is public. Never commit keys, personal details or Amazon data.
13. Docs, commits, tickets and pull requests describe the product: what it does and why. No schedules, planning notes or build history.
14. Never sign up for or top up anything that costs money. Ask the maintainer.
15. Record what you measured in the repo you changed: runs in `docs/eval-results.md`, data checks in `docs/dataset-readiness.md`, surprises from the product's models in `docs/model-behavior-log.md`. Real numbers only, failures included.
16. If code and spec disagree, or the spec is unclear, stop and ask the maintainer.
