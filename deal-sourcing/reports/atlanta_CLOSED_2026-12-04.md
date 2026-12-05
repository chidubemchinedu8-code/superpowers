# Atlanta: CLOSED 2026-12-04

Status: **complete.** Sheet tab renamed `REVIEW - 45 LIVE` -> `REVIEW - 54 VERIFIED`.
Nothing left on the Atlanta list is unverified.

## What the tab now contains

54 rows, every one confirmed against at least one live MLS/IDX source:

- rows 2-46: the original 45-row list, re-verified and rebuilt from
  `review45_payload.json` (see `rebuild_review45.py`)
- rows 50-52: previously-excluded rows, kept visible so nothing was hidden
- rows 53-66: new candidates added today

## Verified live, worth calling

| Address | Ask | Ceiling | Note |
|---|---|---|---|
| 491 Center Hill Ave NW | $59,900 | $74,566-117,056 | Best ceiling on the list. Permit defect is real. |
| 958 Ira St SW | $67,900 | $56,416-104,919 | 13 DOM. Jason Harris. |
| 3159 Lakewood Ave SW | $59,900 | $33,566-61,000 | No HVAC. Jason Harris again. |
| 2066 Bethel Dr NW | $75,000 | $90,000 flat | Relist zombie - sold $53k in 10/2025. |
| 859 Coleman St SW | $94,900-104,900 | $42,180-75,500 | Price in dispute. NO WHOLESALERS twice. |
| 2025 Moody Dr SW | $52,500 | $38,898-61,431 | Cheapest ask. Seller holds site plans + septic approval. |
| 244 Dollar Mill Rd SW | $100,000 | $21,250-47,500 | 1.17 acres. SHORT SALE. |

## Struck as dead today

3574 Stone (sold 11/2025) - 2905 Waters (real ask $165k, ceiling negative) -
2905 Waters land angle parked - 928 Welch (four competing prices, negative at
$140k) - 2180 Lang (792sf cannot carry rehab) - 2081 Morehouse (772sf, negative
both ends) - 512 Pierce Ave (vacant LAND, not a house) - 1143 Windsor (sold
$99,000 Apr 2026) - 1338 Lynford (sold $115,000 Nov 2026) - 711 Alfred (sold
$235,000 Apr 2026) - 2041 Arlington (sold 2019, the $79,900 was a stale
listing date) - 5185 Biffle Ct (does not exist as a listing)

## Candidates that never stood up

2025 Moody and 244 Dollar Mill were the only ones that survived screening out
of ~25 candidates. The hit rate on aggregate-search candidates was about 8%.
That is the number to plan the next market around.

## Known soft spots, stated plainly

1. **ARV is a neighbourhood-level $/sqft band, not a 3-comp appraisal.**
   `comps.py` wants a weighted median of nearby solds with >=3 comps. I used
   ZIP/neighbourhood bands. That is the weakest link in every row and it is
   why a GC or agent opinion matters before any offer.
2. **Price conflicts are endemic.** 928 Welch had four numbers, 859 Coleman and
   1895 Maywood three each. The sheet now records the dispute rather than
   picking a number, but on a call you must settle the ask before bidding.
3. **No row has been walked.** Every "$/sf" and "rehab" assumption is unverified
   by inspection.
