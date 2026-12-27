# ADR-008: One Langfuse trace across every hop

Status: Accepted

## Context

One shopping task can touch four agents and several models. Debugging and cost both need one trace per task, not one per agent.

## Decision

- Langfuse Cloud is the single trace store. Hosting it ourselves needs a web service, a worker, ClickHouse, Redis and object storage, which is too much to run here.
- The caller sends a W3C `traceparent` in A2A message metadata and in the `traceparent` header on MCP requests. The callee continues the trace.
- The Langfuse `session_id` is the A2A `contextId`.
- Required span attributes are in `specs/platform.md` section 3.
- LiteLLM's callback logs every model call. `route()` and `decide()` log the routing cause, answer, confidence and cost on their own spans.
- Benchmark results are stored in Postgres. Langfuse gets the failures and a 10% sample.
- PayAgent's decision log lives in Postgres and never depends on Langfuse.
- Prompts are versioned in Langfuse.

## Alternatives rejected

- **LangSmith.** Works well with LangGraph, but Langfuse is open source, so hosting it ourselves stays possible.
- **Tracing each agent separately.** Can't answer "what did this cart cost" or "where did this task fail."

## Consequences

- Trace completeness is an acceptance test: every hop present, no orphan spans.
- CartAgent's trust scores are written as Langfuse scores.
