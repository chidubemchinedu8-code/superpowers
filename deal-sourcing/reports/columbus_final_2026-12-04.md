# Columbus, OH — On-Market Sourcing, Stage 1

**Run date:** 2026-12-04 · **Market:** Columbus (Franklin County) · **Depth:** "bigger" per operator
**Method:** `STANDARDS.md` §11 APEX directive — active listings → callable-with-email → preliminary ARV, in that order.

**Data file:** `reports/columbus_rows_2026-12-04.csv` — 51 rows, 25 columns.

---

## Headline

**51 active listings captured. 30 have an email. 39 carry a comps-backed ARV. 3 clear 70% MAO. 0 are `PASS`.**

That is a materially worse outcome than Cleveland (97 → 51 callable), and the reason is not effort — it is that Columbus duplexes are priced at or above their own comps. **Columbus is a seller's market for 2–4 unit product right now.** At 70% MAO there is almost nothing to buy on-market.

I want to be direct about what that means, because it is the single most important finding here:

> On the strict standard you set — buy box + comps-backed ARV + 70% MAO + priced rehab + reachable contact — **Columbus produces 3 candidates, not a worklist, and zero `PASS` rows.** Cleveland had 51. The correct response is not to loosen the math to manufacture volume. It is either to hunt off-market/auction/distressed surfaces, or to accept a tighter, more expensive buy box.

---

## The correction that matters most

My first pass priced duplexes off **single-family house comps** — 43211 at $168/sf, 43204 at $158/sf. That was wrong, and it produced absurd spreads like "$106,701 of headroom" on a $190,000 ask.

The reason is structural, not incidental:

| | Single-family comps (first pass) | **Duplex comps (corrected)** |
|---|---|---|
| 43211 median size | 1,157 sf | 2,160 sf |
| 43211 $/sf | $168 | **$111** |
| 43204 median size | 1,260 sf | 1,443 sf |
| 43204 $/sf | $158 | **$125.50** |

Duplexes in these ZIPs trade at **66–79% of the per-foot price of a house**, and they are roughly twice the size. Multiplied together, the first-pass ARV was overstated by roughly **2.2×** in Linden and **1.6×** in Hilltop. Every number in the CSV has been rebuilt on duplex-only sold comps. The single-family figures are withdrawn.

### Comp sets used (all sold, all Franklin County, all 2–4 unit)

**43211 Linden — n=6, median $111/sf, range $94–125**
1564-1566 E Blake Ave $230,000/2,240 (Jun 26) · 1261-1263 E 23rd Ave $230,000/2,352 (Mar 26) · 1107-1109 22nd Ave $230,000/1,848 (Aug 26) · 1383-1385 E Hudson St $260,000/2,184 (Jan 26) · 1157-1159 E 18th Ave $220,000/2,352 (Jul 26) · 1279 Loretta Ave $237,000/1,890 (Apr 26)

**43204 Hilltop — n=8, median $125.50/sf, range $53–166**
3151 Ridge Ave $237,500/1,560 (Oct 26) · 82 S Terrace Ave $180,000/1,442 (Aug 26) · 554 S Ogden Ave $140,000/1,248 (Aug 26) · 461 S Terrace Ave $95,000/1,786 (May 26) · 330 S Richardson Ave $196,000/1,381 (Apr 26) · 337 S Wayne Ave $233,000/1,843 (Mar 26) · 51 S Ogden Ave $150,000/1,678 (Jul 26) · 246 S Terrace Ave $205,000/1,232 (Jun 26)

**43205 Olde Towne East — n=5, median $195/sf, range $154–260** — LOW confidence, see below.
828 E Main St $345,000/1,772 (Dec 25) · 736-738 Lilley Ave $240,000/1,551 (Dec 25) · 1202-1204 Franklin Ave $433,000/2,212 (Mar 25) · 946 Oak St $571,600/2,197 (Sep 26) · 528 S Ohio Ave $245,000/1,590 (Jul 26)

