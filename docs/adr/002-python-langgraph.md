# ADR-002: Python and LangGraph for every agent

Status: Accepted. How A2A is served is still open.

## Context

The agents share model calls, tracing, evals and contracts. LangGraph's A2A support runs locally for Python, but for TypeScript only in its cloud deployment. DeepEval is Python too.

## Decision

- Every agent is Python 3.12, built with LangGraph, with an A2A endpoint.
- Packages: `uv`. Lint: `ruff`. Types: `mypy --strict`.
- UIs are Next.js and talk to the agents over HTTP and A2A.
- Serving: LangGraph Agent Server if its A2A endpoint works locally under a license that suits this project. Otherwise `a2a-sdk` mounted on FastAPI. A short spike settles it, and the result is recorded here.

## Alternatives rejected

- **A mix of TypeScript and Python agents.** It shows interoperability, but costs local A2A development and splits evals across two languages.
- **Claude Agent SDK or OpenAI Agents SDK.** Both are good. LangGraph's explicit graph makes fixed model routes easy to see and test.

## Consequences

- The UI is the only TypeScript in the project.
- Shared code ships as one Python package, `ace_platform`.
