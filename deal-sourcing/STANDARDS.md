# Operating Standards — single source of truth

**Last reconciled:** 2026-12-04
**Rule:** if a number lives in two places, one of them is wrong. This file is the
one that wins; everything else must point here.

---

## 0. The drift this file exists to stop

Seven values were being quoted differently across the repo, the Drive docs and
the old `wholesale-realestate` repo. They are reconciled below. Where the
operator's own recorded deal data contradicts a doc, **the deal data wins**.

| # | Value | Old / conflicting | Now | Why |
|---|---|---|---|---|
| 1 | MAO formula | `ARV×0.70 − repairs − $10k` | `ARV×0.70 − $10k` | Repairs are yours to set before an offer |
| 2 | Repair cost | Modelled at $22/35/50 per sqft | **Not modelled** | Operator sets it (`_condition` deleted) |
| 3 | Comps required | `3+` (README) vs `5` (RealVenture) | **5 liquid / 3 thin** | Flexes by real market depth |
| 4 | Comp lookback | `6 months` (README) vs `12 months` (config) | **12 mo hard, 6 mo preferred** | 12-mo window, priority given to 6-mo sales |
| 5 | Comp radius | `1.5 mi` (config) vs `1.0 mi` (Parkwood) | **1.5 mi max, 1.0 mi priority** | Parkwood used a 1-mi screen |
| 6 | Open anchor | `MAO × 85%` (old README) | **65% of asking** | `MAO×85%` > asking on 2 of 3 real deals |
| 7 | ARV method | `average $/sqft` (SKILL.md) vs `weighted median` (engine) | **weighted median**, 2-bed controlled | Average is moved by one outlier |
| 8 | Live deal asking | Parkwood $46,997 → $46,000; Atlanta $145k → ask $185k | **see §4** | Operator gave real asking/contract |

---

## 1. Buy box (acquisition)

| Criterion | Rule |
|---|---|
| Bedrooms | 3+ standard. 2-bed only with ARV ≥ $85k, ≥ 900 sqft, 3+ two-bed comps within 1 mi |
| Property type | No manufactured / modular / mobile |
| Size | Max 4,000 sqft |
| ARV band | $75,000 – $500,000 |
| Year built | 1950+; older = Review |
| Contact | Agent or seller phone/email must exist in the feed |
| Comps | **5 in a liquid market, 3 where thin** (§3) |

## 2. Underwriting

```
MAO        = 0.70 × ARV − $10,000 wholesale fee
open offer = 0.65 × asking          (lowball anchor; negotiate up)
spread     = MAO − asking
grade        A ≥ 15% spread · B ≥ 8% · C ≥ 0% · D < 0%
```

Repairs are **not** in this formula. You inspect, price the scope, then decide
the offer. The engine screens the asking price only.

**Guidance, not formula:** your three real deals closed at 78–92% of asking
(avg 83%). A 65% open reached all three, needing an average 27% lift. Realistic
target is therefore *65% open → ~80% settlement*, not 65%.

## 3. Comps

- **Count:** 5 in a liquid market (8+ sold comps within 1.0 mi), 3 where thin.
- **Window:** 12 months hard limit; sales inside 6 months get priority weight.
- **Radius:** 1.5 mi maximum; 1.0 mi priority.
- **Match:** same property type family, ±20% sqft, ±1 bed.
- **Subject-matching beats recency:** for a 2/1 subject, 2/1 comps control and
  larger 3-bed sales are context only. (Parkwood: the 2-bed set gave $102,000;
  naive averaging of the 3-bed sales would have overstated it.)
- **ARV:** weighted median $/sqft × subject sqft. Never a plain average.
- **Confidence:** `high` at 5+ comps and ≤15% dispersion; `medium` at the
  market's minimum; `low` otherwise, and low goes to Review.

## 4. Deals actually contracted

| ID | Address | ARV | Asking | Contracted | % of ask | Comps |
|---|---|---:|---:|---:|---:|---|
| HUD-001 | 1527 E Hudson St, Columbus OH | $219,100 | $120,000 | **$110,000** | 92% | 5 |
| PARK-001 | 45 E Parkwood Dr, Dayton OH | $99,600 (brief) / $102,000 (repo) | $46,000 | **$35,750** | 78% | 3–7 |
| ATL-001 | Atlanta GA 30318 | $245,000 | $185,000 | **$145,350** | 79% | **0** |

Source of truth: `data/calibration/deals_actual.csv`. Re-score any time with
`python3 -m atl_deals calibrate` (exits non-zero if a real deal stops clearing MAO).

**Open questions on these three** (needed to finish calibration):

1. **Did they close?** All three are `UNKNOWN`. Assignment fee decides whether
   the model picked real deals or just plausible ones.
2. **Actual resale / ARV:** what the end buyer paid.
3. **Actual repairs:** the number you spent, per deal.
4. **ATL-001 has zero comps.** Its $245,000 ARV is unsupported by any comp set.
   It cleared MAO at $145,350 with $16,150 of headroom — on an ARV nobody has
   evidenced. This is the weakest deal in the set, not the strongest.

## 5. Anchor: the bug in the old repo

`distressed_property_leads_underwriting_README.md` defines:

```
Initial anchor = MAO × 85%
```

Replayed on the three real deals, that formula opens **above the asking price**:

| Deal | MAO × 85% | Asking | Anchor as % of ask |
|---|---:|---:|---:|
| HUD-001 | $121,890 | $120,000 | **101.6%** |
| PARK-001 | $50,745 | $46,000 | **110.3%** |
| ATL-001 | $137,275 | $185,000 | 74.2% |

On Parkwood it produces $50,745 against a $46,000 asking price — the formula
says offer *above* the list price. That is not a lowball; it is a giveaway.
`MAO × 85%` is retired. 65% of asking replaces it.

## 6. Buyer research

- **36 market files**, 25 rows each, identical 13-column schema
  (old repo `*_buyer_research.tsv` → Drive Sheets).
- The schema captures **who to call and how well evidenced** — it does **not**
  capture buy boxes. No price band, bed floor, condition tolerance, or strategy.
- **Duplication:** 9 entities appear in both Akron and Columbus; 50 rows are
  really 41 entities, 8 of them national dispo networks repeated per market.
- **Verified purchases: 0.** Every row says no county deed or closing reviewed.
- **Rule:** a row is a *lead* until a human conversation is recorded. Add
  `contact_status` = researched / contacted / qualified / closed_with.

## 7. What makes a run repeatable

1. `python3 -m atl_deals calibrate` — proves the pricing model still matches
   reality. Run before and after any threshold change.
2. `python3 -m unittest discover tests` — 49 tests, includes calibration guards.
3. `data/calibration/deals_actual.csv` — append every deal you contract.
4. One config file: `config/buybox.atlanta.json`. No thresholds in prose.
5. This file for anything the config cannot express.

If a number appears in a README and not here, treat the README as commentary.
