# ZIP 38111 - Stage 1 + Stage 2 (list price <= $125,000)

Portal snapshot **2026-12-08**. Underwriting as-of date **2026-12-08**, so the six-month comp window
closes **2026-06-08**.

Why that date: it is the date of the captures in `data/raw/*_38111_2026-12-08.txt`, and every list date
read from a price-history table reconciles with the portal's days-on-market counter at that date
(for example 3875 Fizer Ave: listed 9/4/2026, DOM 95). The engine, the buy-box gates, the rehab tiers,
the offer formula and the confidence rules are the ones used for the published 13-ZIP run
(`underwrite.py`); nothing in that file was changed for this run.

## Funnel

| Step | Count | File |
|---|---:|---|
| Parsed tiles (Redfin 56, Zillow 52 of 58, Homes.com 35) | 143 | `data/raw/*_38111_2026-12-08.txt` |
| Merged inventory | 57 | `data/inventory_38111.csv` |
| Probe bands | 0 TAKE / 13 THIN / 26 NEGOTIATE / 12 WATCH / 6 PASS | `reports/memphis_38111_probe.csv` |
| Stage 1 candidates | 13 | `ibuyhomes/stage1_38111_candidates.csv` |
| Stage 1 disqualified | 44 | `ibuyhomes/stage1_38111_disqualified.csv` |
| Verification drops | 5 | `ibuyhomes/verification_38111_drops.csv` |
| Verified and underwritten | 8 | `ibuyhomes/verified_38111_candidates.csv` |
| Dossiers | 8 | `ibuyhomes/dossiers_38111/` |

No 38111 listing reached the TAKE band, so none of them is a candidate for the takes tab.

## Result

| # | Address | Ask | Specs | DOM | Comps | ARV | Conf | Rehab | MAO | % of list | Verdict |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | 4303 Leatherwood Ave | $115,000 | 2/1, 1,212 sf, 1955 | 56 | 5 | $127,500 | 2 | $30,300 | $48,950 | 43% | MARGINAL |
| 2 | 3859 Fizer Ave | $104,900 | 3/2, 1,050 sf, 1993 | 137 | 3 | $85,000 | 1 | $45,250 | $4,250 | 4% | NO DEAL |
| 3 | 3875 Fizer Ave | $74,900 | 3/2, 1,085 sf, 1993 | 95 | 3 | $85,000 | 1 | $46,125 | $3,375 | 5% | NO DEAL |
| 4 | 3503 Wilshire Rd | $79,900 | 3/2, 1,032 sf, 1950 | 89 | 5 | $82,500 | 2 | $44,800 | $2,950 | 4% | NO DEAL |
| 5 | 3460 Kirby Ave | $64,900 | 3/1, 947 sf, 1952 | 63 | 3 | $80,000 | 2 | $61,615 | -$15,615 | - | NO DEAL |
| 6 | 1541 Hope St | $82,000 | 3/1, 947 sf, 1952 | 22 | 3 | $80,000 | 2 | $61,615 | -$15,615 | - | NO DEAL |
| 7 | 3673 S Deerwood Ave | $75,000 | 4/1, 1,473 sf, 1954 | 112 | 3 | $112,000 | 1 | $85,285 | -$16,885 | - | NO DEAL |
| 8 | 4084 Wildwood Dr | $99,900 | 3/1.5, 1,504 sf, 1953 | 70 | 4 | $101,000 | 2 | $86,680 | -$25,980 | - | NO DEAL |

Full table: `ibuyhomes/stage2_38111_underwriting.csv`.

**0 VIABLE, 1 MARGINAL, 7 NO DEAL.** As in the 13-ZIP run, nothing clears the formula at the list price.

The one MARGINAL is fragile. 4303 Leatherwood Ave is underwritten as a 2-bed plus office, which is what
the 2026 listing says. The public record and the 2019 listing say 3 bedrooms. As a 3-bed, 1744 Tahiti Ln
(4/1, $115,000, 0.52 mi) qualifies and the ARV falls to $120,000, which makes the MAO $43,700 - 38% of
list, a NO DEAL. The dossier shows both readings side by side. Confirm the bedroom count with the
listing agent before any offer.

## Comps and provenance

