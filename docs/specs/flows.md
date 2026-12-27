# End-to-End Flows

Eight flows. Each has a trigger, a sequence, acceptance criteria (AC), its eval, and how it fails safely. A flow ships when every AC item passes.

These are the flows across agents. What each agent does inside them, and the tests it owns, is in `docs/flows-and-tests.md` in that agent's repo.

Review evidence comes from ACE's copy of Sift, which holds about 300 of the 2,000 products. For any other product, the answer says "no review evidence" and never guesses.

## Flow 1: Product verdict ("should I buy this?")

**Trigger:** a shopper asks about one product with a need, such as "Is B07X good for wide feet, size 10?"

**Sequence**
1. Concierge derives constraints (size 10, wide feet) and sends `product_verdict` to CartAgent over A2A.
2. CartAgent calls CatalogAgent MCP `get_product` and `get_facets` (lookups).
3. CartAgent gets review evidence from Sift (`review_evidence` over MCP, aspects: fit, width, 10 reviews) and the star breakdown, then judges the risk itself.
4. CartAgent runs the Jev buy/no-buy gate per requirement and returns buy, don't buy, or ask.

**AC**
- One Langfuse trace with spans from Concierge, CartAgent, CatalogAgent and Sift's calls; no orphan spans.
- Every claim in the verdict links to `Evidence`; review quotes are verbatim.
- If size 10 is not offered, the verdict is "don't buy" with the reason, not a substitute.
- p95 latency under 12 s on `open-fast`.

**Eval:** grounded verdict rate on 50 product-need pairs, threshold 90%.
**Fails safe:** any agent timeout returns "can't verify" with what was checked.

## Flow 2: Goal to cart with evidence (flagship)

**Trigger:** "Business-casual outfit for a job interview, under $150, I run warm."

**Sequence**
1. Concierge derives constraints and sends `compose_cart` to CartAgent.
2. CartAgent's plan node (`open-reasoning`) decomposes slots and lists requirements, including ones it must ask about.
3. If a requirement can't be inferred, CartAgent returns `input-required` with at most 2 questions.
4. Execute loop (`open-fast`): `find_products` on CatalogAgent (A2A), then MCP lookups.
5. Review evidence from Sift per candidate, where Sift has the product. CartAgent judges the risk.
6. Verify node: budget math in code, Jev gate per requirement, inventory check in code.
7. Return the cart, "why this item" per item with evidence, total, and buy/no-buy.

**AC**
- Budget never exceeded (deterministic test).
- At most 4 `open-reasoning` calls; cost reported per cart.
- Items outside Sift's products are marked "no review evidence."
- When no valid cart exists, the answer is no-buy with a gap report, never a near miss sold as a match.
- Trust score per item written to Langfuse.

**Eval:** simulated-shopper benchmark, 60 scenarios (half held out) x 3 repeats. Report pass rate, all-3 consistency, wrong-purchase rate, questions per scenario, cost per run. Gate: pass rate at or above 70% and wrong-purchase rate at or under 5% (starting values, reset after the first baseline run).
**Fails safe:** over-budget or unverifiable item gets dropped and reported, not silently swapped.

## Flow 3: Review-aware substitution

**Trigger:** an item in a composed cart goes out of stock (simulated event), or the shopper says "too expensive."

**Sequence:** CartAgent `replan_cart` sends `propose_substitutes` to CatalogAgent, gets Sift's evidence for both products on the aspect that mattered for the original pick, compares them itself, then rechecks the budget and requirements.

**AC**
- The substitute keeps every hard constraint; the changed attributes are listed.
- The comparison cites reviews for both the original and the substitute, or says which one has none.
- Budget rechecked in code after the swap.

**Eval:** 40 stockout events; substitution acceptable rate (LLM judge plus deterministic checks), threshold 85%.

## Flow 4: Gap to enrichment loop

**Trigger:** a goal fails because products lack attributes (for example, no `fit` facet, so "relaxed fit" can't be filtered).

**Sequence**
1. CartAgent `report_gaps` names the missing attributes and the affected ASINs.
2. CatalogAgent `mine_attributes` reads Sift's `review_evidence` for those ASINs and stages evidence-backed attributes.
3. CatalogAgent `apply_enrichment` merges the staged change with provenance (merchant write).
4. The same goal re-runs.

**AC**
- Every merged attribute has review evidence and a support count of at least 3 reviews.
- No attribute merged without evidence (fabricated-attribute rate is 0 on the test set).
- Before and after pass rate on the same 20 goals is reported.

**Eval:** pass-rate lift on the 20 gap goals, which use products Sift holds; fabricated-attribute rate.

## Flow 5: Returning shopper

**Trigger:** a signed-in shopper who previously said "I'm a size M and I avoid wool" asks for a sweater.

**Sequence:** Concierge loads memory, derives constraints, tells the shopper what it's using ("Using size M, no wool"), and sends only the constraints to CartAgent.

**AC**
- Clarifying questions drop versus the same goal with no memory.
- Leak test: no message to another agent contains memory text verbatim or the user's email. Sift and PayAgent count too.
- "Forget me" deletes the namespace; the next request asks again.

**Eval:** questions per goal with and without memory on 20 goals; leak test must be 0 leaks.

## Flow 6: Merchant batch run

**Trigger:** a merchant (allowlisted Google account) starts a batch over all 2,000 products.

**Sequence:** CatalogAgent enriches all 2,000 from product data, mines attributes from Sift's evidence for the 300 or so it holds, merges with provenance, and re-audits. The report shows tier shift and cost, with the two groups separate.

**AC**
- Checkpointed: a crash resumes without redoing finished products.
- Report includes tier distribution before and after, cost per product, escalation rate, and a sample of 50 merged attributes for human review.

**Eval:** fabricated-attribute rate on the 50-sample, under 2%; tier shift reported.

## Flow 7: Outside personal agent

**Trigger:** Hermes (or Claude Desktop) is configured with the harness's MCP endpoints and Concierge's A2A card.

**Sequence:** the outside agent searches with CatalogAgent's read-only MCP tools, then asks Concierge over A2A to compose a cart.

**AC**
- A setup guide, `docs/outside-agents.md`, works from a clean Hermes install.
- Read tools work without auth; write tools refuse until Google OAuth completes.
- Contract tests pass against an outside client.

**Eval:** the contract test suite run from an outside MCP client.

## Flow 8: Pay within my limits

**Trigger:** a shopper who has signed spending limits asks ACE to buy the cart from flow 2.

**Sequence**
1. The demo merchant signs the final cart, with prices read from the database.
2. CartAgent sends PayAgent the signed limits and the signed cart (`authorize_purchase` over A2A).
3. PayAgent checks the agent, the limits, the cart and the risk signals, then approves, asks or declines. The rules are in the `pay-agent` repo.
4. An approved cart is paid in Stripe's sandbox, by approval ID only.
5. The shopper can ask for a refund or dispute the purchase.

**AC**
- One trace from goal to sandbox receipt, with an approve, an ask and a decline shown.
- No unauthorized approval on PayAgent's attack set.
- A repeated request pays once and returns the first answer. Two requests at once can't both spend the same budget.
- The payment moves only through the states in PayAgent's contract, and ends in step with Stripe even when webhooks repeat or arrive out of order.
- Every decision is in the hash-chained log, and changing an entry makes the checker fail.
- Refunds and disputes: the right cause, and every evidence sentence links to a log entry.

**Eval:** PayAgent's attack and valid-purchase sets.
**Fails safe:** if PayAgent can't check something, it asks or declines. It never approves.