**43206 Merion Village — no duplex comp set. 5 rows pulled, 0 priced.** Merion Village *houses* sell at $247–353/sf, but duplexes in the same ZIP ask $136–179/sf. Those are not interchangeable, so I refused to pick one. The five 43206 rows sit unpriced.

**43223 Franklinton — 3 rows, 0 priced.** No comp set pulled.

---

## What cleared the arithmetic

Only these three clear 70% MAO *and* have a real agent inbox. **All 51 rows are `REVIEW`, none are `PASS`** — the repo validator enforces your rule that nothing is a deal without a priced rehab, and repairs are yours to price, not mine. So these three are "arithmetic clears," not "deal."

| | Address | ZIP | Ask | ARV | MAO (70%) | Spread | Agent |
|---|---|---|---|---|---|---|---|
| 1 | **158-160 S Hague Ave** | 43204 | $125,000 | $234,936 | $154,455 | **+$29,455** | Donald Payne |
| 2 | **548-550 S Oakley Ave** | 43204 | $134,900 | $245,980 | $162,186 | **+$27,286** | Donald Payne |
| 3 | **433 Oakwood Ave** | 43205 | $159,000 | $263,445 | $174,412 | **+$15,412** | Frantz Gonzalve |

**Read the spread column with suspicion.** All three are flagged `CAUTION` — the subject is slightly larger than the comp band, so the $/sf overstates. And all three are *thin*: a $15,000 spread on a $159,000 house is not a deal, it is a rounding error.

**One caveat on 433 Oakwood:** it is a **single-family house**, not a duplex — I priced it off the 43205 duplex comps because that was the only 43205 set I had. That is the wrong comp type for that asset. Treat its ARV as a placeholder pending SFH comps.

**Three more worth a call but failing one gate:**

- **426-428 S Wheatland Ave** — $144,900, spread +$51,723. Best raw spread in the file. Fails on `LOW` size confidence (2,352 sf vs a 1,843 sf comp ceiling) and the listing's own ZIP contradicts itself (header says 43223, URL says 43204).
- **273 S Monroe Ave** — $179,000, spread +$48,510, `HIGH` confidence. Fails only because the email is Red 1's `broker@` desk, not Kamal Seidu's.
- **1615 Minnesota Ave** — $119,900, spread +$17,264, `HIGH` confidence. Same problem: EXP's Ohio broker desk.

Those three are one email each from being real. I did not find agent-level addresses for Seidu, Lowe, or Hockenberry.

---

## Why 33 rows have no spread

The distribution of ask-versus-MAO is the whole story:

- **Median ask $219,900**, median ARV **$248,640**, median MAO **$164,048**.
- The **median MAO is 25% below the median ask.** Columbus duplex sellers are pricing to comps-plus, and the file cannot absorb a 30% discount plus $10,000.
- The worst offender is **2832-2836 Fremont St**: $219,900 for 1,204 sf = **$183/sf** against a $125.50 basis. That is $124,129 underwater.
- **946 Oak St** asks $579,000 against a $428,415 ARV — $289,110 underwater. It also sold in Sept 2026 at $571,600, so it is either relisted or a stale comp.

### Named, not hidden

Rows failing only on spread, best first: 1522-1524 Loretta +$2,642 · 630 S Ogden -$2,252 · 1212 Minnesota -$7,075 · 743 S Terrace -$8,724 · 1126 E 17th -$9,709.

**1522-1524 Loretta Ave** deserves a note: it is the cleanest value-add in Linden — one side un-turned with quotes in hand, one turned, sold as-is. It misses 70% MAO by $2,642. If the operator's rehab is light, this is the row to negotiate.

---

## Step 2 (email) — what actually worked

The brief ordered active listings → callable with **agent email** → ARV. I have to report that the email gate does not close from free listing portals, but it *does* close, just not where I first looked.

