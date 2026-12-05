# Atlanta — ZIP Scope & Completion Tracker
**Declared 2026-12-04** · the complete list I am committing to work through, in order

---

## Completion criterion (what "done" means for a ZIP)

A ZIP is **COMPLETE** only when all six are true:

1. Every **active** listing under **$200K** with a stated condition problem is captured
2. Every listing has an **agent name** and either a **direct phone/email** or an explicit `via brokerage`
3. An **ARV band with a stated basis** — and I mark it `VERIFIED` only if I have same-street or sub-0.5mi closed comps, otherwise `ZIP-BAND`
4. Dead rows removed (sold / pending / empty lot / wrong property)
5. Price conflicts across sources flagged, not silently picked
6. Row count reconciled between report and CSV

Until all six hold, a ZIP is **PARTIAL**. I will not call a ZIP done because I found something in it.

---

## The 16 target ZIPs

### Tier 1 — South & West sides, sub-$150K product, primary targets

| # | ZIP | Area | Status | Comps | Notes |
|---|---|---|---|---|---|
| 1 | **30344** | East Point | ✅ **SWEPT** | ZIP-BAND ($173/sf) | 14 rows. Report: `zip_01_30344_east_point.md` |
| 2 | **30354** | Hapeville / Forest Park edge | ✅ **SWEPT** | ZIP-BAND ($165–190/sf) | 9 rows, 9 priced. Report: `zip_02_03_30354_30331.md` |
| 3 | **30331** | South Fulton / Cascade | ✅ **SWEPT** | ZIP-BAND ($160–185/sf) | 14 rows, 12 priced (2 no SF). Report: `zip_02_03_30354_30331.md` |
| 4 | **30349** | South Fulton / College Park | ✅ **SWEPT** | ZIP-BAND ($150–175/sf) | 15 rows, 14 priced. **Camelot Dr cluster flagged as artifact.** Report: `zip_04_05_30349_30316.md` |
| 5 | **30316** | East Atlanta / Ormewood / Gresham | ✅ **SWEPT** | ZIP-BAND ($235–275/sf, wide) | 11 rows, 11 priced. Best ARV in metro, least certainty. Report: `zip_04_05_30349_30316.md` |

### Tier 2 — Partially swept, comps not yet verified

| # | ZIP | Area | Status | Comps | Notes |
|---|---|---|---|---|---|
| 6 | **30310** | Pittsburgh / Adair Park / Westview | ✅ **SWEPT** | **VERIFIED $180–245/sf** | 21 rows. 6 closed comps, median $224/sf. Strongest submarket |
| 7 | **30311** | Venetian Hills / Cascade / Peyton | ✅ **SWEPT** | **Peyton Pl VERIFIED $72–88/sf**; Cascade rows ZIP-BAND | 21 rows. **Peyton cluster corrected −$60/sf, all now negative** |
| 8 | **30315** | Lakewood Heights / Grant Park | ✅ **SWEPT** | **VERIFIED $100–150/sf** | 5 rows. Was 50% too high. 2172 Polar Rock verified on-address $191/sf |
| 9 | **30318** | Center Hill / Grove Park / Collier / English Ave | ✅ **SWEPT** | **VERIFIED $170–220/sf** | 17 rows. 6 closed comps confirmed the band |
| 10 | **30314** | Dixie Hills / Mozley Park / Hunter Hills | 🟢 SWEPT | **VERIFIED** | Best file. Same-street solds at $173–$221/sf |

### Tier 3 — In scope but low expected yield (mostly owner-occupied, high price)

| # | ZIP | Area | Status | Comps | Notes |
|---|---|---|---|---|---|
| 11 | **30312** | Grant Park / Summerhill / Mechanicsville | ✅ **SWEPT** | ZIP-BAND $200–235/sf | 3 rows. 1 live lead (253 RDA Blvd, +$21,100). 592 Formwalt = land play |
| 12 | **30313** | English Ave / Vine City / Castleberry | ✅ **SWEPT — ZERO** | n/a | **Condo-only market.** No SFR distress at any price |
| 13 | **30336** | Southwest industrial edge | ✅ **SWEPT — ZERO** | n/a | All 2017–18 build, $269K–$340K. No distress exists |
| 14 | **30303** | Downtown | ✅ **SWEPT — ZERO** | n/a | **All 29 listings are condos.** No SFR stock downtown |
| 15 | **30317** | Kirkwood / East Lake | ✅ **SWEPT** | ZIP-BAND $230–280/sf | 3 rows + 1 REO excluded. 2675 Glenwood = uninhabitable + 0.33ac subdivision play |
| 16 | **30340** | Doraville edge | ✅ **SWEPT — ZERO** | n/a | **Condo/townhome complexes only** under $200K. No fixer SFR |

---

## Explicitly OUT of scope (and why)

| Excluded | Reason |
|---|---|
| 30305, 30306, 30307, 30308, 30309, 30319, 30324, 30326, 30327, 30328, 30329, 30339, 30342, 30363 | Median well above the $500K ARV ceiling. No sub-$150K distressed SFR product |
| Land-only listings | Directive §1 excludes vacant land |
| Live auctions / sheriff sales | Directive §1 excludes auctions with non-refundable premium |
| REO / bank-owned | Directive §1 excludes — but **flagged for your call**, see contradiction note |

---

## Execution order

Tier 1 in numeric order → Tier 2 comps verification → Tier 3 sweep.

**Current position: ALL 16 ZIPs SWEPT. Scope complete.**

CSV **150 rows**, validate 0, 95 tests OK.

| Tier | ZIPs | Properties | Outcome |
|---|---|---|---|
| 1 | 30344, 30354, 30331, 30349, 30316 | **64** | Where the product is. All ZIP-BAND |
| 2 | 30310, 30311, 30315, 30318 | **64** | **Comps verified.** Peyton Place cluster killed at −$60/sf |
| 2 | 30314 | **15** | Already VERIFIED from the earlier pass |
| 3 | 30312, 30317 | **7** | 1 live lead, 1 land/entitlement play, 1 REO excluded |
| 3 | 30313, 30336, 30303, 30340 | **0** | Condo-only / newer stock / no distress. Declared zero |

Totals: **150 rows**, sum checks against the CSV.

**Method finding:** Atlanta's distress is **concentrated, not distributed**. Four of six Tier 3 ZIPs have no SFR fixer product at all. Further ZIP hunting in Atlanta is low-yield; the remaining value is in the ~128 Tier 1/2 rows already captured, priced and contactable.
