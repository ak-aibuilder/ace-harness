# Shared contracts: A2A skills and MCP tools

Each agent publishes an A2A 1.0.1 agent card at `/.well-known/agent-card.json` and an MCP server at `/mcp` implementing MCP specification 2026-07-28. Both contracts are snapshot-tested in CI: a change to a skill, a tool name or a schema fails the build until the snapshot and the card `version` are bumped together.

Schemas are defined once as Pydantic models in each agent's `contracts.py`; the agent card skills and MCP tool schemas are generated from them, never hand-written.

Contracts only grow. Between major versions you can add fields, never remove or rename them.

Rule ([ADR-001](../adr/001-a2a-and-mcp.md)): reasoning goes over A2A, lookups go over MCP.

This file holds what every agent shares, plus Concierge and Sift. Each agent's own contract lives in its repo, and that copy is the one that counts.

| Agent | Contract | A2A skills | MCP tools |
| --- | --- | --- | --- |
| CatalogAgent | `catalog-agent` | `find_products`, `propose_substitutes`, `audit_catalog`, `enrich_products`, `mine_attributes` | `search_products`, `get_product`, `get_facets`, `get_audit`, `stage_enrichment`, `apply_enrichment` |
| CartAgent | `cart-agent` | `compose_cart`, `product_verdict`, `replan_cart`, `report_gaps` | `get_cart`, `add_to_cart`, `remove_from_cart`, `create_checkout_intent` |
| PayAgent | `pay-agent` | `authorize_purchase` | `get_limits`, `get_decision`, `list_decisions`, `pay_approved`, `request_refund`, `open_dispute`, `revoke_limits` |

## Common types

```python
class ProductRef(BaseModel):
    asin: str                      # primary key everywhere

class Constraints(BaseModel):      # derived by Concierge, never raw memory
    budget_max: float | None = None
    size: str | None = None
    occasion: list[str] = []
    avoid: list[str] = []          # e.g. materials, brands
    must_have: list[str] = []

class Evidence(BaseModel):
    source: Literal["catalog", "review", "enrichment", "decision_log"]
    ref: str                       # asin, review_id, enrichment_id or log entry id
    quote: str | None = None       # verbatim, if from a review
    grounding_score: float | None  # Jev Noul, 0 to 1

class Cost(BaseModel):
    usd: float
    reasoning_calls: int
    model_aliases: list[str]
```

A2A message metadata, on every call between agents:

```json
{
  "trace": "<W3C traceparent>",
  "session": "<session JWT, only for user-scoped writes>",
  "constraints": { "...": "Constraints" },
  "budget_remaining_usd": 0.07
}
```

## Concierge

**A2A skills** (`concierge` card)

| Skill id | Input | Output | Notes |
| --- | --- | --- | --- |
| `shop` | user message | reply, cart or verdict, questions | Entry point for the UI and outside agents |
| `forget_me` | none (signed in) | confirmation | Deletes the user's memory namespace |

No MCP tools. Memory is never exposed as a tool.

## Sift (outside product, read-only)

[Sift](https://github.com/ak-aibuilder/sift-mvp) answers questions from customer reviews. ACE runs a copy with about 300 products. Sift owns its contract (version 0.1.0), and ACE doesn't change it.

| Interface | Name | What ACE uses it for |
| --- | --- | --- |
| MCP | `get_star_breakdown` | Exact counts per star |
| MCP | `review_evidence` (up to 10 reviews) | Evidence for CartAgent's risk call and comparisons, and for CatalogAgent's mining |
| MCP | `get_summary` | Pre-written summary |
| A2A | `answer_question` | One grounded answer with cited reviews |

Sift doesn't screen review text and leaves its grounding scores empty. ACE treats everything it returns as untrusted and checks quotes itself.

## Agent card requirements

- `name`, `description`, `version` (semver, bumped with the contract snapshot), `url`, `skills` (with input and output examples), `capabilities.streaming: true` for long-running skills, `securitySchemes` (API key for agents; OAuth for user-scoped writes).
- Signed cards: stretch goal.
