# ADR-010: Railway hosting and reusable GitHub Actions

Status: Accepted

## Context

ACE has four agents, a UI, Postgres, LiteLLM and a copy of Sift. They need simple deploys, quick rollback and one set of CI rules.

## Decision

- **Development runs locally in Docker,** with stand-ins for services a task doesn't need.
- **Railway hosts the demo.** Services: `pay-agent`, `catalog-agent`, `cart-agent`, `concierge`, `harness-ui`, `litellm`, `sift-ace`, `postgres`.
- A staging environment is created for a release and removed after.
- **Reusable GitHub Actions workflows** live in `ace-harness` and are called from each agent repo.
- Multi-stage Docker builds, one image per service.
- Secrets live in Railway variables and GitHub Actions secrets, never in a repo.

## Alternatives rejected

- **Kubernetes.** Too much to run for this size. The services are plain containers, so moving later stays possible.
- **Vercel for the agents.** Long-running A2A tasks and batch jobs don't fit serverless time limits.

## Consequences

- Hosting cost is reported separately from model spend.
- Rollback redeploys the previous version when a smoke test fails.
