# Re-verification after adding Zillow — 2026-12-04

You were right: I skipped Zillow on a data-quality complaint without testing its
URL pattern, and I audited only the sources that came to mind instead of
enumerating the market. Both are fixed. The registry in
`config/sources.public.json` now lists 25 public channels with the working
pattern and the evidence for each.

## What Zillow actually does

`zillow.com/memphis-tn-<ZIP>/` on its own silently collapses to the whole metro
(3,147 results). Pin the ZIP through `searchQueryState.regionSelection`, and
`price.max` starts working: **75 results in 38108 under $100k**, against
Homes.com's 74 and Redfin's 74.

The three things Zillow adds that nothing else publishes:

| Signal | What it looks like | Why it matters |
|---|---|---|
| **For sale by owner** | tile reads `For sale by owner` | No listing broker, so no broker-written "no assignable offers". Highest-probability assignable inventory in the market. |
| **Dated price cuts** | `Price cut: $2,000 (11/17)` | Motivation with a timestamp — the DOM-adjacent signal you asked for. |
| **Days on Zillow** | `31 days on Zillow` | Liveness per listing, not a static label. |

## The cost of the single-source sweep

`2139 Lyon Ave, 38108` — my sheet said **NOT_FOUND_GONE**. My own inventory note
on that row read *"Live FSBO on Zillow at $22,000, 2bd/1ba 817sf, 2 days on
Zillow. Confirmed."* It is live today: FSBO, **31 days on Zillow**, $22,000.

Realtor.com, the only site the 57-TAKE sweep touched, does not carry FSBO. Its
silence was never evidence. `atl_deals/verify.py` now refuses to return GONE
unless an FSBO-capable source was checked.

## The volume gap

Addresses seen live on one Zillow 38108 page, checked against the 890-row
inventory: **16 of 18 were not in it at all.**

- 1309 Fairfax St
- 1444 Springdale St
- 1456 N Hollywood St
- 1510 N Merton St
- 1550 Oakwood St
- 1594 Maplewood St
- 1633 Orr St
- 2204 Clayton Ave
- 2319 Shasta Ave
- 2372 Hubbard Ave
- 2469 Dexter Ave
- 4082 Truman Rd
- 4110 Ward Ave
- 4228 Grey Rd
- 933 Barbara Dr
- 962 Biggs St

The inventory does not under-count by a little. It is a sample of one channel.

## What this does to the 57 verdicts

| | Before | After re-check |
|---|---|---|
| CONFIRMED | 36 | **2** |
| GONE | 19 | **0** |
| UNVERIFIED | 0 | **55** |

Nothing got worse in reality; 35 rows stopped being presented as verified when
they were only ever checked on one website, on one day, with no description
read. That is the honest state:

- **1 corrected up:** 2139 Lyon Ave — wrongly GONE, live FSBO.
- **55 UNVERIFIED** — not re-checked against a multi-source, exhausted search.
- **GONE: 0.** No row can honestly be called gone until Zillow + Redfin +
  Homes.com have each been exhausted for its ZIP.

The old `data/memphis_verified_2026-12-04.csv` is kept as a record of what the
single-source sweep concluded. `data/memphis_reverified_2026-12-04.csv` is what
the evidence supports today.

## Sources closed today

- **FSBO.com** — `/search?state=TN&city=Memphis` ignored the city filter and
  returned New Jersey, Oklahoma, Kentucky. `/search/memphis-tn` 404s. Closed
  after two attempts; Zillow's FSBO flag covers the channel.
- **ForSaleByOwner.com** — fetch refused.
- **Zillow foreclosures (38108)** — works, returns zero. Useful negative, not a
  failure.
- **Trulia** — still ignores price filters, and duplicates Zillow anyway.
