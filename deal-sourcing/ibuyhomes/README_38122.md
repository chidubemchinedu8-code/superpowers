# ZIP 38122 - Stage 1 + Stage 2 (list price <= $125,000)

Portal snapshot **2026-12-08**. Underwriting as-of date **2026-12-08**, so the six-month comp window
closes **2026-06-08**.

Why this ZIP: it is the next unrun ZIP in the sweep's own ranking
(`reports/memphis_all_zips_2026-12-04.csv`: 24 rows, 9 THIN, 3 NEGOTIATE, 12 active - more than any
other ZIP not yet run; 38128 is next with 22 / 5 / 1 / 6). The $125,000 list cap is the one used for
38111. The engine, the buy-box gates, the rehab tiers, the offer formula and the confidence rules are
the ones used for the published 13-ZIP run (`underwrite.py`); nothing in that file was changed for
this run.

## Funnel

| Step | Count | File |
|---|---:|---|
| Parsed tiles (Redfin 33, Zillow 31 of 36, Homes.com 16) | 80 | `data/raw/*_38122_2026-12-08.txt` |
| Merged inventory | 33 | `data/inventory_38122.csv` |
| Probe bands | 1 TAKE / 8 THIN / 11 NEGOTIATE / 11 WATCH / 2 PASS | `reports/memphis_38122_probe.csv` |
| Stage 1 candidates | 2 | `ibuyhomes/stage1_38122_candidates.csv` |
| Stage 1 disqualified | 31 | `ibuyhomes/stage1_38122_disqualified.csv` |
| Verification drops | 1 | `ibuyhomes/verification_38122_drops.csv` |
| Verified and underwritten | 1 | `ibuyhomes/verified_38122_candidates.csv` |
| Dossiers | 1 | `ibuyhomes/dossiers_38122/` |

The probe's one TAKE, 3981 Grahamdale Cir Unit 3981-B at $65,900, is a condo and fails Gate 0 in
Stage 1, so there is no 38122 takes file.

Stage 1 disqualification reasons (17 of the 31 rows carry more than one): 16 no distress keyword,
14 built before 1950, 12 two-bed under 900 sq ft, 6 condo, 4 seller blocks assignment, 2 one-bed,
2 ARV unverified, 1 multi-family.

## Result

| # | Address | Ask | Specs | DOM | Comps | ARV | Conf | Rehab | MAO | % of list | Verdict |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | 552 Stanley Dr | $75,000 | 2/1, 922 sf, 1950 | 107 | 3 | $130,000 | 1 | $51,490 | $29,510 | 39% | NO DEAL |

Full table: `ibuyhomes/stage2_38122_underwriting.csv`.

**0 VIABLE, 0 MARGINAL, 1 NO DEAL.** The other Stage 1 survivor, 3437 Coleman Ave ($124,950), was
dropped at verification: its Redfin page says it was built in 1920, which fails Gate 3.

The NO DEAL is close to the line and the dossier says so. At the base case the formula allows $29,510,
which is 39% of the $75,000 list; the MARGINAL band starts at 40%, so the ARV would have to reach
$130,700 - $700 more - for the verdict to change. That is not a reason to expect it to. The ARV rests
on three sales, and the dossier runs four readings of that set (below); they span $22,510 to $29,510
of MAO, so every reading is a NO DEAL. The only route to MARGINAL is a light, cosmetic-only rehab
($47,950, 64% of list), and the listing sells the house "As Is" with original hardwood floors and no
kitchen or bath disclosure. VIABLE would need an ARV near $163,000, which is the renovated High Point
Terrace level and not this block.

Stage 1's band model put the ARV at $133,690-$167,112 (922 sq ft x $100-$125 x the 1.45 size factor
for houses under 1,100 sq ft). The sold comps put it at $130,000, just under the bottom of that range:
the two same-size sales on the next block closed at $131 and $141 a square foot, not the $145-$181 the
model implies.

## What the ZIP looks like at this cap

Most of the 33 listings are rental stock rather than distressed retail listings, which is why so few
pass Stage 1:

- **Tenant or lease in place (17):** rents run $700-$1,250 a month. Cheapest are 3406 Buchanan Ave
  $80,000 at $700 and 3706 Townes Ave $74,900 at $900.
