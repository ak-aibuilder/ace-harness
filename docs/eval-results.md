# Eval results

Measured results only. What each eval checks and how it passes is in [PRD.md](PRD.md), section 4.

## Latest

| # | Eval | Pass line | Latest result |
| --- | --- | --- | --- |
| 1 | End-to-end benchmark | 70% or higher, reset after the first baseline run | Not run |
| 2 | Wrong-purchase rate | 5% or lower | Not run |
| 3 | Trace completeness | 100% on flow 1 and 2 runs | Not run |
| 4 | Memory leak test | 0 leaks | Not run |
| 5 | Protocol rule adherence | 95% or higher | Not run |
| 6 | Loop guard | 100% | Not run |

Pass lines reset from a baseline show the first measured value once it exists.

## Runs

Newest first. Keep every run, failed ones included. A new test set or pass line starts a new version, and results from different versions aren't compared.

### Shared Python checks

Strict mypy initially reported two errors in the A2A probe. After the probe used typed graph state, Ruff and mypy passed, and pytest reported 3 passed with one A2A tracing deprecation warning. Both workspace packages imported successfully. Coverage reported 100% across 0 executable package statements.

On a separate package fixture, the coverage gate passed at 100% and exactly 80%, and failed at 60%. The report originally rounded 159 of 200 covered statements up to 80%. With explicit precision the same run failed at 79.5%. A failing assertion and a type error in a test each failed the corresponding check.

```
### HAR-0: what changed
Date and commit:
Version:     test set, prompts, model and provider
Command:
Result:      each eval, with cases passed out of cases run
Failures:    which cases, and why
Cost:        tokens in, cached and out, and the prices used
```
