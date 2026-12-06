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

---

## 8. The three gates a deal must pass

A wholesale deal has **three** ways to die. The old system only tested the first.

| Gate | Question | Where |
|---|---|---|
| 1. Seller | Will they take a discount to asking? | `buybox.underwrite` |
| 2. **Buyer** | Does a funded buyer still make money after repairs? | `exit_test.test_exit` |
| 3. Paperwork | Are assignment terms agreed *before* EMD goes hard? | checklist below |

**Gate 2 was missing, and it killed every deal so far.**

### The buyer test

```
buyer ceiling   = 0.70 × ARV
buyer all-in    = assignment price + repairs + 3% closing
BUYER SPREAD    = ceiling − all-in        (must be ≥ $15,000)
max fee         = (ceiling − repairs − closing) − contract price   (must be ≥ $5,000)
```

Repairs are **yours**. While they are unpriced the test cannot run, so the deal
is **REVIEW — buyer spread unknown**, never a pass. The pipeline returns
`0 pass / 91 review` for exactly this reason: nothing is sellable until you
price the work.

### Worked losses (corrected 2026-12-04)

> **Correction:** an earlier version of this table used a $30,000 repair figure
> for Columbus that the operator never gave. It was invented by the assistant
> and produced a false diagnosis. With the operator's real figure ($3–5k) the
> deal was workable. The table below is the corrected record.

| Deal | ARV | Contract | Sold at | Repairs | Buyer spread | Died at |
|---|---|---:|---:|---:|---:|---|
| Columbus (Hudson) | $219,100 | $110,000 | $115,000 | **$4,000** | **+$27,800** | **execution: no buyer, no EMD** |
| Cleveland | $157,000 | $85,000 | $95,000 | $16,000 | **−$5,810** | buyer spread |
| Atlanta | $245,000 | $145,350 | $155,000 | $38,000 | **−$28,850** | buyer spread |

**The two failures are different, and the difference matters.**

- **Columbus** had a healthy buyer spread ($27,800). It failed on *execution* —
  no buyer lined up, EMD never submitted. Nothing about the pricing was wrong.
- **Cleveland and Atlanta** failed on *price* — no buyer could make money even
  with a $0 fee.

Two different fixes. A better model does not fix Columbus; a buyer bench does.

### The real Columbus problem: the discount was too thin

| | Value |
|---|---:|
| Asking | $120,000 |
| Contract | $110,000 |
| Discount | **$10,000 (8%)** |
| Buyer could just buy it at | $120,000 |

At 92% of asking there was almost no gap between the contract and the open
market. A buyer gains little by going through a wholesaler instead of buying it
themselves. **This is why "no discount for the buyer" is what came back** — not
because repairs ate the margin, but because the seller barely moved.

| Deal | % of asking paid | Band |
|---|---:|---|
| Columbus | 92% | **thin — not a wholesale deal** |
| Parkwood | 78% | workable |
| Atlanta | 79% | workable |

**Max contract for a $10k fee on Columbus was ~$132,800, and you paid $110,000.**
You had $22,800 of unused room. The deal was not signed too high — it was not
*worked* hard enough on the buy side.

### The rule this produces

> **Get the buyer's number before the seller's signature.**
> Max contract = `0.70 × ARV − repairs − closing − your fee`.
> Never sign above it.

> **And never sign a discount you cannot sell.** Buying 8% under list is not a
> wholesale deal — the buyer can buy it themselves. Target **≤85% of asking**;
> below 85% there is a margin to price. Two separate tests fail at two separate
> gates, and passing one does not imply the other.

## 9. Gate 3 — the pre-EMD checklist

Your own account: the deals died partly because assignment terms were never
locked early — the plan was "once I've aligned a buyer, then I'll push for
assignments." By then the EMD clock had run out.

**Before any EMD goes hard, all five must be YES:**

- [ ] Assignment permitted — the contract says "and/or assigns", in writing
- [ ] Assignment fee stated or the mechanism agreed
- [ ] Buyer's proof of funds received
- [ ] Buyer's repair budget and max all-in confirmed in writing
- [ ] EMD extension or refund contingency available if the above miss

If any is NO, the EMD is the risk, not the deal. Nine of the ten checks in your
own `SKILL.md` close-stage checklist happen *after* money is at risk.

## 10. Why you had no buyers

You said it plainly: you started new, relied on your JV community for
disposition, and never sourced buyers yourself.

That is the root cause behind both losses. A JV community gives you *contacts*,
not *committed buyers with a price*. Those are different assets, and only the
second one closes deals.

