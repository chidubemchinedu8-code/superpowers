---
description: Source, screen, and rank Atlanta on-market wholesale deals against the IBUYHOMES buy box
argument-hint: [market or filter, e.g. "East Point 3bd under 200k"]
---

Invoke the **sourcing-distressed-deals** skill, then run the engine.

1. Run the pipeline and show the top of the list:

```bash
cd deal-sourcing && python3 -m atl_deals run
```

2. Read `out/deals.csv` and `out/review.csv`. If arguments name a sub-market or
   filter (e.g. `$ARGUMENTS`), filter the rows to it before presenting anything.

3. For each deal you present, give one line per property with: address, beds/sqft,
   list price, ARV **and comp count**, MAO, spread %, grade, distress band, and
   contact. Cite the remark that makes the seller motivated.

4. Any property with no reachable contact, fewer than 3 comps, or a pre-1950 build
   goes under a **Needs a decision** heading with the specific missing item — never
   in the deal list.

5. If asked to publish, print the connector payload for the tab and push it:

```bash
python3 -m atl_deals payload Deals --limit 25
python3 -m atl_deals payload Review --limit 25
```

Never present a property as a deal without a positive spread at 70% MAO, and never
invent a comp, a price, or a phone number.
