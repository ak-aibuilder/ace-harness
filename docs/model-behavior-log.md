# Model behavior log

What the models inside ACE did that nobody expected, and what changed because of it. Add an entry when it happens, good surprises included.

## Predicted failures

From [PRD.md](PRD.md), section 3. Mark each one seen, not seen or fixed.

| ID | Prediction | Status |
| --- | --- | --- |
| FM-1 | Agents disagree and the harness returns the more confident answer, not the better-supported one. | Not tested |
| FM-2 | A hop fails and the user gets a partial answer presented as complete. | Not tested |
| FM-3 | Concierge leaks raw memory to task agents. | Not tested |
| FM-4 | Cost or latency balloons because agents call each other in loops. | Not tested |
| FM-5 | Traces break at agent boundaries, so failures can't be diagnosed. | Not tested |

## Entries

Newest first. Quote only made-up or shortened text, never a full customer review.

```
### Short title
Date and ticket:
Model:       alias, exact model, provider, prompt version
Failure:     an ID from above, or "new"
Happened:
Trigger:     the smallest input that shows it
Changed:     prompt, code, model, or nothing
Test:        the test or eval case that would catch it again
```
