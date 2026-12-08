# IBUYHOMES — Apex Acquisitions Engine (Memphis, 13 TAKE ZIPs)

Run date: 2026-12-08. Portal snapshot: 2026-12-07 (latest listing updates seen on Redfin / Zillow).

ZIPs: `38106, 38107, 38108, 38109, 38112, 38114, 38115, 38116, 38117, 38118, 38126, 38127, 38134`

## Funnel

| Stage | Count |
|---|---|
| Inventory rows ingested (Zillow / Redfin / Homes.com captures, ≤ $100k) | 155 |
| Distinct de-dup hashes (`HOUSE# + STREET + ZIP`) | 151 (4 unit-number collisions merged) |
| Stage 1 candidates (Gates 0–3 + distress matrix + channel + assignment) | 34 |
| Survived portal verification of every candidate (year built, channel, status, terms) | 12 |
| Underwritten in Stage 2 | 10 |
| Deals that clear MAO at the list price | **0** |
| Best lead (MAO within reach of the list) | **1 — 1485 Sea Isle Rd** |

## Files

| File | What it is |
|---|---|
| `stage1_filter.py` | Stage 1: de-dup hash, raw-capture mining, Gates 0–3, full directive distress bank, channel and assignment rejection. |
| `stage1_candidates.csv` / `stage1_disqualified.csv` | Stage 1 output (34 / 121) with the exact `fail` string per row. |
| `zillow_links.csv` | Zillow detail URLs for the Stage 1 candidates. |
| `verified_candidates.csv` | Every Stage 1 candidate with its verification outcome (12 passed, 22 dropped) and the evidence. |
| `verification_drops.csv` | The 22 drops with reason, quoted evidence and source page. |
| `underwrite.py` | Stage 2: comp filtering, ARV, rehab, Target Buy-In, MAO, DOM anchor, dossier rendering. All subject data is hand-verified and hard-coded. |
| `stage2_underwriting.csv` | One row per underwritten property. |
| `dossiers/NN-address.md` | IBUYHOMES Qualified Deal Dossier, one per underwritten property. |

Re-run: `python3 stage1_filter.py && python3 underwrite.py` from `deal-sourcing/`.

## Stage 2 method

Applied identically to every subject; full detail is in the `underwrite.py` docstring.

- **Comp qualifies** if: SFR · closed ≤ 6 months · beds within ±1 · sq ft within ±15% (where published) ·
  inside the radius · price ≥ 50% of the median of *every* sale inside the radius (non-market filter).
