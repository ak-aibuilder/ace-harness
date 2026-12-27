# ADR-005: 2,000 products from Amazon Reviews 2023, plus a 25,000-product audit set

Status: Accepted

## Context

A few dozen products are enough for a demo and too few to measure failure rates. Amazon Reviews 2023 has reviews and item metadata with prices. Its Clothing, Shoes and Jewelry category is large enough to filter hard and still suits outfit shopping.

## Decision

- **Working set:** 2,000 products, served by every agent. About 300 also have reviews loaded in ACE's copy of Sift.
- **Filters:** a real price above 0, at least 30 reviews, and a title.
- **No filter on how complete a description is,** so CatalogAgent has real gaps to fix.
- **Audit set:** 25,000 products, audited by code only. Never enriched or served.
- **Sizes and stock are simulated.** Only 3.2% of eligible products in a random sample have a size field.
- **The data stays out of the repos.** The dataset's terms are unclear for customer reviews, so the repos carry the curation script and 50 made-up products.

Full rules are in `specs/dataset.md`.

## Alternatives rejected

- **Mixed categories.** They break outfit composition.
- **Filling in missing prices.** An agent reasoning over invented prices is exactly the failure ACE should expose.
- **Enriching 100,000 products.** A bigger number that measures nothing more.

## Consequences

- Prices reflect the 2023 crawl, and the README says so.
- The share of missing prices is measured during curation and reported.
