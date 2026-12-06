# ATL Wholesale Deal Sourcing

An on-market deal sourcing engine for Atlanta wholesale: it ingests listings from
an MLS/RESO feed or a CSV export, scores how motivated each seller is, prices the
ARV from nearby sold comps, applies the IBUYHOMES acquisition criteria rule by
rule, underwrites a max allowable offer, checks contact compliance, and publishes
a ranked pipeline to Google Sheets.

Zero dependencies. Python 3.11+, stdlib only.

```
sources → normalize → distress → ARV → buy box → underwrite → compliance → rank → Sheet/CSV
```

## Quickstart

```bash
cd deal-sourcing
python3 -m atl_deals sample      # write the 121-listing Atlanta seed + 225 sold comps
python3 -m atl_deals run         # score, underwrite, write out/*.csv + out/run.json
python3 -m unittest discover tests
```

`run` prints the top deals and writes:

| File | Contents |
|---|---|
| `out/deals.csv` | deals that pass the box **and** have a spread |
| `out/review.csv` | everything a human needs to decide on |
| `out/rejected.csv` | failed, each with the exact rule it broke |
| `out/comps.csv` | every comp behind every ARV |
| `out/buy_box.csv` | the criteria that produced this run |
| `out/run_log.csv` | counts and method |
| `out/run.json` | the same tabs as connector-ready JSON |

## Live data

The engine reads whatever you are licensed to read. It does not scrape portals.

```bash
export RESO_BASE_URL="https://api.mlsgrid.com/v2/Property"
export RESO_API_KEY="..."                 # sent as Authorization: Bearer
export RESO_FILTER="StandardStatus eq 'Active' and StandardStatus ne 'Closed'"
python3 -m atl_deals run --reso
```

Your RESO endpoint may want a subscription key instead of a bearer token:

```bash
export RESO_AUTH_HEADER="Ocp-Apim-Subscription-Key"
export RESO_API_KEY="..."
```

**Fixture mode** (offline, and how the tests prove the adapter works):

```bash
python3 -m atl_deals run --fixture data/reso_property.sample.json
```

**CSV mode** accepts RESO-flat exports, portal exports, and our own column
names. Headers are matched fuzzily (`ListPrice`, `list_price`, `Price`,
`ListingPrice` all land in the same field), so a portal download usually works
as-is:

```bash
python3 -m atl_deals run --csv ~/Downloads/export.csv
```

To add a feed, write one adapter that returns `Listing` objects and pass them to
`pipeline.run()`. See `atl_deals/reso.py` for the smallest possible example.

### Coverage, honestly

"Every niche syndication" is a licensing question, not a coding question. Any
feed you can lawfully read can be added as an adapter in an afternoon. What this
tool won't do is bypass a portal's terms to harvest contact data — that is how
wholesalers get their numbers shut off and their deals unwound. Build the feed
list from sources you're authorized for: your MLS, IDX/BROKER reciprocity,
`RESO Web API`, and FSBO feeds that publish seller contact by design.

## The buy box (from your acquisition criteria)

| Criterion | Rule |
|---|---|
| Bedrooms | 3+ standard. 2-bed only with ARV ≥ $85k, ≥ 900 sqft, and 3+ two-bed comps within 1 mile. No 1-bed, ever. |
| Property type | No manufactured, modular, or mobile. Condo/townhome only with recent direct in-complex comps. |
| Size | Max 4,000 sqft |
| ARV | $75,000 – $500,000 |
| Year built | 1950+; older goes to **Review** for case-by-case approval |
| Contact | Must have an agent or seller phone/email in the feed |
| Comps | **Flexible by neighbourhood.** 5 qualifying comps in a liquid market; 3 where the market is thin. One comp is a guess, two is a look — neither is a deal. |

Change any of it in `config/buybox.atlanta.json`. The Buy Box tab in the Sheet is
generated from that file, so the sheet always shows the rules that produced it.

## Underwriting

> Thresholds live in `config/buybox.atlanta.json` and are reconciled in
> **`STANDARDS.md`**. If prose and config disagree, config wins.


```
MAO       = 0.70 × ARV − $10,000 wholesale fee
open offer = 65% of asking price, then negotiate upward
spread    = MAO − asking
grade      A ≥ 15% spread · B ≥ 8% · C ≥ 0% · D < 0%
```

**Repair cost is not modelled.** That is the operator's job: you inspect the
property, set the repair figure, and decide what to offer the seller. A modelled
repair number here would either replace your judgement or quietly contradict it.

**The 65% open is the lowball anchor, not permission to pay above the ceiling.**
You open low and negotiate. If 65% of asking is *already* above MAO, the house is
priced too high and the grade says so.

A property that meets the buy box but grades **D** does not land in Deals. It is
a "look closer", not a deal you can take to a buyer. Those rules are the
difference between a list of cheap houses and a list of deals.

## ARV method

Weighted median of sold comps' $/sqft × subject sqft.

Comps must be: sold in the last 12 months (sales inside 6 months get priority
weight), same property type family, within 1.5 miles (1.0 mi priority), ±20%
sqft, ±1 bed. Subject-matching beats recency: for a 2/1 subject, 2/1 comps
control and larger 3-bed sales are context only. Condos and townhomes only count comps inside the
same building or complex. Weights favor close, recent, similarly sized sales;
a median keeps one gutted or renovated outlier from moving the number.