**Failed surfaces** (do not retry): Movoto and Homes.com property detail pages expose name, office, phone, license — never email. Redfin never shows email on active listings.

**Working method:** agent-level addresses appear on **Redfin/Coldwell *sold* pages** (the listing-agent block carries `listagentemail`) and on brokers' own team pages. 20 rows now have a genuine agent inbox; 10 have a brokerage desk.

| Tier | Count | Meaning |
|---|---|---|
| `agent` | 20 | the actual listing agent's inbox — sendable |
| `firm` | 10 | brokerage desk (`broker@red1realty.com`, `oh.broker@exprealty.net`) — will be routed, not read by the agent |
| `phone` | 21 | email not found; phone only |

**21 rows are phone-only.** Names are in the CSV; I did not invent an address for any of them.

---

## Step 1 caveat: what "active" means here

51 rows are `Active` as of the fetch. Two I would not stake much on:

- **946 Oak St** — recorded a sale at $571,600 on 18 Sep 2026 and still lists at $579,000. Confirm status before calling.
- **1269-1271 E 23rd Ave** — the remark contradicts itself: it states rents of $1,250 and $1,200 *and* says one unit is vacant. Verify occupancy.

Also flagged: **1591 Cleveland Ave** has five bedrooms per side and previously rented at $3,847/mo combined — unusual enough that comparable rent assumptions will not transfer.

**Access blockers — 6 rows** where you cannot inspect before offering: 2205-2207 Sullivant (curb offers only), 666-668 S 22nd (do not disturb tenants), 1673 Cleveland Ave (curb offers only), 36-40 S Oakley (curb offers only), 3246 Sullivant (do not disturb), 155 N Chase (curb offers). Per §12 these are leverage warnings, not disqualifiers — but they cap what you can verify.

No row carries assignment-blocking language ("no assignments", "direct buyers only", EMD-in-24h, POF-required). The `assignment_screen` column is `clean` for all 51.

---

## What I am not claiming

- **No repairs are priced.** Per operator rule, `YOUR REPAIRS` stays the operator's input. Every spread above is *pre-rehab* and will shrink.
- **ARVs are $/sf medians, not appraisals.** Size extrapolation is flagged per row; 8 rows are `LOW` confidence (subject square footage above every comp in its set), 16 more are `CAUTION`.
- **43205's $195/sf is the weakest number in the file.** Comp range $154–260 is a ±25% band on a five-comp set, and one comp (946 Oak St) is a luxury-tier outlier at $260. It is labelled low-confidence everywhere it is used.
- **Nothing here is a deal.** Three candidates clear the arithmetic; none clear due diligence, because no row has a priced rehab or an interior inspection. That is why the CSV carries 51 `REVIEW` and 0 `PASS`.

---

## Recommendation

1. **Do not send a 51-row blast.** There are 3 arithmetic candidates and 3 near-misses. Sending 51 would be the Cleveland volume without the Cleveland math.
2. **Work the Donald Payne pair first** — 158-160 S Hague and 548-550 S Oakley. Same agent, same ZIP, both explicitly "sold as-is, no repairs, open to offers," both value-add. One call, two candidates.
3. **Then 273 S Monroe and 1615 Minnesota** — both `HIGH` confidence, both blocked only by a brokerage-desk email. A phone call to Red 1 / EXP gets you to the agent.
4. **Give me a direction before I go deeper.** Three options, and they are genuinely different jobs:
   - **Off-market.** Auctions, probate, code-violation lists, HUD/REO. This is where Columbus distress actually lives right now.
   - **Loosen to 75–80% MAO.** Doubles the file to roughly 8–10 rows, but buys worse deals.
   - **Change buy box.** Target 43205/43206 only, accept $250K+ entry, chase the tax-abatement angle instead of the spread.

I have not done any of those three without your call, because each is a different business decision, not a data task.
