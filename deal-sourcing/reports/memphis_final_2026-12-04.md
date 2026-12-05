# Memphis, TN - on-market sourcing, closed 2026-12-04

**Sheet:** `MEMPHIS` tab, gid 1322927783, in `1CF7lk-aIBc-Qx4__WApihdoDxuJOi6bit4ggKqXyT04`
**Rows:** 32 screened, 30 distinct properties (one duplicate, one sold), 12 clearing at least the low band
**Formula:** identical to Atlanta - `ceiling = 0.70 x (sqft x ZIP $/sf) - $10,000 - ask`

## The finding

Memphis is not a weak market. It is a **cheap** market, and the fixed $10,000
wholesale fee is what breaks it.

| Ask | $10,000 as % of price |
|---|---|
| $15,000 | 67% |
| $30,000 | 33% |
| $40,000 | 25% |
| $60,000 | 17% |
| $80,000 | 12% |
| Atlanta's $104,900 median | 10% |

That single ratio explains the whole tab. **Every row that clears is priced
under $45,000. Every row that goes negative is priced $49,000-$99,900.** Ask
price, not house quality, is the predictor.

So the buy box does not need loosening - the *ask ceiling* needs a new rule for
this market: **do not screen Memphis above $45,000.** Above that line the deal
cannot survive the fee at Memphis comp values, and the inventory is full of
$70k-$100k shells that look like bargains and are not.

## Call order

1. **941 Jehl Ave, 38107 - $35,000, 1,330sf** - ceiling **$38,790-$62,065**.
   $26/sf in a $90-115/sf ZIP. Clears at *both* ends of the band, which almost
   nothing else does. New listing, MLS 10232651, Crye-Leike.
2. **5022 Harrington Ave, 38118 - $39,900, 1,465sf** - ceiling **$32,140-$52,650**.
   New listing, two days old. 38118 was not otherwise covered.
3. **993 Alaska St, 38107 - $27,000, 1,000sf** - ceiling **$26,000-$43,500**.
   $5,000 cut already; named agent (Velinda Humphreys, Bespoke Realty).
4. **400 Hazelwood Rd, 38109 - $30,000, 1,386sf** - ceiling **$37,616-$61,871**.
   FSBO, so possibly owner-direct. 38109 is -19.6% YoY; trust the low band.
5. **1436 College St, 38106 - $19,200, 1,188sf** - ceiling **$29,012-$45,644**.
   Bank REO on Hubzu. Bids only through Hubzu, cash EMD >=1% or $1,500,
   **buyer's agent commission not offered**.

## Hard rejections, with reasons

- **1987 Murley Ave, 38114 - $95,000, 3,000sf, 6bd/3ba converted duplex.** The
  math clears hugely ($63,000-$115,500) and it is wrong. That ceiling is built
  on single-family $/sf for a chopped-up duplex. This is exactly the Columbus
  error. Comp it on income or leave it.
- **862 S Lauderdale St, 38126** - already fully renovated, tenant at $1,200.
  Ceiling -$46,500/-$29,700. It is a 13%-cap rental, not a flip.
- **817 Polk Ave, 38126** - 800sf at $74,500 = $93/sf for a shell. Negative both ends.
- **573 Stephens Place, 38126** - negative AND refuses assignment offers.
- **1427 Latham St** - listed at $10,000 but public record shows it **sold
  2026-08-19 for $7,500**. Dropped rather than written as live.
- **3044 Green Rd, 38109** - lowest ask on the tab at $29,999 and it clears
  ($7,041-$21,741), but one Redfin feed still shows $35,000 against another
  showing $29,999. Confirm the live price before you offer off it.
- **3602 Ladue St, 38127** - ask $49,000 against a $37,000 Zestimate, in the
  ZIP with the worst decline in the city (-30.7% $/sf).

## Inventory warning

Memphis listings are heavily restricted. On this tab alone: "no wholesalers /
no assignments" (80 E Bodley, 766 Hastings, 573 Stephens, 1240 Louisville's
neighbour feed), "no creative or owner financing" (80 E Bodley, 917 Lewis),
"no subject-to" (341 E Mclemore, 917 Lewis), "do not disturb / do not approach
tenant" (1240 Louisville, plus most 38107 occupancy listings). An
assignment-based exit is pre-blocked on a lot of this market. The clearing rows
above are mostly **buy-and-flip in your own name**, not assignments.

