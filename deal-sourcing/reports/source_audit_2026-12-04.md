# Public-source audit — Memphis, 2026-12-04

What I proved about each public listing site, using live pages, so the pipeline
is built on sources that return inventory rather than sources that sound good.

**No MLS, no RESO.** That line is closed.

## The finding that matters

Realtor.com was the only source behind the first 890-row inventory, and it
under-reports badly:

| ZIP | Realtor.com (what I swept) | Homes.com under $100k |
|---|---|---|
| 38106 | 123 rows in inventory (27 under $50k found live) | **153** |
| 38108 | 97 rows in inventory (18 under $50k found live) | **74 under $100k** |

On a single 38108 page, 3 of 11 listings were **net-new** — addresses the
Realtor sweep never saw. Some of those carry "No assignable offers" in the
description, which means the first worklist was recommending deals that could
not be assigned.

## Source verdicts

| Source | Working URL | Verdict |
|---|---|---|
| **Redfin** | `redfin.com/zipcode/<ZIP>/filter/max-price=<N>k` | WORKS. Best data per tile: DOM inline ("Listed 2 days"), full remarks, stable per-listing URL. 74 homes in 38108. |
| **Homes.com** | `homes.com/memphis-tn/<ZIP>/under-<N>k/` | WORKS. Deepest inventory. Prints "No assignable offers" / "no wholesalers" verbatim, plus price drops and agent phone. |
| **Xome** | `xome.com/realestate/tn/memphis/<ZIP>` | WORKS at ZIP scope. 38108: 38 auction + 163 traditional. The city path returns national junk. |
| **Foreclosure.com** | `foreclosure.com/listings/memphis-tn/` | WORKS. 5,494 Memphis listings by channel: bank-owned 344, shadow 266, preforeclosure 410, sheriff 131, city-owned 1,186, auction 256, short 93. Carries Hubzu/HUD/Fannie/Freddie. |
| **Realtor.com** | `.../realestateandhomes-search/<ZIP>/type-single-family-home/price-na-<N>k` | WORKS but thinnest. Use to confirm a specific address and to read DOM on a detail page. Never treat its count as the market. |

**FAILED — recorded so they are not retried:** movoto, coldwellbankerhomes,
century21, estately, point2homes, hudhomestore.gov, auction.com,
`hubzu.com/realestate/tn/memphis`, Trulia (ignores price filters), Zillow
(keeps dead listings).

## What the description screen now does

The first inventory had **890 rows with an empty remarks column**. The
assignment screen was reading nothing and passing everything. Two live examples
of what that hid:

- `831 Alice Ave, 38106` — "$1175/month … **NO seller financing, no creative financing, no wholesalers.**"
- `2372 Hubbard Ave, 38108` — "leased at $1,045/month … **No wholesalers, contract assignments**"

Both now come out `assignable=False`. The original lexicon missed
"No assignable offers", the single most common phrasing on Homes.com.

Three levels, not two:

| Level | Meaning | Effect |
|---|---|---|
| hard fail | no assignable offers · no wholesalers · not assignable · end buyer must sign | cannot be assigned — drop |
| restriction | no seller financing · cash only · owner occupants only | assignable in theory, your exit is gone |
| unknown | no description, or under 40 chars | **not** approval |

## Probe: 9 captured rows, screened

Command chain that produced this, reproducible from the repo:

```bash
python3 -m atl_deals ingest --capture "data/raw/*.txt" --out data/inventory_from_public.csv
python3 -m atl_deals screen --config config/buybox.memphis.json \
    --listings data/inventory_from_public.csv --out reports/memphis_public_probe.csv
```

| Address | ZIP | Ask | Band | Assignment |
|---|---|---|---|---|
| 105 S Pkwy E | 38106 | $95,000 | NEGOTIATE | clean |
| 831 Alice Ave | 38106 | $88,500 | PASS | HARD FAIL: no wholesalers |
| 2372 Hubbard Ave | 38108 | $87,500 | PASS | HARD FAIL: no wholesalers |
| 1427 S Willett St | 38106 | $85,000 | NEGOTIATE | clean |
| 1444 Springdale St | 38108 | $55,000 | PASS | clean |
| 778 S Parkway E | 38106 | $50,000 | THIN | clean |
| 1550 Oakwood St | 38108 | $49,900 | PASS | clean |
| 356 Cambridge Ave | 38106 | $6,000 | PASS | LAND (not a house) |
| 120 Dover St | 38106 | $3,800 | PASS | LAND (not a house) |

Bands: NEGOTIATE 2, PASS 6, THIN 1.
2 land parcels flagged NON_SFR, 2 hard-failed, 1 restricted.

The probe is deliberately small — it is the parser proving itself on real page
text, not a market sweep. The captures are partial: `homes_38106` holds 6 of the
153 listings the page reported, so it is never evidence of absence.

## What this changes downstream

1. The 890-row inventory is Realtor-sourced and **under-counts**. It needs
   re-capture from Homes.com + Redfin per ZIP before the worklist is presented
   as the market.
2. The 36 "CONFIRMED_FOR_SALE" TAKEs were confirmed *on Realtor.com only*, with
   no description text. Any of them may carry an assignment ban that the
   Realtor pass could not see. They are unverified for assignability.
3. Land parcels reaching TAKE (1204 Bammel at $3.5k) are now flagged NON_SFR
   rather than silently ranked.
