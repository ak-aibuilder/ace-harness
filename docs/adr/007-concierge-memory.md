# ADR-007: Concierge owns user memory

Status: Accepted

## Context

An agent that talks to shoppers should remember sizes, tastes and budgets. The agents that do the work don't need any of that, only the constraints that follow from it.

## Decision

- **Concierge** is a thin LangGraph agent and ACE's front door.
- It stores memory in LangGraph's Postgres store, one namespace per user, that only Concierge can read.
- It passes other agents **derived constraints only** (`size: M`, `budget_max: 150`, `avoid: wool`), never raw memory or conversation history.
- Memory writes need a signed-in user and are shown to them ("I'll remember you wear a size M").
- Personal agents such as Hermes stay outside and call ACE over MCP and A2A, as any shopper's own agent would.

## Alternatives rejected

- **A personal agent as the front door.** They're built for one user, and their profiles aren't sandboxes.
- **Memory inside CartAgent.** Every agent that touches the user would then hold personal data.

## Consequences

- A leak test checks that no other agent receives memory text.
- "Forget me" deletes the user's namespace.