The Redfin AVM comparable-sales endpoint and the Redfin autocomplete endpoint were both unreachable on
2026-12-08, so the comps are the closed sales printed in the "Nearby comparable homes" block of each
subject's Redfin detail page, plus the 38117 sales already verified for the Sea Isle file in the 13-ZIP
run (they are within a mile of Leatherwood). `ibuyhomes/comps_38111.py` is the verbatim record of the 44
sales; `underwrite_38111.py` adds a provenance label to each and asserts at import that the two agree.
Distances are haversine from the Redfin subject coordinates to Census-geocoded comp addresses.

Consequences of that source, stated in every dossier: comp year built and turnkey condition are not
exposed on the detail-page comp cards, so "similar age" and "turnkey" were not machine-checked; sq ft is
missing on many comps, so the +/-15% size rule is applied only where sq ft is published; and several
subjects end up with only three qualifying comps inside 0.5 mile, which caps ARV confidence at 1-2.

## Discrepancies (recorded, not silently resolved)

| Property | Conflict | Treatment |
|---|---|---|
| 3503 Wilshire Rd | DOM 89 vs first listed 6/22/2026 (169 days) | Both shown in the dossier. Both are over 45 days, so the 77.5% anchor is unaffected. |
| 3673 S Deerwood Ave | DOM 112 vs first listed 8/4/2026 (126 days) | Same. |
| 4084 Wildwood Dr | DOM 70 vs first listed 9/18/2026 (81 days) | Same. |
| 3503 Wilshire Rd | 1,032 sq ft (public record, remarks) vs 1,045 (Zillow, Homes.com) | Underwritten at 1,032. |
| 3673 S Deerwood Ave | 1,473 sq ft / built 1955 (public record) vs 1,372 / 1954 (listing) | Underwritten at 1,473 / 1954. |
| 1541 Hope St | 947 sq ft (public record) vs 978 (portals); lot 29 x 126 ft vs tile "3,484 sq ft / 0.26 acres" | Underwritten at 947 sq ft; the lot conflict is noted. |
| 4303 Leatherwood Ave | 2 bed + office (listing) vs 3 bed (public record, 2019 listing) | Underwritten as a 2-bed; both readings shown. |
| 3875 Fizer Ave | The 9/25/2026 price row was truncated in the capture | $99,900 is stated as the balance of the $40,000 total, not as a read value. |
| 3875 Fizer Ave | Prior-sale block identical to 3859 Fizer Ave's | Treated as a possible portal carry-over and not used. |
| 3503 Wilshire Rd | Intermediate price steps were not retained | Only the verified facts are stated: listed 6/22/2026 at $109,900, four cuts totalling $30,000, last $5,000 cut dated 12/4/2026 on Zillow. |
| 3859 Fizer Ave, 4303 Leatherwood Ave | Cut dates | Zillow's dates are used (11/19/2026 and 11/23/2026); Stage 1's own price-cut field agrees. |

Facts that could not be re-verified against the captured pages were removed from the dossiers rather
than reconstructed. `ibuyhomes/verified_38111_facts.json` is the machine-readable record of what each
dossier relies on.

## Where this run departs from the 13-ZIP run

All four are in the 38111 layer only; `underwrite.py` and the published 13-ZIP outputs are unchanged.

1. **3460 Kirby Ave is underwritten at the medium tier.** It has no condition remarks and no system
   disclosures, so the interior scope is unknown. The 13-ZIP run put generic descriptions like this at
   the light tier; at the light tier the MAO would be $3,325 (5% of list), so the verdict does not change.
2. **Light-tier dossiers carry a medium-tier sensitivity row** (for example 3875 Fizer Ave: MAO -$18,325).
3. **NO DEAL dossiers with a small positive MAO carry a "do not send" guard** above the outreach script.
   The 13-ZIP dossiers print the formula's offer without a guard ($4,000, $100, $200).
4. **4303 Leatherwood Ave's Gate 1 evidence names the three 2-bed sales**, including 4545 Flamingo Rd
   (906 sq ft), which is outside the +/-15% size band and therefore not in the ARV set. It is counted
   only as evidence that 2-bed sales clear the $85,000 floor.

## Known defect in the published 13-ZIP inventory

