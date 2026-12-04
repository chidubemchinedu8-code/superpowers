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
| 6 | **30310** | Pittsburgh / Adair Park / Westview | 🟡 PARTIAL | ZIP-BAND | ~11 rows. No radius-verified solds |
| 7 | **30311** | Venetian Hills / Cascade / Peyton | 🟡 PARTIAL | ZIP-BAND | ~10 rows incl. Peyton Place cluster |
| 8 | **30315** | Lakewood Heights / Grant Park | 🟡 PARTIAL | ZIP-BAND | ~5 rows |
| 9 | **30318** | Center Hill / Grove Park / Collier / English Ave | 🟡 PARTIAL | MIXED | Strong on Center Hill/Grove Park, thin on Collier |
| 10 | **30314** | Dixie Hills / Mozley Park / Hunter Hills | 🟢 SWEPT | **VERIFIED** | Best file. Same-street solds at $173–$221/sf |

### Tier 3 — In scope but low expected yield (mostly owner-occupied, high price)

| # | ZIP | Area | Status | Comps | Notes |
|---|---|---|---|---|---|
| 11 | **30312** | Grant Park / Summerhill / Mechanicsville | ⬜ NOT STARTED | none | Sub-$150K likely only in Mechanicsville |
| 12 | **30313** | English Ave / Vine City / Castleberry | ⬜ NOT STARTED | none | Small ZIP, high redevelopment churn |
| 13 | **30336** | Southwest industrial edge | ⬜ NOT STARTED | none | Low residential density |
| 14 | **30303** | Downtown | ⬜ NOT STARTED | none | Condo-heavy — buy box excludes most |
| 15 | **30317** | Kirkwood / East Lake | ⬜ NOT STARTED | none | Mostly above buy box |
| 16 | **30340** | Doraville edge | ⬜ NOT STARTED | none | Adjacent, cheap, not yet checked |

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

**Current position:** Tier 1 **COMPLETE** — 30344, 30354, 30331, 30349, 30316 = **63 properties**. CSV **143 rows**, validate 0, 95 tests OK. **Next: Tier 2 comps verification — 30310, 30311, 30315, 30318.** All five Tier 1 ZIPs are ZIP-BAND only; not one has a verified sub-0.5mi sold comp. That is what Tier 2 must fix.