**The fix is not more buyer research rows.** You have 900 of those. It is
converting a small number of researched leads into buyers who have told you, in
writing, their max all-in number for a specific property type. Three buyers who
answer that question are worth more than 900 rows nobody has called.

Minimum viable buyer bench for one market:

| What | Target |
|---|---|
| Researched leads | already have 25/market |
| Contacted | 10 |
| Qualified (stated buy box + POF) | 5 |
| Committed on a real address | 3 |
| Closed with | 1 |

Do not source another deal until at least three buyers have stated a max
all-in. That is the actual bottleneck.

---

## 11. On-market sourcing directive (operator's prompt) — integration notes

The operator's `APEX OFF-MARKET & MLS DISTRESSED PROPERTY ACQUISITION AGENT`
directive is the on-market sourcing spec. It is now the authority for keyword
coverage, disqualification and dossier format.

**Adopted as-is:**
- The three-tier keyword bank → `config/keywords.json`, with Tier 2 (financing
  disqualifiers) weighted highest at **+3**. A listing that cannot be bought with
  a mortgage has no retail competition; that is the strongest single signal.
- Disqualifiers: mobile home on leased land, live auction with buyer premium,
  REO/bank-owned, zero photos at retail pricing, asking above median renovated comp.
- Property types: SFH through fourplex. Excluded: vacant land, commercial.
- Dossier card format → `sheet.render_dossier`, field-for-field.

**Reconciled, not adopted:**

| Directive says | We use | Why |
|---|---|---|
| ARV = **average** sold $/sqft | Weighted **median** | One gutted or renovated outlier moves an average; the median resists it. Parkwood proved this — averaging the 3-bed sales overstated the 2/1 subject. |
| Comps within **0.5 mi**, max 1.0 | 1.5 mi max, 1.0 mi priority | Cleveland 44102–44111 comps are sparse inside 0.5 mi; a 0.5 mi screen returns too few to price. |
| Comps **3–5** in last 6 months | 5 liquid / 3 thin, 12 mo hard / 6 mo priority | Operator's own flexible rule, confirmed in the last session. |
| **Initial Anchor = MAO × 85%** | **65% of asking** | `MAO × 85%` opens *above* asking on 2 of 3 real deals. Retired — see §5. |
| Rehab by $/sqft band | **Operator prices it** | Repairs are the operator's call. The band values (15–25 / 30–40 / 45–65) are useful as a *sanity check*, not as an input. |

**The one addition that changes outcomes:** the directive has no end-buyer test.
It computes MAO from ARV and stops. That is exactly how Cleveland, Atlanta and
the original Hudson contract died — the seller's number was fine and no buyer
existed at the price. §8 Gate 2 now runs on every candidate.

---

## 12. Live sourcing is possible — and what it found

Public MLS syndication is reachable by search. Agent names, emails, phones, DOM,
price history and current status are all obtainable without an MLS license.

**Method that works:** search syndication pages (oldcolony, homes.com,
coldwellbanker, remax, movoto, lepirealestate, danberry, estately, trulia) by
address + MLS number. Movoto and Coldwell Banker expose agent email in plain
text.

**Method that does not:** fetching a guessed Redfin/Zillow URL. Redfin redirected
a guessed property URL to an unrelated property in another state. A fetched page
can therefore be plausible and wrong — never trust a direct-fetch result without
cross-checking the address.

### Hard rule added: assignment blockers

Screening found, live, on Cleveland MLS 5224461 (1929 W 57th St):

> "Direct buyers only. No assignments. No wholesale contracts. ... Earnest money
> due within 24 hours."

The operator's directive had no screen for this. A deal can pass every
underwriting test and still be impossible to wholesale.

