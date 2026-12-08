# ZIP 38128 - Stage 1 + Stage 2 (list price <= $125,000)

Portal snapshot **2026-12-08**. Underwriting as-of date **2026-12-08**, so the engine's six-month comp
window would close **2026-06-08**; the pool this ZIP allowed is shorter (below).

Why this ZIP: it is the next unrun ZIP in the sweep's own ranking
(`reports/memphis_all_zips_2026-12-04.csv`: 22 rows, 5 THIN, 1 NEGOTIATE, 6 active - the most of any
ZIP not yet run after 38122). The $125,000 list cap is the one used for 38111 and 38122. The engine,
the buy-box gates, the rehab tiers, the offer formula and the confidence rules are the ones used for
the published 13-ZIP run (`underwrite.py`); nothing in that file was changed for this run.

## Funnel

| Step | Count | File |
|---|---:|---|
| Parsed tiles (Redfin 62, Zillow 53, Homes.com 39) | 154 | `data/raw/*_38128_2026-12-08.txt` |
| Merged inventory | 70 | - |
| After `--zip 38128` | 67 | `data/inventory_38128.csv` |
| Probe bands | 2 TAKE / 11 THIN / 17 NEGOTIATE / 23 WATCH / 14 PASS | `reports/memphis_38128_probe.csv` |
| Stage 1 candidates | 24 | `ibuyhomes/stage1_38128_candidates.csv` |
| Stage 1 disqualified | 43 | `ibuyhomes/stage1_38128_disqualified.csv` |
| Verification drops | 2 | `ibuyhomes/verification_38128_drops.csv` |
| Verified and underwritten | 22 | `ibuyhomes/verified_38128_candidates.csv` |
| Dossiers | 22 | `ibuyhomes/dossiers_38128/` |

The three rows the ZIP filter removed are 0 Warford St (38018), 1905 Parnassus St (38108) and 1690
Berkshire Ave (38108). The probe's two TAKEs, 4909 Winter Cv at $40,000 and 4809 Kinard Dr at $50,000,
are manufactured homes and fail Gate 0 in Stage 1 (4938 Cloyce Cv, a THIN, is the third), so there is
no 38128 takes file.

Stage 1 disqualification reasons (17 of the 43 rows carry more than one): 28 no distress keyword,
12 one-bed, 11 ARV unverified, 8 seller blocks assignment, 4 condo, 1 multi-family, 1 land,
1 manufactured.

## Stage 1 change carried in the same commit