`data/inventory_from_public.csv` (155 rows) and everything derived from it are left exactly as pushed.
The parser fixes made for this run show that the published inventory double-counts three properties
under different address spellings:

- 3218 Thirteen Colony Mall **Unit 4B** / **APT 4B** (38115)
- 4721 Queens Lace Ct **Unit 56** / **#56** (38118)
- 5261 Flowering Peach Dr **Unit 5261** / **#5261** (38115)

The corrected inventory has 152 rows. The fixes also change, on rows that exist in both: 58 remarks
(the published file carries a neighbouring tile's description on some Redfin rows), 13 Homes.com price
cuts that were previously dropped, 7 notes, 3 status-evidence and listings-for values, 2 sq ft values and
1 DOM value.

Corrected files, written separately so nothing published is overwritten:

| File | Rows | Note |
|---|---:|---|
| `data/inventory_from_public_corrected.csv` | 152 | `python3 -m atl_deals ingest --capture "data/raw/*_2026-12-04.txt"` |
| `reports/memphis_public_probe_corrected.csv` | 152 | 32 TAKE / 35 THIN / 37 NEGOTIATE / 10 WATCH / 38 PASS |
| `reports/memphis_takes_for_sheets_corrected.csv` | 32 | the takes for the second tab |

Only 4721 Queens Lace Ct Unit 56 leaves the TAKE band. Six other rows change fields (price cut,
assignable, listings for). Two rows, 329 Sullivan Dr and 2035 Rile St, now have unknown sq ft and fall to
PASS with ARV 0 because the published values (744 and 1,036) belonged to neighbouring tiles; neither was
ever a TAKE. `scripts/make_takes_csv.py` projects a probe's TAKE band into the 10-column takes file; run
on the published probe it reproduces `reports/memphis_takes_for_sheets.csv` byte for byte.

## Google Sheet status

The Google Sheets connection cannot open `Memphis TAKEs - 2026-12-04`
(`1lswn7p_7_kex-1hm4vjadty5a7tYkc4Um6QT_qEhAyw`): its credentials validate, but the Sheets API returns 403
"The caller does not have permission" for that file, while the Google Drive connection shows the Drive
account as the file's owner. The two connections are on different Google accounts - the Sheets connection
created a new file that the Drive connection then reported as 404.

That original file is untouched. A Drive export of its first tab matches
`reports/memphis_takes_for_sheets.csv` row for row (Sheets upper-cased the booleans on import).

On the user's instruction the corrected takes were delivered as a new spreadsheet holding both tabs:

- **Memphis TAKEs - original (2026-12-04) and corrected (2026-12-08)**
- ID `1SCpZyMNP1i4GkqG8NWWS3Yn5KZRFg3jO1lYrI5lhSPE`
- <https://docs.google.com/spreadsheets/d/1SCpZyMNP1i4GkqG8NWWS3Yn5KZRFg3jO1lYrI5lhSPE/edit>
- Tab `Original`: header + the 33 published takes. Tab `Corrected`: header + the 32 corrected takes.
- Both tabs were read back after writing and match the CSVs cell for cell.
- It is owned by the account behind the Sheets connection, not the account that owns the original file.

To get the corrected tab into the original file, either reconnect Google Sheets with the account that owns
it, or copy the `Corrected` tab across from the new file (right-click the tab, Copy to, choose the
original).

## Re-running

```bash
python3 -m atl_deals ingest --capture "data/raw/*_38111_2026-12-08.txt" --out data/inventory_38111.csv
python3 -m atl_deals screen --config config/buybox.memphis.json --listings data/inventory_38111.csv \
    --out reports/memphis_38111_probe.csv
python3 ibuyhomes/stage1_filter.py --listings data/inventory_38111.csv \
    --probe reports/memphis_38111_probe.csv \
    --out-candidates ibuyhomes/stage1_38111_candidates.csv \
    --out-disqualified ibuyhomes/stage1_38111_disqualified.csv
python3 ibuyhomes/underwrite_38111.py
```

`stage1_filter.py` with no arguments still reproduces the committed 13-ZIP outputs.
`underwrite_38111.py` writes only `*_38111*` files and `dossiers_38111/`; it never touches the published
Stage 2 CSVs or `dossiers/`.
