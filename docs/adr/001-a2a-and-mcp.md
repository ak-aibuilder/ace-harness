# ADR-001: A2A between agents, MCP for tools

Status: Accepted

## Context

ACE's agents call each other, and outside assistants must be able to use them. Two open standards cover this. MCP standardizes how an agent uses a tool. A2A standardizes how one agent hands work to another. The Linux Foundation hosts both.

## Decision

Every agent exposes both:

- An **A2A agent card** at `/.well-known/agent-card.json` and an A2A JSON-RPC endpoint, for work that needs the callee to reason.
- An **MCP server** for typed tools, for lookups and writes.

The rule for any call between agents: **if the callee has to reason, use A2A. If it's a lookup, use MCP.** "Find substitutes under $40 that fit like a size M" is A2A. "Get product B07X" is MCP. Running a full agent loop for a database read wastes tokens and time.

## Alternatives rejected

- **MCP only, with agents wrapped as tools.** Loses task lifecycle, streaming and long-running tasks such as a 2,000-product enrichment, and hides the callee's reasoning from traces.
- **A2A only.** Forces outside assistants that speak MCP to adopt A2A, and makes simple lookups expensive.
- **Direct HTTP between agents.** No discovery and no standard contract.

## Versions

- **A2A 1.0.1**, the stable release.
- **MCP specification 2026-07-28.** Its stateless core lets any request land on any server instance. Don't use the features it deprecates (Roots, Sampling, Logging).

## Consequences

- Each agent maintains two contracts. Both are snapshot-tested in CI, and a drift fails the build.
- Traces must cross both protocols (ADR-008).
- Signed agent cards are a stretch goal.
