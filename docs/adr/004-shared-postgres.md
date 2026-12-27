# ADR-004: One Postgres with pgvector, tables owned per agent

Status: Accepted

## Context

Every agent needs the same product, identified the same way. Separate stores would mean separate backups, separate search indexes and constant syncing.

## Decision

- One Postgres 16 instance with `pgvector`.
- The ASIN is the product key everywhere.
- Each agent owns its tables and is the only writer:
  - `catalog.*` (CatalogAgent): `products`, `product_facets`, `enrichments` (with source field, model alias, prompt version and grounding score), `audits`, `relationships`
  - `cart.*` (CartAgent): `carts`, `cart_items`, `decisions` (with trust scores)
  - `pay.*` (PayAgent): limits, decisions, spend, approvals, payments, refunds, disputes, idempotency keys, webhook events and the decision log
  - `harness.*` (Concierge and the platform): `users` (hashed email), `sessions`, `eval_cases`, `benchmark_runs`
  - `sim.*` (data scripts): simulated sizes, stock and events, each row marked `synthetic: true` with its generator version and seed. Agents can read it, but enrichment and audits can't use it
- Agents read another agent's data only through that agent's MCP tools, never by SQL.
- Review text isn't in this database. It lives in ACE's copy of Sift.
- User memory lives in LangGraph's Postgres store under the `memory` schema, one namespace per user, readable only by Concierge.

## Alternatives rejected

- **A separate document store for the catalog.** Another store, another backup, and no shared vector index.
- **One schema that any agent can write.** Easy to build, impossible to reason about ownership.

## Consequences

- A test asserts that each agent's database role can write only its own schema.
- pgvector handles product search.