`ibuyhomes/stage1_filter.py` gained the phrase **"needs rehab"** in the PHYSICAL distress bank. The
cheapest listing in the ZIP, 3621 Royal Wood Dr at $55,000 ("Great Investment Opportunity, needs
rehab", tagged Pre-Foreclosure on Homes.com), was being disqualified on a keyword miss. With the
phrase in the bank it passes Stage 1 and is underwritten below.

- **Published 13-ZIP set, 38111 and 38122:** Stage 1 outputs are byte-identical after the change.
- **Corrected 13-ZIP set:** still 34 passed / 118 disqualified.
- **38128:** 23 passed / 44 disqualified becomes 24 / 43.

## Result

| # | Address | Ask | Specs | DOM | Comps | ARV | Conf | Rehab | MAO | % of list | Verdict |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | 3716 Naylor Dr | $104,900 | 3/2, 1,540 sf, 1970 | 59 | 5 | $179,000 | 4 | $69,300 | $46,000 | 44% | MARGINAL |
| 2 | 3639 Kerwin Dr | $79,900 | 3/1.5, 1,178 sf, 1979 | 145 | 5 | $133,500 | 2 | $48,450 | $35,000 | 44% | MARGINAL |
| 3 | 3062 James Rd | $115,000 | 3/1, 867 sf, 1950 | 50 | 3 | $136,000 | 1 | $49,015 | $36,185 | 31% | NO DEAL |
| 4 | 3919 Dante Ave | $117,000 | 3/1.5, 1,160 sf, 1967 | 74 | 5 | $120,000 | 3 | $48,000 | $26,000 | 22% | NO DEAL |
| 5 | 4130 Hobson Rd | $74,900 | 3/1, 1,055 sf, 1967 | 80 | 5 | $105,500 | 3 | $47,475 | $16,375 | 22% | NO DEAL |
| 6 | 3842 Tessland Rd | $79,900 | 3/1, 1,100 sf, 1962 | 130 | 5 | $87,500 | 2 | $46,500 | $4,750 | 6% | NO DEAL |
| 7 | 3426 Keokee Cv | $109,900 | 3/2, 1,152 sf, 1992 | 50 | 5 | $70,000 | 3 | $37,800 | $1,200 | 1% | NO DEAL - GATE 2 |
| 8 | 4167 Windermere Rd | $54,900 | 2/1, 920 sf, 1966 | 116 | 5 | $75,000 | 2 | $42,000 | $500 | 1% | NO DEAL - GATE 2 |
| 9 | 3711 Wolf Trail Dr | $87,900 | 3/1, 988 sf, 1973 | 73 | 5 | $77,500 | 2 | $44,460 | -$210 | -0% | NO DEAL |
| 10 | 3621 Royal Wood Dr | $55,000 | 3/1, 931 sf, 1973 | 33 | 5 | $72,000 | 2 | $41,895 | -$1,495 | -3% | NO DEAL - GATE 2 |
| 11 | 4247 Trudy St | $69,900 | 2/1, 1,026 sf, 1966 | 117 | 5 | $72,000 | 2 | $44,650 | -$4,250 | -6% | NO DEAL - GATE 2 |
| 12 | 3777 Walsingham Dr | $99,900 | 3/2, 1,042 sf, 1978 | 74 | 4 | $71,000 | 2 | $45,050 | -$5,350 | -5% | NO DEAL - GATE 2 |
| 13 | 3351 Keystone Ave | $79,900 | 3/1.5, 1,232 sf, 1975 | 128 | 5 | $75,000 | 2 | $49,800 | -$7,300 | -9% | NO DEAL |
| 14 | 4575 Spring Glen Dr | $77,900 | 3/1, 903 sf, 1972 | 168 | 3 | $61,500 | 1 | $40,635 | -$7,585 | -10% | NO DEAL - GATE 2 |
| 15 | 3615 Windermere Rd | $69,900 | 4/1, 1,314 sf, 1972 | 106 | 5 | $77,500 | 2 | $51,850 | -$7,600 | -11% | NO DEAL |
| 16 | 3418 Elk Point Dr | $80,000 | 3/1, 917 sf, 1972 | 19 | 3 | $61,500 | 1 | $41,265 | -$8,215 | -10% | NO DEAL - GATE 2 |
| 17 | 3769 Black Forest Dr | $79,900 | 4/2, 1,228 sf, 2003 | 49 | 5 | $73,000 | 2 | $49,700 | -$8,600 | -11% | NO DEAL - GATE 2 |
| 18 | 3613 Russelwood Dr | $79,900 | 4/2, 1,234 sf, 2003 | 110 | 5 | $73,000 | 3 | $49,850 | -$8,750 | -11% | NO DEAL - GATE 2 |
| 19 | 3272 Egypt Central Rd | $74,900 | 3/1, 1,044 sf, 1971 | 186 | 5 | $65,000 | 3 | $45,100 | -$9,600 | -13% | NO DEAL - GATE 2 |
| 20 | 3607 Russelwood Dr | $109,900 | 4/2, 1,620 sf, 2006 | 45 | 5 | $85,000 | 2 | $59,500 | -$10,000 | -9% | NO DEAL |
| 21 | 3694 Wordsworth Ave | $115,000 | 3/1.5, 1,171 sf, 1971 | 66 | 5 | $75,000 | 3 | $52,695 | -$10,195 | -9% | NO DEAL |
| 22 | 1874 Davis Cir | $115,000 | 3/1, 955 sf, 1955 | 21 | 0 | n/a | - | $52,975 | n/a | - | NO DEAL - NO COMPS |

Full table: `ibuyhomes/stage2_38128_underwriting.csv`. File numbers match the dossier names.

**0 VIABLE, 2 MARGINAL, 19 NO DEAL (10 of them on Gate 2), 1 with no comps.** Two Stage 1 survivors
did not reach Stage 2: 3044 Egypt Central Rd ($100,000) was built in 1909 and fails Gate 3, and 3353
Elk Point Dr ($107,950) is offered only inside an eight-listing, $906,000 package.

### The two MARGINAL files

**3716 Naylor Dr** - ask $104,900, 3/2, 1,540 sq ft, built 1970, 59 days, one $10,000 cut. The five
nearest qualifying sales are 3764 Hanna Dr $135,000 (0.11 mi), 3707 Vanderwood Dr $179,000 (0.17),
4246 Hallview Dr $119,900 (0.19), 3573 Hanna Dr $199,500 (0.27) and 3567 Hanna Dr $185,000 (0.28):
median $179,000, confidence 4/5, the only file in the run at 4. Ten sales qualify inside 0.5 mile and
their median is $182,000, so the ARV does not depend on which five are picked. Medium rehab $69,300
gives MAO $46,000 (44% of list) and an anchor of $35,650. The verdict is decided by the rehab tier:
at the light tier the same ARV allows $76,800, which is 73% of list and would be VIABLE. The tier is
Medium because the listing is "ready for updates and improvements", sold as is, with no interior
description - there is no inspection to justify a lighter budget.

**3639 Kerwin Dr** - ask $79,900, 3/1.5, 1,178 sq ft, built 1979, 145 days, one $10,000 cut (Homes.com
prints an undated $25,000 drop). The five nearest are 3689 Dagmar St $133,000 (0.18 mi), 3830 Dagmar St
$127,000 (0.36), 3719 Battlefield Cv $240,000 (0.37), 3976 Plymouth Ave $154,300 (0.39) and 3775
Longmont Cv $133,350 (0.40): median $133,350, rounded to $133,500, confidence 2/5. Light rehab $29,450
plus $10,000 roof and $9,000 HVAC gives MAO $35,000 (44% of list) and an anchor of $27,125. The dossier
carries a caution block: at confidence 2 the anchor should not be sent until the ARV is re-underwritten.
A sale on the same street, 4056 Kerwin Dr, closed at $45,000 on 2026-11-06 (0.79 mi, outside the
radius), which is why the confidence is low.

Both files sit just above the 40% floor, as 38111's 4303 Leatherwood Ave did at 43%. VIABLE needs an
ARV of $218,186 at Naylor and $163,400 at Kerwin.

### Why the rest are NO DEAL

- **Gate 2 (10 files).** The cheap pockets of the ZIP trade between investors: the five nearest sales
  to 3272 Egypt Central Rd, 4575 Spring Glen Dr, 3418 Elk Point Dr, 3426 Keokee Cv, 3769 Black Forest Dr
  and 3613 Russelwood Dr put their ARVs at $61,500-$73,000, under the $75,000 floor, before any offer
  math.
- **Two-bed gate.** The pool holds four 2-bed sales: 3392 Manning Dr $63,000, 4058 Mamie Rd $55,000,
  3638 Beechollow Dr $62,000 and 3524 James Rd $170,000 (on five acres). Only one clears $85,000 and
  none lies within 1.0 mile of 4167 Windermere Rd or 4247 Trudy St, so both fail Gate 1 as well as
  Gate 2.
- **3621 Royal Wood Dr.** Promoting it at Stage 1 does not change the answer: the five-nearest median is
  $72,000 (Gate 2) and the Medium rehab leaves -$1,495. The next-door sale at 3627 Royal Wood Dr closed
  at $130,000 on 2026-09-25, and the dossier shows that reading as a sensitivity row ($39,105, 71% of
  list). The rule's answer is the median, so the verdict stands.
- **1874 Davis Cir.** The only pool sale within 1.0 mile is 4058 Mamie Rd (2-bed, 664 sq ft, $55,000,
  0.42 mi), which fails the +/-15% size rule; the nearest 3-bed sale is 1.06 miles out. The dossier
  carries no offer math and no script and says what would have to change.

## What the ZIP looks like at this cap

- **67 rows, $12,000-$124,900.** 29 carry a price cut, 26 carry a days-on-market figure, 1 is FSBO.
  26 rows appear on all three portals and 26 on Zillow and Redfin.
- **One brokerage supplies a third of the candidates.** 8 of the 24 Stage 1 candidates are Trelora
  listings (LaQuita Jordan and Carl Purifoy), 5 are Mainstay, 4 are Keller Williams. The Trelora
  listings are among the cheapest per square foot in the ZIP - 4167 Windermere Rd $60, 3613 Russelwood
  Dr and 3351 Keystone Ave $65 - and seven of the eight are NO DEALs on the comps; the eighth is
  3639 Kerwin Dr.
- **Assignment and financing bans:** 8 rows fail Stage 1's assignment check, and 3353 Elk Point Dr is
  package-only.
- **Stage 1's band model is often far above the sold market here.** It put 4167 Windermere Rd at
  $113,390-$140,070 against a sold ARV of $75,000, and 3716 Naylor Dr at $120,428-$148,764 against
  $179,000. 3639 Kerwin Dr is the one the model gets right ($130,169-$160,797 against $133,500).

## Comps and provenance

The Redfin AVM comparable-sales endpoint, the Redfin search API and a sold-date filter on the ZIP's
search URL were all unusable on 2026-12-08 (HTTP 500, the wrong market, or the filter ignored). The
pool is therefore the "Recently sold homes" set printed on the three Redfin pages for 38128 - 111 tiles
read across `recently-sold`, `/page-2` and `/page-3`, of which 109 are recorded in
`ibuyhomes/comps_38128_source.json` (the two land tiles are not).

- **Not comps:** 5 condos, 1 townhouse (2814 E Hickory Blf), 3592 Epping Hills Cv (a new build the
  Census geocoder could not match) and 2780 Raleigh Lagrange Rd (10,512 sq ft at $1,025,000, also
  unmatched).
- **Pooled:** 101 single-family sales closed **2026-09-10 to 2026-12-07**, median $130,000, range
  $45,000-$269,900. 63 carry a square footage; 38 do not, so the +/-15% size rule is not applied to
  them.
- **Window:** about three months, not the engine's six. Redfin would not accept `sold-date=6mo` on
  this ZIP, so every comp passes the date test and each dossier says so.
- **Coordinates:** Census geocoder (Public_AR_Current) for the comps; the subjects use the Redfin
  static-map centre on their detail page, except 4167 Windermere Rd and 3769 Black Forest Dr, which
  use the Census geocoder (the two readings for Windermere are 0.02 mile apart).
- **No AVM.** The Redfin pages render no Redfin Estimate and Zillow shows no Zestimate for 3769 Black
  Forest Dr, so the AVM sensitivity row is dropped and the ARV rests on the sales alone.
- **Condition notes.** 52 comps carry the listing text printed on their sale tile; the text is shown
  against the row in each dossier's comp table. The engine cannot machine-check "turnkey".

`ibuyhomes/comps_38128.py` is the pool as the underwriter reads it; `underwrite_38128.py` labels each
row with the page it came from.

## Discrepancies (recorded, not silently resolved)

| Property | Conflict | Treatment |
|---|---|---|
| 3621 Royal Wood Dr | Redfin's remarks say "needs rehab"; Stage 1's distress bank did not contain the phrase | Phrase added to the bank; regressions above. |
| 3769 Black Forest Dr | Redfin spells the street "Black Forrest Dr" and prints no link on the merged row | Address alias merges the two spellings. Facts were read on the Zillow detail page; Redfin's tile (home/60788820) corroborates $79,900, 4/2, built 2003, 0.23 acre, 49 days. |
| 3769 Black Forest Dr | Zillow prints "tax assessed value $120,400"; the engine's line calls its figure a county appraised value | Labelled "Zillow tax assessed value" in the dossier, with the direction of the gap stated (65% above the comp median). It costs one confidence point under the existing rule. |
| 3607 Russelwood Dr | Cut dated 12/4/2026 on Zillow; Redfin's banner says "lowered by $5K" with the listing updated Dec 6 | Both dates are printed. |
| 3607 Russelwood Dr | 1,620 sq ft (listing text citing updated county tax records) vs 1,641 (Zillow card) | 1,620 is used; the other figure is named in the facts file. |
| 3426 Keokee Cv | $3,000 cut on 11/16/2026 shows on the Zillow tile; the Redfin detail page shows no price-drop banner | Recorded from the Zillow tile. |
| 4167 Windermere Rd, 4575 Spring Glen Dr, 4247 Trudy St, 3639 Kerwin Dr, 3607 Russelwood Dr | The portal tile capture cuts the description at 700 characters | The full text was read on each Redfin detail page; the dossier prints that text and names the source. |
| 3062 James Rd, 3711 Wolf Trail Dr | Redfin prints the lot as 1.24 and 0.39 acres | Converted to 54,014 and 16,988 sq ft; the facts file records the conversion. |
| All subjects | No listing-agent phone number appears on any page read | Every dossier says "not shown on the page". |
| MARGINAL dossiers (template) | The engine's line "Breakeven ARV at the list price: $X" is the ARV at which MAO reaches 70% of list - the VIABLE threshold - not the ARV at which MAO equals the list | Relabelled in the 38128 dossiers, which print both figures. The published 13-ZIP and 38111 dossiers keep the engine's wording. |

Facts that could not be re-verified against the captured pages were left out of the dossier rather
than reconstructed. `ibuyhomes/verified_38128_facts.json` is the machine-readable record of what the
dossiers rely on, with a source field on every entry.

## Where this run departs from the 38122 run

1. **Comps come from the ZIP's own sold pages** (101 sales) rather than from a subject's detail page
   and its neighbours' pages. Each subject is comped against the ZIP's own market.
2. **The pool window is three months, not six**, because Redfin would not accept the sold-date filter.
3. **There is no AVM sensitivity row**, because no portal AVM was available.
4. **Stage 1's distress bank gained "needs rehab"** (above).
5. **A no-comp file is carried as a dossier** with the offer math and the outreach script replaced by
   the reason and the pool limitation.
6. **The two-bed gate prints why it fails**, not only the count.
7. **`atl_deals ingest` gained `--zip`**, so the three out-of-ZIP tiles are dropped at ingest instead
   of by hand.

All are in the 38128 layer and the two shared files named above; the published 13-ZIP outputs, the
38111 files and the 38122 files are unchanged.

## Known limits

- The three-month comp window is the binding limit on this run. A six-month window could add sales in
  the thin pockets (James Road, Davis Circle) where three or fewer sales qualify.
- 38 of the 101 comps carry no size, so 15 of the 22 files lose a confidence point for it; 18 lose one
  for a price range over 50% of the median. 15 files are at confidence 2 or lower.
- Comp age and turnkey condition are not machine-checked: the sale tiles do not print a year built.
- Zillow's <=$80,000 band was not fully rendered. Redfin's two result pages are the complete for-sale
  set at this cap (71 tiles), so nothing is missing from the inventory, but some cheap rows are seen
  on Redfin and Homes.com only.
- Zillow's manufactured-home cards print "Home for sale" and its auction cards print no price, so
  neither parses; the three manufactured homes in the inventory (4909 Winter Cv, 4809 Kinard Dr,
  4938 Cloyce Cv) come from Redfin only.
- Homes.com's agent and brokerage are printed on one line for some tiles and split for others, and
  the brokerage pattern lacks the word "Properties", so "901 Properties" and "Small Town Hunting
  Properties" may not register.
- Parcel number, zoning and tax assessment were not captured, except for 3769 Black Forest Dr.

## Re-running

```bash
python3 -m atl_deals ingest --capture "data/raw/*_38128_2026-12-08.txt" --zip 38128 \
    --out data/inventory_38128.csv
python3 -m atl_deals screen --config config/buybox.memphis.json --listings data/inventory_38128.csv \
    --out reports/memphis_38128_probe.csv
python3 ibuyhomes/stage1_filter.py --listings data/inventory_38128.csv \
    --probe reports/memphis_38128_probe.csv \
    --out-candidates ibuyhomes/stage1_38128_candidates.csv \
    --out-disqualified ibuyhomes/stage1_38128_disqualified.csv
python3 ibuyhomes/underwrite_38128.py
```

The first three reproduce the committed 38128 CSVs byte for byte, and `underwrite_38128.py` run twice
writes identical files. `stage1_filter.py` with no arguments still reproduces the committed 13-ZIP
outputs. `underwrite_38128.py` writes only `*_38128*` files and `dossiers_38128/`; it never touches
the published Stage 2 CSVs, `dossiers/`, or the 38111 and 38122 files.

ZIPs still unrun, by row count in the 13-ZIP sweep (`reports/memphis_matrix.csv`): 38104 (10),
38105 (7), 38119 (7), 38125 (6), 38141 (5), 38103 (5), 38135 (3), 38120 (2), 38131 (1), 38133 (1),
38132 (0).