- **Radius:** 0.5 mi; if fewer than 3 qualify, the 1.0 mi suburban allowance. The 5 nearest qualifying
  comps are used (the directive's 3–5 rule); any others are listed as reviewed.
- **ARV** = median of the used comps × (1 + spec adjustment), rounded to $500. Spec adjustment is
  −8% per full bath the subject is short of the comp median (cap ±8%) and ±5% if the subject's sq ft
  differs from the comp median by more than 15% (needs ≥2 comps with sq ft); total cap ±10%.
- **ARV confidence** starts at 4 (≥4 comps), 3, 2, 1 by comp count — so fewer than 3 comps is ≤2 as the
  directive requires — then −1 for a price range over 50% of the median, −1 for a trusted portal AVM more
  than 20% away, −1 if fewer than half the comps carry sq ft, −1 if the county appraised value is more
  than 20% below; floor 1, cap 5.
- **Rehab** = tier × sq ft (Light $25, Medium $45, Heavy $75) + evidenced add-ons (roof $10,000, HVAC
  $9,000, panel $5,000, water heater $2,000, foundation $12,000).
- **Target Buy-In** = ARV × 70% − rehab. **MAO** = Target Buy-In − $10,000.
- **Anchor** = MAO × 90% (DOM ≤ 14), × 85% (15–45), × 77.5% (> 45 or multiple price cuts).
- **Verdict:** `VIABLE` if MAO ≥ 70% of list, `MARGINAL` if 40–70%, `NO DEAL` below that or with a
  negative MAO, `NO DEAL - GATE 2` if the ARV falls under the buy-box floor.

The directive's formula and DOM anchor are used. `../STANDARDS.md` retires the MAO × 85% anchor in favour
of 65% of asking and drops the repair term from MAO; that is a different house standard and was not applied.

## Results

| Property | Ask | ARV | Conf | Rehab | MAO | Anchor | MAO / list | Verdict |
|---|---|---|---|---|---|---|---|---|
| 1485 Sea Isle Rd | $79,900 | $179,000 | 2 | $62,605 | $52,695 | $40,839 | 66% | MARGINAL |
| 5096 Belfast Dr | $99,900 | $85,000 | 2 | $28,875 | $20,625 | $15,984 | 21% | NO DEAL |
| 4171 Cliffdale St | $54,900 | $92,500 | 2 | $49,575 | $5,175 | $4,011 | 9% | NO DEAL |
| 3958 Bishops Bridge Rd | $89,900 | $97,000 | 2 | $57,825 | $75 | $58 | 0% | NO DEAL |
| 2287 Pamela Dr | $99,900 | $89,000 | 2 | $52,475 | −$175 | – | 0% | NO DEAL |
| 1368 Kerr Ave | $55,000 | $77,000 | 1 | $58,950 | −$15,050 | – | −27% | NO DEAL |
| 3421 Piney Woods Ave | $75,000 | $83,000 | 2 | $65,080 | −$16,980 | – | −23% | NO DEAL |
| 4975 Tulane Rd | $49,900 | $84,000 | 1 | $69,715 | −$20,915 | – | −42% | NO DEAL |
| 3433 Beech Grove Rd | $74,900 | $74,000 | 1 | $41,500 | $300 | $232 | 0% | NO DEAL – Gate 2 |
| 5423 Lexie St | $74,900 | $73,500 | 2 | $43,100 | −$1,650 | – | −2% | NO DEAL – Gate 2 |

Two Stage 1 survivors were dropped before underwriting: `1654 Ely St` (co-listed on Auction.com; lender-owned)
and `3451 Birdsong Ferry Rd` (2-bed with no 2-bed comp within 1.0 mi and an implied ARV near $54,000).

### The one lead

`1485 Sea Isle Rd` is the only property where the formula reaches a number a seller might take: MAO $52,695
against a $79,900 list that has already been cut three times. It is **not** a clean deal:

- The five in-radius comps say $179,000. The Redfin AVM says $74,021 and the county appraised value is
  $120,400. The AVM is below every one of its own six comps, so it is treated as unreliable — but the
  county figure is not, and it is why confidence is 2/5.
- The rehab is budgeted Medium with roof and HVAC add-ons because nothing is disclosed. If a walk-through
  shows a light scope, MAO rises to $72,075; if the ARV is the county's number, MAO falls to $11,675.

Walk it before offering.

## Known limitations

1. **Dossier template.** The directive's exact template was not available in the workspace, so the dossiers
   follow its section list (property / source / specs · criteria verification · distress flags · condition
   audit · underwriting & spread · deal contact · psychological wedge · outreach script). Field wording is
   reconstructed, not verbatim.
2. **Distress evidence is thin on four rows.** `5423 Lexie St`, `3958 Bishops Bridge Rd`, `4171 Cliffdale St`
   and `5096 Belfast Dr` carry no physical-distress or financing keyword; they pass the matrix on
   seller-motivation terms only (repeated price reductions, or "back on the market"). `5096 Belfast Dr` and
   `3433 Beech Grove Rd` also carry negative-bank terms ("brand new" roof, "move-in ready"), so they are
   stale listings rather than distressed ones.
3. **29 rows were dropped for a vacuous test.** They have no captured remarks, so the distress matrix could
   not be evaluated; they are *unverified*, not disqualified. They are all Zillow-sourced and are listed in
   `stage1_disqualified.csv` with `fail = DIST no distress keyword matched` and an empty `remarks` column.
   Closing this needs one portal lookup per row.
4. **Stage 1 ARV is a zip-band estimate**, not comps (`../reports/memphis_public_probe.csv`). Gate 2 in
   Stage 1 is therefore provisional; Stage 2 re-tests it against sold comps, which is how Beech Grove and
   Lexie came to fail.
5. **Year built was recoverable for 3 of the 34 candidates in Stage 1.** Gate 3 was settled by hand on each
   portal detail page; that verification is recorded in `verified_candidates.csv` and `verification_drops.csv`
   but is not re-runnable from the script.
6. **Comp age and turnkey condition are not machine-checked** — the AVM payload exposes neither. Sq ft is
   missing on roughly half the comps, so the ±15% rule and the size adjustment apply only where it is published.
7. **Stage 1 keyword bank was incomplete on the first pass** (39 of the directive's terms were missing, and
   matching was substring-based). It is now the full bank with word-boundary matching; this rescued one row
   (`3054 Coleman Ave`), which then failed Gate 3 (built 1947) and is a 30-property portfolio sale.

## Data conflicts

- `1368 Kerr Ave`: beds are 2 on the public record, 3 on the MLS tile, 3/2 in the remarks; lot size 4,770 vs
  4,356 sq ft. Underwritten as 3 beds / 1 bath. Its "new roof 11/12/2026 … tenant $835/month" remark is
  stored under `487 E Gage Ave` in the Zillow capture but belongs to Kerr (confirmed on the Redfin page).
- `80 E Bodley Ave` (disqualified): the Zillow capture stores the remarks for `329 Sullivan Dr` under this
  address. Treat the `remarks` column as unreliable for Zillow-sourced rows without a cross-check.
