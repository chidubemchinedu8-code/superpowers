# Runbook: from a fresh clone to a working pipeline

## 1. Prove it runs (2 minutes, no credentials)

```bash
cd deal-sourcing
python3 -m atl_deals sample        # seed: 121 listings, 225 sold comps
python3 -m atl_deals run
python3 -m unittest discover tests  # 37 tests
```

You should see `8 pass, 83 review, 24 reject` and a top deal of
`4216 Jonesboro Ct, Clarkston` at **+30% spread, grade A**.

If the pass count is zero, check that `data/comps.sample.csv` exists and that
`RESO_*` is not set in your shell.

## 2. Point it at real listings

### MLS / RESO Web API

```bash
export RESO_BASE_URL="https://api.mlsgrid.com/v2/Property"
export RESO_API_KEY="<your key>"
export RESO_FILTER="StandardStatus eq 'Active'"
python3 -m atl_deals run --reso
```

Your vendor may want a subscription key instead of a bearer token:

```bash
export RESO_AUTH_HEADER="Ocp-Apim-Subscription-Key"
python3 -m atl_deals run --reso
```

If the feed paginates, the adapter follows `@odata.nextLink` up to 50 pages.
Raise `RESO_TOP`/`max_pages` in `atl_deals/reso.py` for larger pulls.

### CSV export

```bash
python3 -m atl_deals run --csv ~/Downloads/my-export.csv
```

Headers are matched fuzzily. If a column is not recognized, add its name to the
right tuple in `atl_deals/ingest.py` (`ALIASES`) and it will map from then on.

### Sold comps

Replace `data/comps.sample.csv` with a real sold export. Required columns:
sold price, sold date. Strongly recommended: address, lat/lon, sqft, beds,
baths, type, subdivision/building. Accepted header names are in
`atl_deals/ingest.py` (`read_comps`).

## 3. Tune the box

Edit `config/buybox.atlanta.json`. Every field is used; nothing is decorative.
Rebuild the Seed and rerun. The Buy Box tab is generated from this file, so a
stale sheet is obvious.

## 4. Publish the sheet

```bash
python3 -m atl_deals payload Deals --limit 25 | pbcopy     # macOS
```

Paste the JSON into the Sheets connector `update_values` call with range
`Deals!A1`. Same for `Review`, `"Buy Box"`, `Run Log`. Or drive it from an agent
that has the Sheets connector — `plugin/commands/source-deals.md` is the prompt.

## 5. Work the list

Open **Deals**. Call top-down. For each call you already have: the motivating
remark, the price cut, the days on market, the comp count behind the ARV, the
MAO, and whether the contact is `cold` or consented.

Log every outcome. If you change an ARV by hand after inspecting a comp, note it
in the `Why Flagged` column so the next run's history is readable.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| 0 comps everywhere | coordinates or dates not parsing | run `python3 -m unittest tests.test_pipeline.NormalizationTests` |
| everything rejected on year built | feed sends year as string with junk | check `year_built` in a raw row; `parse_int` takes the first number |
| deals look too good | repairs band too light for the stock | raise `repair_psf.heavy` in the config |
| sheet has stale rows | previous run had more deals | `batch_clear_values` the tab before republishing |
| `RESO_BASE_URL not set` | fixture/csv flag missing | pass `--csv` or `--fixture`, or export the env vars |
