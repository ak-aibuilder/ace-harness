# ADR-002: Python and LangGraph for every agent

Status: Accepted.

## Context

The agents share model calls, tracing, evals and contracts. LangGraph's A2A support runs locally for Python, but for TypeScript only in its cloud deployment. DeepEval is Python too.

## Decision

- Every agent is Python 3.12, built with LangGraph, with an A2A endpoint.
- Packages: `uv`. Lint: `ruff`. Types: `mypy --strict`.
- UIs are Next.js and talk to the agents over HTTP and A2A.
- Serving: mount the [Apache-2.0 A2A Python SDK](https://pypi.org/project/a2a-sdk/1.4.1/) on FastAPI. Keep graph execution in the MIT-licensed LangGraph library. The adapter owns the HTTP and JSON-RPC boundary.

## Local verification

From the repository root, run:

```bash
uv sync --locked
uv run pytest -q tests/test_a2a.py
```

The test sends JSON-RPC `SendMessage` through FastAPI to a one-node graph and checks that the agent replies with `received ping`. The [A2A 1.0.1 specification](https://a2a-protocol.org/v1.0.1/specification/) uses the major and minor version in the header, so the request sends `A2A-Version: 1.0`. This verifies a local request and response. It does not establish full protocol conformance.

## Alternatives rejected

- **LangGraph Agent Server.** [langgraph-api 0.20.7](https://pypi.org/project/langgraph-api/0.20.7/) documents local operation and opt-in v1 JSON-RPC serialization. It explicitly limits that claim to wire format. Its [Elastic License 2.0](https://www.elastic.co/licensing/elastic-license) restricts offering substantial server functionality as a managed service. Local use is possible, but we prefer a permissive serving layer that can be redistributed and hosted without that restriction. This license choice ruled out Agent Server before runtime testing.

- **A mix of TypeScript and Python agents.** It shows interoperability, but costs local A2A development and splits evals across two languages.
- **Claude Agent SDK or OpenAI Agents SDK.** Both are good. LangGraph's explicit graph makes fixed model routes easy to see and test.

## Consequences

- The UI is the only TypeScript in the project.
- Shared code ships as one Python package, `ace_platform`.