**How many comps you need depends on the neighbourhood.** The standard flexes:

- **Thin market** (fewer than 8 sold comps in radius): **3** qualifying comps is enough.
- **Liquid market** (8+ sold comps in radius): **5**, because there you can and should do better.

`high` needs 5+ comps with ≤15% price dispersion. `medium` needs the market's
minimum (3 or 5) with ≤30% dispersion. `low` otherwise, and low goes to Review,
never to Deals. The `ARV Method` column always states which standard applied and
why, so a 3-comp ARV in a deep market is visible as such.

Tune it in `config/buybox.atlanta.json` under `liquidity`. Force a market onto one
standard with `thin_markets` / `liquid_markets` when the automatic count is wrong.

## Distress scoring

0–100, and every point is traceable in the sheet's `Why Flagged` column:

- Probate, estate, short sale, pre-foreclosure, fire/water damage, foundation,
  gutted, as-is, cash-only, motivated, must-sell language in the remarks
- Price cuts (4/7/10 points by size)
- Days on market (30/60/90/120 day bands)
- Expired / withdrawn / back-on-market status
- Negative signals (turnkey, new construction, fully renovated) subtract points

## Contact compliance

Two lists gate every contact before it can be marked actionable:

- `data/dnc.csv` — phones/emails that must never be contacted
- `data/consent.csv` — `phone_or_email,status,date,note` with `opt_in`,
  `opt_out`, or `existing_relationship`

A blocked contact forces the deal to Rejected with the reason stated. A contact
with no ledger entry is labeled `cold` so you know to scrub it against your
calling platform before dialing. Copy `data/dnc.sample.csv` and
`data/consent.sample.csv` to drop the `.sample`.

## Publishing to Google Sheets

```bash
python3 -m atl_deals payload Deals --limit 25 --cols 18      # rows for a tab
python3 -m atl_deals payload Review --limit 25               # review queue
python3 -m atl_deals payload "Buy Box"                       # criteria
```

`payload` prints compact JSON that goes straight into the Sheets connector's
`update_values` call. Tabs are capped so the sheet stays usable: Deals (all
passing), Review (top 25 of 74 in the sample run), Rejected (all), Comps (comps
behind the Deals tab only), Buy Box, Run Log. Full lists stay in `out/*.csv`.

## Interpreting the sample run

```
Evaluated 115 listings against 225 sold comps -> 17 pass, 74 review, 24 reject
```

- **115, not 121** — six FSBO records were the same house as an MLS record and
  were collapsed, keeping the copy with a reachable contact.
- **17 deals** because MAO no longer deducts a modelled repair figure. These are
  *screening* passes: the asking price clears 70% of ARV minus the fee. Your
  inspection and repair budget are what turn one into an offer — expect several
  of these 17 to die there. That is the model working, not failing.
- **74 in review** is where the real work is: thin comps, pre-1950 builds, condo
  complexes without direct comps, and the grade-D "meets the box, no spread" set.

The top of the list on this run: `4216 Jonesboro Ct, Clarkston` — 3bd/2ba, 1,781
sqft, listed $115k, ARV $355k from three comps, MAO $238.5k, open $74.8k, **+107% spread, grade
A, distress 100 (probate + as-is + 171 DOM + 13.5% price cut)**. That is the shape
of a deal you want to see on top.

## Calibration — proving the model still works

```
python3 -m atl_deals calibrate
```

Scores the engine against deals you actually contracted
(`data/calibration/deals_actual.csv`). It prints asking, real contract price,
MAO, the 65% anchor, and how much lift was needed — then exits non-zero if any
real deal stops clearing MAO.

Current result: **3 of 3 real deals closed at or below MAO**, and the 65% anchor
sat below the real price on all three, needing an average 27% lift.

**Append every new contract to that CSV.** That file, not this README, is what
keeps the model honest. See `STANDARDS.md` §4 for the open questions
(close date, assignment fee, actual repairs, actual resale) still needed.

## Layout

```
atl_deals/
  core.py        normalized Listing/Comp/Deal dataclasses, parsing helpers
  ingest.py      CSV ingestion with header aliasing
  reso.py        RESO Web API (OData) adapter + fixture loader
  distress.py    motivation scoring
  comps.py       comp selection + ARV estimation
  buybox.py      rule engine + underwriting
  compliance.py  DNC + consent gate
  pipeline.py    orchestration, dedupe, ranking
  sheet.py       Sheet/CSV payloads
  cli.py         run / payload / sample
  sample.py      realistic Atlanta seed (synthetic, fiction-safe numbers)
config/          buy box + underwriting config
data/            seed data, DNC, consent ledger
out/             run outputs (gitignored)
tests/           unit + end-to-end tests
plugin/          Superpowers-style skill + command wrapper
```

## Disclaimer

Estimates only. ARV, repairs, and MAO are models, not appraisals. Verify every
comp, walk every property, and confirm every contact's consent status before you
make an offer or place a call. Nothing here is legal, tax, or investment advice.