## Coverage

ZIPs with at least one screened row: 38105*, 38106, 38107, 38108, 38109, 38111,
38114, 38116, 38118, 38122, 38126, 38127, 38128. (*38105 surfaced only via an
adjacent feed; no row written.) Bands for all of these are in `bands.py`.

## Next step, if this market is continued

Sweep **38107 / 38109 / 38118 / 38106 for everything under $45,000**,
single-family only, ignoring bedroom count. That is the only price stratum where
the fee leaves a spread. Do not re-screen the $70k+ inventory.

## Double-close analysis (added on request)

A double close defeats the "no assignment" clause: once you are the vested
buyer of record, the seller's prohibition cannot reach the second closing.
That makes 80 E Bodley and 766 Hastings usable.

But it changes your role, not just your paperwork. An assignment earns a flat
$10,000 with no title and no rehab. A double close earns the whole spread and
requires you to fund the purchase, the rehab, and two closings -
$22,000-$72,000 of cash per deal on this tab.

**The ceiling formula never deducted rehab.** On-market you were selling to a
flipper who funded it. Double closing, you fund it. Corrected model:

```
your profit = 0.70 x ARV - REHAB - ask - 4,500 (two closings)
```

The useful output is the **breakeven rehab budget** - how much work each house
can absorb before you make nothing:

| Address | Ask | 70% ARV (low) | Room for rehab | Per sq ft |
|---|---|---|---|---|
| 941 Jehl Ave | $35,000 | $83,790 | $44,290 | $33/sf |
| 400 Hazelwood Rd | $30,000 | $77,616 | $43,116 | $31/sf |
| 993 Alaska St | $27,000 | $63,000 | $31,500 | $32/sf |
| 1436 College St | $19,200 | $58,212 | $34,512 | $29/sf |
| 5022 Harrington Ave | $39,900 | $82,040 | $37,640 | $26/sf |
| 615 E Trigg Ave | $27,500 | $65,513 | $33,513 | $25/sf |
| 1240 Louisville Ave | $70,000 | $118,377 | $43,877 | $23/sf |
| 80 E Bodley Ave | $39,900 | $59,752 | $15,352 | $14/sf |
| 2495 Winnona Ave | $39,900 | $55,125 | $10,725 | $10/sf |
| 743 S Prescott St | $65,000 | $75,611 | $6,110 | $5/sf |

**Zero of 32 rows can absorb a full $60/sq ft gut rehab.** At $40/sq ft
(light-moderate) four survive: 941 Jehl, 400 Hazelwood, 993 Alaska,
250 E Alston.

So the double close is worth doing, but it does not create margin that was not
there. Ask one question on every call: *how much work does it need, and what
would a contractor charge?* Under $25/sq ft - likely a deal. At $40/sq ft or
more - walk.

Sheet columns R, S, T carry this per row. Verified after write.

## CORRECTION: condition and size were both missing

The client caught a real screening failure: the sweep pulled only
fixer-upper and under-$100k feeds, so fair-condition underpriced houses were
never in the sample, and every house was modelled as a shell.

Re-screening found a **second** error underneath it. The model used a flat
ZIP $/sf, which is the ZIP *average* and is dragged down by big houses.
Small houses sell at a large premium per square foot.

**Evidence, all 38109, all 800-916 sq ft:**

| Address | State | Price | $/sf |
|---|---|---|---|
| 3953 McCain Rd | sold as shell | $54,900 | $69 |
| 3981 Maynard Dr | sold as shell | $55,000 | $64 |
| 3759 McCain Rd | sold as shell | $65,000 | $72 |
| 3867 W Valley Cir | asking | $87,000 | $95 |
| 3759 McCain Rd | **remodeled ask** | $130,000 | $145 |
| 3981 Hammett Dr | **remodeled ask** | $134,000 | $150 |
| 3759 McCain Rd | **remodeled ask** | $140,000 | $156 |

The same 899 sq ft house on McCain Rd sold as a shell for $65,000 and now
lists remodeled at $130,000-$140,000. The ZIP median of ~$91/sf understated
a renovated 900 sq ft house by about 65%.

