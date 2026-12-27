# ADR-006: Public reads, Google sign-in for writes, API keys between agents

Status: Accepted

## Context

Visitors should be able to try ACE without friction. Writes (carts, preferences, payments, catalog changes) must never be anonymous.

## Decision

- **Reads** are anonymous and rate limited per IP.
- **Writes** need Google sign-in through OpenID Connect. The harness verifies the ID token on the server and issues a 15-minute session JWT, forwarded to agents in A2A metadata.
- **Merchant writes** also need the account to be on `MERCHANT_ALLOWLIST`.
- **Payment writes** need a signed-in shopper. Spending limits can only be created on the limits page, never through a tool. Agents that ask for a purchase also sign each request.
- **Agent to agent:** one API key per agent, declared in its A2A card.
- **Outside MCP clients:** OAuth with Google for write tools, same rules as a signed-in user.
- Emails are never logged or traced. A salted hash stands in.

## Alternatives rejected

- **Everything anonymous.** Anyone could fill carts, overwrite the catalog or use up the model budget.
- **Everything behind sign-in.** Visitors leave before they see anything.
- **Email and password.** More to secure and nothing to gain.

## Consequences

- The threat model covers unauthorized writes and token replay.
