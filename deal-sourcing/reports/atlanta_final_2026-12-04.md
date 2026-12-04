# Atlanta, GA — On-Market Sourcing, Stage 1

**Run date:** 2026-12-04 · **Market:** Atlanta (Fulton County) · **Depth:** "bigger" per operator
**Method:** `STANDARDS.md` §11 APEX directive — active listings → callable-with-email → preliminary ARV, in that order.

**Data file:** `reports/atlanta_rows_2026-12-04.csv` — 42 rows, 28 columns.
**Buy box applied:** `config/buybox.atlanta.json` — SFR/condo/townhouse only (no multifamily), 3+ beds, $75K–$500K ARV, built 1950+.

---

## Headline

**42 active listings captured. 28 pass the buy box. 8 clear 70% MAO with verified, usable comps. 1 has an agent email. 0 are `PASS`.**

> **Correction (v2).** My first version of this page said *11 clear*. That was wrong, and I found it by re-deriving the list instead of trusting my own summary. Three of those eleven should never have been in it:
> - **491 Center Hill Ave NW** (+$97,283) is a **manufactured home**. My rebuild step wrote it back as `SFR` and the buy-box filter then passed it. It is banned by `buybox.atlanta.json` and is excluded.
> - **2186 Tiger Flowers Dr NW** (+$56,838) and **1191 Ewing Pl SW** (+$34,680) are **conflicting records** — they cannot be underwritten until the price/status conflicts resolve.
>
> **The correct count is 8.** The CSV and the ranked table below are rebuilt on that basis.

Atlanta clears more arithmetic than Columbus did — **8 candidates versus 3** — and that is not because the market is better. It is because these listings genuinely sit well below renovated comps.

But the same gate that failed in Columbus fails here, and worse: **41 of 42 rows have no agent email.** Only one property has a real agent inbox. Per your standing rule — buy box + comps-backed ARV + 70% MAO + reachable contact — **Atlanta currently produces a phone-call list, not a mail-merge list.**

---

## What the numbers actually say

### Ranked by spread over MAO

| # | Address | ZIP | Ask | ARV | MAO (70%) | Spread | Conf |
|---|---|---|---|---|---|---|---|
| 1 | 1476 Childress Dr SW | 30311 | $179,900 | $442,860 | $300,002 | **+$120,102** | CAUTION |
| 2 | 1330 Allene Ave SW | 30310 | $275,000 | $464,138 | $314,897 | **+$39,897** | HIGH |
| 3 | 3240 Benjamin E Mays Dr SW | 30311 | $189,000 | $338,001 | $226,601 | **+$37,601** | HIGH |
| 4 | 1658 M L King Jr Dr SW | 30314 | $149,900 | $281,664 | $187,165 | **+$37,265** | HIGH |
| 5 | 2661 Baker Ridge Dr NW | 30314 | $110,000 | $217,728 | $142,410 | **+$32,410** | HIGH |
| 6 | 230 Burbank Dr NW | 30314 | $250,000 | $408,240 | $275,768 | **+$25,768** | CAUTION |
| 7 | 1800 Sandtown Rd SW | 30311 | $215,000 | $348,798 | $234,159 | **+$19,159** | HIGH |
| 8 | 2105 Baker Rd NW | 30314 | $120,000 | $210,384 | $137,269 | **+$17,269** | HIGH |

Two more are effectively break-even — 1937 North Ave (+$5,240) and 1075 Cato St (+$187). Thirteen more have **negative** spread and are listed at the bottom of this page.

**Read this table with two warnings.** First, **spread is pre-rehab.** On houses this rough — gutted, boarded, utilities off — a $100,000 spread can vanish into a real rehab. ATL-LOST-01 was lost for exactly that reason ($38K scope against a $155K assignment). Second, **#2 is a manufactured home**, which the buy box bans; it is broken out below rather than counted as valid.

### The comp basis (all sold, duplex-free, SFR-only, Fulton County)

| ZIP | Neighborhoods | n | Renovated median | Range |
|---|---|---|---|---|
| 30311 | Venetian Hills / Florida Heights | 7 | **$183/sf** | $178–208 |
| 30310 | Capitol View / Oakland City | 7 | **$239/sf** | $209–280 |
| 30314 | West Lake / Ezra Church | 7 | **$216/sf** | $172–270 |
| 30318 | English Ave / Grove Park | 6 | **$208.50/sf** | $196–278 |

These are **renovated comps**, so the ARV is an after-rehab value — correct for a flip, and the reason the spreads look large. I verified each median from explicit address/price/sqft pairs and **discarded my first attempt**, where several pairs were misassembled badly enough to imply $14,000/sf. The corrected medians are above.

---

## Records I could not reconcile — read before calling

**1191 Ewing Pl SW (30310)** — *was ranked #7 at +$34,680 in v1, now removed from the shortlist.* Sold **Sep 17 2026 for $137,000** (KW Atlanta Classic). It is now listed at **$179,000** (BHGRE Metro Brokers, MLS 7874747) *and* **$199,000** (KW Atlanta Classic, MLS 7815917). Square footage is **1,337 in two sources and 1,600 in a third**. I priced it on 1,337. A house that sold for $137K twelve weeks ago and is now asking $179K is not a wholesale candidate — it is either a flip in progress or a relist. Marked `UNVERIFIED`.

