# Screening every listing in a market

Hand-screening a city produces one market per pass and misses whole
categories of house. `atl_deals screen` replaces that.

```bash
python -m atl_deals screen \
    --config config/buybox.memphis.json \
    --listings data/memphis_inventory.csv \
    --out reports/memphis_ranked.csv
```

5,000 listings grade in about 0.1 seconds. Nothing is dropped.

## How it changed

The old buy box asked one question: does this clear MAO **at the asking
price**? A house priced $6,000 above the ceiling scored as a failure, which
threw away the most workable inventory in a market. The screener instead
answers *how much discount is required*, and never throws a row away.

## The bands

| Band | Meaning | Work it |
|---|---|---|
| **TAKE** | Clears at today's ask with real profit | Call first |
| **THIN** | Clears, but the profit does not justify the cash | Know about it |
| **NEGOTIATE** | Needs a discount you could plausibly win | Call with a number |
| **VERIFY** | Modelled profit is too large to believe | Check inputs before calling |
| **WATCH** | Needs a discount bigger than likely | Track for price drops |
| **PASS** | Unreachable | Ledger only |

**NEGOTIATE is the point of the rebuild.** In Memphis, 10 of 30 rows needed
under $17,000 off the ask. Under the old gate every one of those was a
rejection. They are the actual business.

## Why the model deducts rehab

The production underwriting deliberately does not model repairs — the
operator inspects and sets them. That is correct for one property and
impossible for a thousand listings. Without a first-pass figure a $19,000
boarded shell and a $19,000 tidy house score identically, which is exactly
how the first Memphis pass ended up ranking shells at the top.

Repairs are modelled by condition tier and flagged on every row. The
operator's inspection still overrides it.

| Tier | Rehab |
|---|---|
| TURNKEY | $5/sqft |
| FAIR | $20/sqft |
| LIGHT | $30/sqft |
| DISTRESSED | $45/sqft |
| SHELL | $60/sqft |

Tier is inferred from remarks when not set by a human, and the row records
which phrase decided it, so it can be argued with.

## Why size is adjusted

A ZIP's median $/sqft is an **average**, and large houses drag it down. Small
houses sell at a large premium per square foot. Measured in Memphis 38109,
all 800–916 sqft:

| Address | State | Price | $/sf |
|---|---|---|---|
| 3953 McCain Rd | sold as shell | $54,900 | $69 |
| 3981 Maynard Dr | sold as shell | $55,000 | $64 |
| 3759 McCain Rd | sold as shell | $65,000 | $72 |
| 3759 McCain Rd | remodeled ask | $130,000 | $145 |
| 3981 Hammett Dr | remodeled ask | $134,000 | $150 |

The same 899 sqft house both ways. A flat $91/sf band understated the
renovated value by about 65%, so small houses never ranked and the deals were
invisible.

Size factor: ≤900 sqft 1.60 · ≤1,100 1.45 · ≤1,300 1.30 · ≤1,400 1.00 ·
≤1,700 0.92 · ≤2,000 0.85 · larger 0.78.

## Not restrictive by default

The Memphis config removes the constraints that were excluding real deals:

- **No sqft floor.** `min_sqft: null`. Size is priced, not filtered.
- **Beds from 1.** A 2-bed at the right price sells.
- **Year built 1900.** Memphis stock is genuinely old.
- **Assignment-banned listings stay in.** The ban cannot reach a second
  closing once you are the vested buyer, so banning those rows would discard
  a double-close pipeline. They are flagged, not hidden.
- **Missing contact demotes, does not hide.** You are sourcing, not dialing.

## Two exits priced on every row

| Exit | Ceiling | Cost | You fund |
|---|---|---|---|
| Assignment | `0.70 × ARV − fee − rehab` | $0 | Nothing |
| Double close | same, minus $4,500 | ~$4,500 | Purchase + rehab |

Both appear on each row because they are different businesses. An assignment
earns a flat fee and takes no title; a double close earns the spread and
needs the cash.

## The sanity gate

A modelled profit above `max_profit_before_verify` ($75,000) routes to
**VERIFY** rather than the top of the list. That threshold is sized in
dollars on purpose: an earlier version used a percentage of ARV and flagged
the two best rows in Memphis, because real deals there sit at 20–30% of ARV
(993 Alaska is $27,000 against a $130,500 ARV).

## Files

- `atl_deals/condition.py` — condition tiers, size factor, ARV, rehab
- `atl_deals/opportunity.py` — grading and ranking
- `atl_deals/screener.py` — config, CSV in/out, CLI
- `config/buybox.memphis.json` — market config, bands, thresholds
- `test_screener.py` — 30 tests