- **Package-only sellers (6):** 3417 Rockwood Ave $100,000, 3551 Rockwood Ave $125,000, 749 Freeman St
  $110,000 and 1191 N Graham St $95,000 are four of a 30-property package; 3323 Farmville Ave $115,710
  is in a 103-home package; 3449 Henry Ave $89,950 is in the same $906,000 eight-listing package as
  38111's 3588 Hendricks Ave.
- **Assignment or wholesale bans (5):** 1341 Isabelle St, 3335 Cicalla Ave, 1137 Biltmore St,
  3435 Farmville Ave (a duplex) and 961 N Highland St. Five more restrict financing: three say "no
  creative finance offers", 3334 Given Ave is cash or conventional only, and 3787 Fairmont Ave is cash
  buyers only.
- **Condos (6):** three units at 475 N Highland St and three at Grahamdale Cir.

## Comps and provenance

The Redfin AVM comparable-sales endpoint and the Redfin autocomplete endpoint were both unreachable on
2026-12-08. The subject's own detail page prints six sales, but only two of them qualify (596 Waring Rd
and 465 Gerald Rd): 481 Vaughn Rd is 1,488 sq ft, 464 Sharon Dr is 0.54 mi away, 4370 Given Ave is
0.73 mi away and 4166 Summer Ave closed 8.8 months ago. So the "Recently sold homes" block of the
detail pages of the nearest 38122 listings was read as well - 574 / 596 / 611 Waring Rd, 576 Stanley Dr,
906 Wrenwood St, 4394 Owen Ave, 4166 Summer Ave, 465 Gerald Rd, 465 Grahamwood Dr, 481 Vaughn Rd,
464 Sharon Dr, 4370 Given Ave and 781 Eastern Dr.

`ibuyhomes/comps_38122.py` is the verbatim record of the 36 sales captured;
`underwrite_38122.py` adds a provenance label to each and asserts at import that the two agree.
33 of the 36 are within the 1.3-mile pool radius; three qualify inside 0.5 mile. Distances are
haversine from the Redfin subject coordinates to Census-geocoded comp addresses.

The three used: 574 Waring Rd $130,000 (0.08 mi, 3/1, 920 sq ft), 596 Waring Rd $120,000 (0.10 mi,
2/1, 918 sq ft) and 465 Gerald Rd $196,000 (0.39 mi, 2/1, 1,050 sq ft). The first two are
tenant-occupied investor sales on the next block; the third is an updated house in High Point Terrace.
That spread is why the confidence is 1.

## Discrepancies (recorded, not silently resolved)

| Property | Conflict | Treatment |
|---|---|---|
| 552 Stanley Dr | DOM 107 (Redfin counter) vs 108 (Redfin offer-insights panel and calendar days from 8/22/2026) | Both shown in the dossier. Both are over 45 days, so the 77.5% anchor is unaffected. |
| 552 Stanley Dr | Last price cut 11/14/2026 (Redfin) vs 11/13 (Zillow) | Redfin's date is used; Zillow's is noted in the dossier. |
| 552 Stanley Dr | Redfin Estimate $67,546 vs comp ARV $130,000 | The estimate is below all six sales on its own page ($120,000-$230,000), so it is treated as untrusted and costs no confidence. |
| 552 Stanley Dr | Listing claims "Updated HVAC Carrier unit"; the only permit on record is a 10/7/2020 electrical service | No HVAC add-on in the base case. The dossier shows MAO $20,510 (27% of list) if the claim fails. |
| 781 Eastern Dr (comp) | Sale card 3/2 with no size vs county record 2/1 and 1,187 sq ft | Excluded on the county-record size; the dossier shows the card reading as a sensitivity (ARV $125,000). Not counted toward the two-bed gate. |
| 465 Gerald Rd (comp) | Listing 2 beds vs county record 3 beds; card prints no size | Underwritten as the marketed 2-bed at the county-record 1,050 sq ft. |
| 3437 Coleman Ave | Zillow tile has no year built; the Redfin page says 1920 | Dropped at Gate 3. |
| 475 N Highland St | Stage 1's dedup hash collides on APT 3F / 4A / 2E | All three rows survive into the disqualified file and all three fail Gate 0, so nothing is lost. |

Facts that could not be re-verified against the captured pages were left out of the dossier rather
than reconstructed. `ibuyhomes/verified_38122_facts.json` is the machine-readable record of what the
dossier relies on.

## Where this run departs from the 38111 run