### Corrected model (`memphis/model.py`)

```
ARV    = sqft x ZIP band x size_factor(sqft)
profit = 0.70 x ARV - (sqft x tier_rehab) - ask - 4,500
```

Size factor: <=900sf 1.60, <=1,100 1.45, <=1,300 1.30, <=1,400 1.00,
<=1,700 0.92, <=2,000 0.85, else 0.78.

Tier rehab: TURNKEY $10/sf, FAIR $20, LIGHT $30, DISTRESSED $45, SHELL $60.

### Result: 9 of 23 pass a double close

| Address | Ask | Sqft | Tier | Profit low-high |
|---|---|---|---|---|
| 993 Alaska St | $27,000 | 1,000 | LIGHT | **$29,850-$55,225** |
| 3044 Green Rd | $29,999 | 840 | LIGHT | $15,565-$39,085 |
| 80 E Bodley Ave | $39,900 | 1,067 | LIGHT | $10,230-$37,306 |
| 119 Dove Ave | $30,949 | 1,092 | LIGHT | $9,378-$31,545 |
| 432 W Peebles Rd | $42,000 | 1,041 | LIGHT | $6,799-$33,215 |
| 743 S Prescott St | $65,000 | 1,137 | FAIR | $6,054-$37,094 |
| 941 Jehl Ave | $35,000 | 1,330 | LIGHT | $4,390-$27,665 |
| 2495 Winnona Ave | $39,900 | 1,050 | LIGHT | $4,031-$30,675 |
| 250 E Alston Ave | $25,000 | 1,299 | DISTRESSED | $702-$24,344 |

### What this changes about the buy box

**Small + fair condition is the profitable shape**, not cheap + distressed.
Rehab scales with square footage while $/sf falls, so a small tired house
wins both ways and a big shell loses both ways. That is why 1240 Louisville
(1,879sf) and 1785 Homedale (1,887sf) both go negative on the corrected math
despite large headline spreads.

**Still owed:** a proper sweep of fair-condition listings in the 800-1,100 sq ft
band. The model is now right; the inventory behind it is not yet complete.

## Automation: screening is now a command, not a pass

Hand-screening produced one market per pass and missed whole categories of
house. `python -m atl_deals screen` now grades an entire market in about a
tenth of a second and drops nothing.

Files: `atl_deals/condition.py`, `atl_deals/opportunity.py`,
`atl_deals/screener.py`, `config/buybox.memphis.json`,
`test_screener.py` (30 tests), `docs/SCREENING.md`.

### What changed in the logic

The old box asked one question: does this clear MAO **at the ask**? A house
priced $6,000 over the ceiling scored a rejection. That discards the most
workable inventory in a market. The screener instead reports **how much
discount is needed** and sorts into:

| Band | Meaning |
|---|---|
| TAKE | clears at today's ask with real profit |
| THIN | clears, but the profit does not justify the cash |
| NEGOTIATE | needs a discount you could plausibly win |
| VERIFY | modelled profit too large to believe |
| WATCH | needs a discount bigger than likely |
| PASS | unreachable, ledger only |

On this market, **10 of 30 rows are NEGOTIATE needing under $17,000 off the
ask.** Every one of those was a silent rejection under the old gate.

### Not restrictive, on purpose

The Memphis config removes the constraints that were excluding real deals:
no sqft floor at all (`min_sqft: null` — size is priced by the size factor,
not filtered), beds from 1, year built 1900, and assignment-banned listings
**kept in** because a double close defeats the ban. Missing contact demotes a
row, it does not hide it.

### The sanity gate, and a mistake I made building it

A modelled profit over $75,000 routes to VERIFY rather than the top of the
list. The first version of that gate used "ask below 30% of ARV", which
flagged the two best rows in Memphis — real deals here sit at 20-30% of ARV
(993 Alaska is $27,000 on a $130,500 ARV). The guard had to be sized in
dollars, not as a ratio. There is a regression test for it.

### Current ranked output

`reports/memphis_ranked_2026-12-04.csv` — 2 TAKE, 4 THIN, 10 NEGOTIATE,
5 WATCH, 9 PASS.

Top of the list: **993 Alaska St** ($27,000, profit $19,850 on a double
close) and **250 E Alston Ave** ($25,000, $10,186).