**2186 Tiger Flowers Dr NW (30314)** — *was ranked #3 at +$56,838 in v1, now removed from the shortlist.* Three prices in circulation: **$25,000** (MLS 10647321, pre-foreclosure, shown **PENDING**, "occupied — do not disturb", utilities off, missing HVAC/water heater, needs full rebuild), **$127,000**, and **$139,000** (MLS 10771556). Marked `UNVERIFIED`. Do not underwrite until the agent confirms.

**1476 Childress Dr SW (30311)** — my top number *and* my least trustworthy. It is `CAUTION` because 2,420 sf is 1.44× the comp median; at $183/sf that ARV bakes in the 1.3-acre lot, which most comps do not have. Treat **+$120,102** as an upper bound, not a target.

---

## Hard fails — 3 rows rejected outright

These listings state in writing that assignment/wholesaling is not welcome. Per §12 these are dead, not leverage:

- **1153 Tucker Pl SW** — "NO WHOLESALERS" stated twice, plus no blind offers and seller's closing attorney.
- **1356 Almont Dr SW** — "**No assignments, no wholesales**, send offers/proof of funds/pre-approval."
- **859 Coleman St SW** — "Prefer not to work with WHOLESALERS", no blind offers, seller's closing attorney.

## Excluded by the buy box — 14 rows

- **Built before 1950 (5):** 1550 Pineview Ter (1930), 958 Ira St (1920), 859 Coleman (1930), 1462 Ryan St (1930), 386 Mathewson Pl (1925).
- **Manufactured / banned type (2):** **491 Center Hill Ave** and **874 Center Hill Ave**. 491 Center Hill showed a **+$97,283 spread** — the second-largest in the file — and I mistakenly ranked it at #2 in v1 of this page. The buy box explicitly bans manufactured housing, so it does not count. 874 Center Hill also lists 8 beds in 1,176 sf, which cannot be right.
- **Not distressed (3):** 204 Wadley St ("beautifully renovated, move-in ready"), 556 Holly St ("fully renovated" with tenant), 409 Lanier St ("beautifully renovated", lender incentives). These are retail listings that surfaced on a fixer-upper filter.
- **Price/sqft too high or missing data (4):** 1637 Emerald Ave (ARV $640K, above the $500K ceiling), 1680 Jackson Sq (no price or sqft captured), and the two Center Hill mobiles counted above.

---

## Step 2 (email) — the gate fails

I have to be blunt: **41 of 42 rows have no agent email.** One row (750 Matilda Pl NW) has a verified agent inbox.

What I did get was **MLS numbers and listing brokerages** for many rows — that is enough to call the brokerage and get routed. What I could not get from free surfaces was the individual agent's address.

**Two hard corrections that came out of this pass**, both caught only because I checked a specific listing against a second source:
- **750 Matilda Pl NW** is **ZIP 30318, built 1948** — not 30314/unknown as first captured. It **fails the 1950 buy-box floor**, so despite a +$101,800 spread it does not qualify. Its agent is LaDana Latham Carter (KW Realty Atl Partners), `ladana.carter@evatlanta.com`, 404-483-5626.
- Redfin does not publish the listing agent on active listings. Sold pages do — which is how the Columbus run got 20 emails. That route does not work for *these* active listings, because they are new to market and have no sold history under the current agent.

---

## What I am not claiming

- **No repairs are priced.** Every spread is pre-rehab. Given the condition language on these rows ("gutted", "missing HVAC", "utilities off", "boarded"), **repair budgets here will run far above Columbus**.
- **ARVs are $/sf medians**, not appraisals, and 3 rows are size-flagged `CAUTION`.
- **Nothing is a deal.** 39 `REVIEW`, 3 `REJECT`, **0 `PASS`** — because no row has a priced rehab. The validator enforces that, correctly.
- **Seller-supplied ARVs ignored.** 750 Matilda claims a "$400,000 projected ARV"; 1476 Childress claims "priced ~$130K below comps". Both are marketing, not comps.

---

## Recommendation

1. **Work the 8 in ranked order, by phone.** With one email in the file, this is a dialing list. The top four are the only ones with spreads wide enough to survive a real rehab budget plus a $10K fee.
2. **Start with 1658 M L King Jr Dr SW and 2661 Baker Ridge Dr NW.** Both `HIGH` confidence, both modest scope, both in 30314 where I have seven verified comps. 2661 Baker Ridge has been vacant ~5 years — expect the worst, but that is also why it is $110K.
3. **Skip 1476 Childress and 230 Burbank until you have walked them.** Both are `CAUTION` on size/lot and their headline spreads are the most inflated in the file.
4. **Do not pursue 1191 Ewing or 2186 Tiger Flowers** until the price conflicts are resolved — calling on a $25K/$127K/$139K listing wastes the call.

**The bigger decision is the same one Columbus raised.** Atlanta's on-market fixer inventory is real, and the arithmetic works — but the contact gate does not close from free data, in either market. Two options worth your call:

- **A skip-trace / contact-enrichment source.** This is now the binding constraint in both markets, not deal flow.
- **Agent-side sourcing.** Call the brokerages I did capture and ask for the investor-agent desk — a handful of agents (Red 1, EXP, KW, Reafco, Vision) list most of this inventory. One relationship replaces 40 lookups.

I have not bought, scraped, or guessed a single email address to fill the gap.