`atl_deals/remarks.py` now hard-fails on assignment-prohibiting language, and
flags companion terms ("EMD within 24 hours", "POF required", "cash or hard
money") as leverage warnings. The real remark is a test fixture.

**Consequence for deal selection:** listings that say "no assignments" are not
wholesale candidates at any price, unless you intend to double-close. Filter
them out *before* spending time on ARV.

### Added 2026-12-04: a missing remark is UNKNOWN, never clean

`7611 Marble Ave` (Cleveland, MLS 5238227) shipped as `clean` / `REVIEW` and sat
at **rank 11 on a published send list**. Its remarks read, verbatim:

> "Seller will review all reasonable offers!! NO ASSIGNMENTS! NO SELLER
> FINANCING!!"

The screen itself was correct — it hard-fails that exact string. The failure was
upstream: the remark had never been captured for that row, and a blank was
scored as `clean`. Two syndications of the same listing disagree; only one
carried the restriction.

Three rules follow:

* **Blank remark → `UNKNOWN`, never `clean`.** `UNKNOWN` cannot reach a send
  list. Hash the source page when the remark is captured.
* **Cross-read at least two syndications** before calling a row clean. If they
  disagree, the *more restrictive* reading wins.
* **Grow the bank from live finds.** Eight phrasings were added to
  `config/keywords.json` after this run (`may not assign`, `signed by the end
  buyer`, `no contract transfers`, …). `RealListingTapGapTests` pins them.

### Staleness

Two of five lead-list entries were already pending when checked. A spreadsheets
of leads decays fast; a 136-DOM listing has had 136 days of other buyers.
**Verify status before underwriting, not after.**

### Sweep validation

`atl_deals/sweep.py` now validates every published lead file. The rules are the
acceptance criteria in code:

* every property carries a verdict and a written reason
* an assignment-blocked property can never survive as REVIEW or PASS
* a sold / closed / off-market property can never survive
* `PASS` requires live status, a clean assignment screen, **and a priced rehab**
* duplicate ids or addresses fail the file
* column-count mismatch fails the file (this caught a real shifted-column bug)

Run: `python3 -m unittest discover tests`

### The 65% open is not universal

Two listings found this run explicitly reject lowball offers ("No low ball
offers", MLS 5209318). The 65% open assumes a seller who will negotiate. Screen
for offer-strategy language at the same time as assignment language: a seller who
bans wholesalers usually bans lowballs too.

## 13. Contactability is a gate, not a footnote

A verdict of REVIEW answers *"is this worth time?"*. It does not answer
*"can this be worked today?"*. On the Cleveland sweep those diverged sharply:
53 REVIEW, but only **2 of 53 carried an agent email or phone**, and one of
those was a rejected listing. One property was actionable.

Every published list therefore carries a next-step tier beside the verdict:

| Tier | Meaning |
|---|---|
| `Work now` | live, assignment-clean, priced, **and** contactable |
| `Call first` | good property, missing a contact or a status confirmation |
| `Hold` | self-disqualifying on recorded facts (see below) |
| `X` | dropped at screen |

`Hold` is assigned only from recorded facts, never inferred: already-renovated
("modern updates", "refreshed"), short sale, no showings until an offer is
accepted, no price captured, or an entry price above ~$70/sqft where the rehab
spread cannot survive. Each `Hold` names its reason in the same row.

**The lesson the two lost deals already taught:** a list with no contactable
agent is not a lead list, it is a research queue. Surface the tier at the same
size as the verdict so the operator sees how much of the list is actually
workable before planning a calling session.

## 14. Never write a self-referencing formula to "coerce" a column

Writing `=N(D4)` into `D4` is circular, not coercion. It renders `#REF!` and
silently destroys every dependent formula downstream. It also overwrote the
only copy of the Ask prices in the published sheet.

Rules that follow from it:

* convert types in code before writing, never in-place with a formula
* write numbers with `USER_ENTERED`, not `RAW` — a RAW write stores the digit
  string as text, and `N()` of text is `0`, so every formula reads blank
* after any formula write, read the **formatted values** back and confirm they
  are non-empty before believing the column works

## 15. Contact rows must be written by row identity, never by hand-typed row number

Two separate errors in one session, both from building a `range` map by hand:

- A hand-written `{address: row}` dict was off by one. Seven office
  switchboard numbers landed on the wrong properties: the Bradford Cavanaugh
  number and email went onto **9908 Bessemer**, the McDowell switchboard onto
  **3216 W 95th**, Progressive Urban onto **3749 E 69th**, Howard Hanna onto
  **11709 Lenacrave**, and one number landed on **4403 Fenwick**, the single
  "call today" row on the whole sheet. The sheet looked correct at a glance
  because every cell was populated.
- `4403 Fenwick Ave` was overwritten with blanks by the same sweep, because
  the sweep JSON keyed it differently and the writer treated a miss as empty.

The rule: **read the address column, then write against that read.** Build the
values arrays by iterating the live address order, and re-read both the address
column and the contact columns together to verify the pairing. A populated cell
is not a correct cell. Never treat a lookup miss as an empty string - a miss is
a bug to raise, not a value to write.

Corollary for partial data: a phone number that is not fully captured
("216-536-85xx") is worse than no number, because it looks dialable. Blank it.
