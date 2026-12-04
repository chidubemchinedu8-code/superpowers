# ATL Wholesale Deal Sourcing — Design

**Goal:** Turn a raw feed of Atlanta on-market listings into a ranked, contactable,
underwritten list of wholesale candidates that pass the IBUYHOMES-style buy box,
and publish it to a Google Sheet the user works from daily.

**Non-goal:** Scraping portals whose terms forbid it. Coverage of "every
syndication" is achieved by pointing adapters at feeds you are licensed to read
(MLS/RESO/IDX), plus CSV exports you already download.

## Pipeline

```
sources ──▶ normalize ──▶ distress signal ──▶ ARV (comps) ──▶ buy box ──▶ underwrite ──▶ contact check ──▶ rank ──▶ Sheet/CSV
 (RESO API,                (remarks, DOM,      (radius +             (pass/review/    (repairs, MAO,     (phone/email,
  CSV/JLS,                  price cuts,         sqft/beds             fail, per-rule    spread, grade)     DNC, consent)
  sample seed)              relist)             tolerance)            reasons)
```

## Decisions

| Decision | Choice | Why |
|---|---|---|
| Language | Python 3.11, stdlib only | Zero-dependency, matches repo philosophy, runs anywhere |
| ARV method | Weighted median $/sqft of nearby sold comps × subject sqft | Transparent, auditable per-comp, no black box |
| Comp window | 12 months, ±20% sqft, ±1 bed, 1.5 mi (or same subdivision) | Tight enough to defend, wide enough to get 3+ comps |
| Buy box | Config file, rule engine returns per-rule reasons | Criteria change; verdicts must explain themselves |
| Underwriting | MAO = 70% ARV − repairs − fee; repairs by condition band | Standard wholesale math, every input visible |
| Ranking | spread %, distress, comp confidence | A deal you can't make money on is not a deal |
| Output | Google Sheet (Deals / Review / Rejected / Comps / Buy Box / Run Log) + CSV | Sheet is where the work happens |

## Buy box implemented (IBUYHOMES acquisition criteria)

- 3+ beds standard.
- 2 beds only if: ARV ≥ $85,000, sqft ≥ 900, and ≥ 3 two-bed comps within 1 mile.
- 1 bed: never.
- No manufactured / modular / mobile.
- Condo & townhome: only with recent direct comps inside the building/complex.
- Max sqft 4,000. ARV $75,000–$500,000. Year built ≥ 1950 (older = manual review).
- Must have a listing-agent phone or email to be actionable.

## Statuses

- `pass` → Deals tab, ranked.
- `review` → borderline (pre-1950, ARV confidence low, thin comps). Human decides.
- `fail` → Rejected tab with the exact rule(s) it broke. Nothing is silently dropped.

## Compliance posture

- Only agent-of-record contact data from the feed, plus seller contact when the
  source is an FSBO feed that publishes it.
- DNC scrub (`data/dnc.csv`) and consent ledger (`data/consent.csv`) gate every
  contact record before it can be marked actionable.
- No portal scraping. Adapters are feed-based; ToS enforcement is not something
  a user can delegate to a script.