All are in the 38122 layer only; `underwrite.py`, the published 13-ZIP outputs and the 38111 files
are unchanged.

1. **Comps come from the subject's page and from the pages of nearby listings.** In 38111 each
   subject's own page carried enough sales. Here it did not, and the extra pages are named above.
2. **County-record square footage is used where the sale card printed none** and the comp's own page
   was fetched: 481 Vaughn Rd 1,488, 464 Sharon Dr 950, 465 Gerald Rd 1,050, 781 Eastern Dr 1,187.
   In 38111 no comp page was fetched, so those comps carried no size and the +/-15% rule could not be
   applied to them.
3. **Condition is hand-read for 13 comps and printed against each in the dossier's comp table.** The
   engine cannot machine-check "turnkey"; in 38111 nothing was printed because the cards expose no
   condition.
4. **The dossier carries a comp-set sensitivity block** with four readings of the ARV set.
5. **Gate 1's evidence names the four two-bed sales counted** (576 Stanley Dr, 596 Waring Rd,
   465 Gerald Rd, 465 Grahamwood Dr). 576 Stanley Dr is 1,196 sq ft, outside the +/-15% size band, so
   it is not in the ARV set; it is counted only as evidence that 2-bed sales clear the $85,000 floor.

## Parser fix carried in the same commit

`atl_deals/ingest_public.py` gained a `ZILLOW_CARD` pattern. A Zillow tile's fact window used to end
at the next *parsed* tile, so a rejected card (auction, multi-family, land) handed its "N days on
Zillow", price-cut and agent lines to the listing before it. The window now ends at the next card of
any kind.

- **38111:** unchanged - `data/inventory_38111.csv` is byte-identical.
- **38122:** the inventory in this commit is the first one built with the fix.
- **Corrected 13-ZIP set:** `data/inventory_from_public_corrected.csv` changes on three rows, each a
  value that belonged to the next rejected card - 1987 Murley Ave (days on market), 2628 Burns Ave
  (price cut and note) and 1850 Quail Valley Cv #1850 (days on market and agent).
  `reports/memphis_public_probe_corrected.csv` changes on one row, 2628 Burns Ave, which loses a
  $15,000 price cut that was never its own. `reports/memphis_takes_for_sheets_corrected.csv` is
  byte-identical, so the `Corrected` tab of the Google Sheet still matches it.
- Stage 1 on the corrected set is 34 passed / 118 disqualified (was 35 / 117); 2628 Burns Ave drops
  out because its only distress signal was the neighbour's price cut. The published
  `stage1_candidates.csv` and `stage1_disqualified.csv` are untouched.

## Known limits

- The Homes.com capture for 38122 has no property links and its agent lines are split, so Homes.com
  contributes list prices and remarks only.
- Zillow prints "Price increase: $7,000 (12/6)" on 3761 Faxon Ave. The parser reads cuts only, so that
  row's `price_cut` is empty.
- Stage 1's assignment keyword bank does not match "assignment contracts and wholesale offers will
  not be accepted" (1137 Biltmore St). That row fails two other gates, so the result is unaffected.
- Comps are read from Redfin sale cards and, for 13 of them, from the comp's own page. A card can be
  wrong, as 781 Eastern Dr shows.
- The two-bed gate is counted from a named list in `underwrite_38122.py`, which asserts that each
  named sale is 2-bed, within 1.0 mile, closed inside six months and above $85,000.

## Re-running

```bash
python3 -m atl_deals ingest --capture "data/raw/*_38122_2026-12-08.txt" --out data/inventory_38122.csv
python3 -m atl_deals screen --config config/buybox.memphis.json --listings data/inventory_38122.csv \
    --out reports/memphis_38122_probe.csv
python3 ibuyhomes/stage1_filter.py --listings data/inventory_38122.csv \
    --probe reports/memphis_38122_probe.csv \
    --out-candidates ibuyhomes/stage1_38122_candidates.csv \
    --out-disqualified ibuyhomes/stage1_38122_disqualified.csv
python3 ibuyhomes/underwrite_38122.py
```

The first three reproduce the committed 38122 CSVs byte for byte. `stage1_filter.py` with no
arguments still reproduces the committed 13-ZIP outputs. `underwrite_38122.py` writes only
`*_38122*` files and `dossiers_38122/`; it never touches the published Stage 2 CSVs, `dossiers/` or
the 38111 files.
