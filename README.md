# ace-harness

ACE is four shopping agents that work as one. A shopper states a goal ("interview outfit under $150, I run warm") and gets back a cart with evidence for every item, or an honest "don't buy." If they've set spending limits, ACE can pay for it too, in a sandbox, and prove what happened.

| Agent | What it does | Repo |
| --- | --- | --- |
| Concierge | Talks to the shopper, remembers preferences, hands the work out | This one |
| CatalogAgent | Makes product data complete enough for an agent to use | `catalog-agent` |
| CartAgent | Builds and checks the cart, and decides buy or don't buy | `cart-agent` |
| PayAgent | Pays within limits the shopper signed, and keeps the proof | `pay-agent` |

This repo also holds the shared platform (`ace_platform`), the agent registry, the demo merchants, the shopper benchmark and the web UI. Review evidence comes from [Sift](https://github.com/ak-aibuilder/sift-mvp).

**Status:** in development. The design is here first, and code follows.

## Read next

- [What ACE does and how it's measured](docs/PRD.md)
- [The eight flows](docs/specs/flows.md)
- [Shared contracts](docs/specs/contracts.md) and the [platform spec](docs/specs/platform.md)
- [Threat model](docs/specs/threat-model.md)
- [Dataset](docs/specs/dataset.md)
- [Why it's built this way](docs/adr/)
- [Eval results](docs/eval-results.md), [data readiness](docs/dataset-readiness.md) and [model behavior](docs/model-behavior-log.md)
- [Working in this repo](docs/DEVELOPMENT.md)

Shoppers, sizes, stock, merchants and payments are simulated. Prices come from a 2023 dataset, and the data itself isn't in the repo. Nothing here is for sale.
