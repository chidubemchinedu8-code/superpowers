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

## Where the listings come from

Public sources only. There is no MLS and no RESO feed, and that is a settled
decision rather than a missing credential — see the source table in `README.md`
for which sites work and which are dead.

```bash
python -m atl_deals ingest --capture "data/raw/redfin_*.txt" --out data/inventory_from_public.csv
```

Capture-then-parse, not scrape: portal pages are unreachable from the execution
environment, so the parser runs on saved page text and the run is reproducible
from the repo. Parsing is where the traps are, all of them live at least once:

- **The description is the point.** 890 of the first 890 Memphis rows carried an
  empty `remarks` field, which means the assignment screen was reading nothing
  and passing everything. `ingest` now refuses to write an inventory with no
  remarks parsed.
- **Never split a description on `$`.** Remarks quote the rent ("leased at
  $1,045 per month") and the ban on assignment usually follows it. Splitting on
  the dollar sign cut "No wholesalers" off the end of a real listing and turned
  a blocked deal into an assignable one.
- **Bound each tile.** A fixed read window steals the next listing's "Listed 2
  days" and invents days-on-market for a property that stated none.
- **Never read "7,405 sq ft lot" as living area.** ARV is `sqft × band`, so the
  parcel size would multiply every ARV by six. Lot figures are rejected; a tile
  with no stated house size yields 0, not a guess.

## Was it actually assignable?

A spread you cannot assign is not a deal. `remarks.screen_remarks()` sorts the
description into three levels, and `screen` writes them to three columns
(`assignable`, `assign_blockers`, `assign_restrictions`):

| Level | Examples | What it means |
|---|---|---|
| hard fail | no assignable offers · no wholesalers · not assignable · end buyer must sign · direct buyers only | The contract cannot be transferred. Drop it. |
| restriction | no seller financing · cash only · owner occupants only | Assignable in theory; the exit you priced is gone. |
| unknown | no description, or under 40 characters | **Not** approval. A blank description never passes as assignable. |

The distinction matters because "no creative financing" and "no assignable
offers" appear in the same sentence on the same site, and only one of them stops
you closing.

## Why rehab is NOT modelled

Rehab is the operator's number. This tool does not estimate it, deduct it, or
rank on it. That decision cost this project its previous version, and the
reason it had to change is worth recording.

The old model priced repairs by condition tier — $5/sqft turnkey up to $60/sqft
shell — and subtracted that from the ceiling. It solved a real problem: without
*some* figure, a $19,000 boarded shell and a $19,000 tidy house scored
identically, which is how the first Memphis pass ranked shells at the top.

But it solved it by inventing the largest number on the sheet. In practice
879 of 890 Memphis rows carry no condition language at all, so the tier was a
guess, and the guess was worth about $15,000 of rehab per house. Every profit
figure the tool published was dominated by a cost nobody had established.

The replacement is a **budget**, not an estimate:

```
rehab_budget = 0.70 × ARV_low − fee − ask
```

That is the same arithmetic rearranged to answer a question the tool is
actually qualified to answer. Instead of *"this will cost $34,000 to fix"* it
says *"you have $34,000 of room before this deal stops paying."* The operator
spends against the budget with their own contractor numbers.

Grading follows from it:

| Band | Condition | Means |
|---|---|---|
| **TAKE** | budget ≥ $25,000 | worth working at this ask |
| **THIN** | 0 ≤ budget < $25,000 | clears, but too little room to fund the work |
| **NEGOTIATE** | budget < 0, gap ≤ 25% of ask | price has to come down |
| **WATCH** | gap ≤ 40% of ask | bigger discount than likely |
| **PASS** | anything worse | unreachable |

The tier still appears on every row as a label, and the row records which
phrase decided it so it can be argued with. It just no longer prices anything.

Penny-wise: the ceiling tripwire that used to be called
`max_profit_before_verify` is now `ceiling_gate_before_verify`. A rehab budget
above $75,000 on a sub-$100k ask means the ARV input is wrong, not that the
deal is excellent. It is a data-error alarm, not a profit target.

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
| Assignment | `0.70 × ARV − fee` | $0 | Nothing |
| Double close | same, less funding cost | ~$4,500 | Purchase + your rehab |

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

- `atl_deals/condition.py` — condition tiers, size factor, ARV, rehab budget
- `atl_deals/opportunity.py` — grading and ranking
- `atl_deals/screener.py` — config, CSV in/out, CLI
- `config/buybox.memphis.json` — market config, bands, thresholds
- `test_screener.py` — 30 tests
