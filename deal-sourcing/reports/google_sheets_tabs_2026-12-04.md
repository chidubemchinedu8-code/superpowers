# Google Sheets upload — 2026-12-04

Spreadsheet: **Cuyahoga Lead List - Cleveland OH (RealVenture buy box)**
`https://docs.google.com/spreadsheets/d/1Hsqo4SvnfyTXfFCLndN2BqFJsFGXqoDooUKz7aUs6S4/edit`

Three tabs were added for the Cleveland sweep. The existing sweep tab
(`CLEVELAND SWEEP 2026-12-04`) and every other pre-existing tab were left alone.

| Tab | sheetId | Layout | Source |
|---|---|---|---|
| `SEND LIST 2026-12-04` | 543394465 | title r1 · note r2 (merged A2:N2) · header r3 · data r4–r19 | `reports/send_list_2026-12-04.md` |
| `BREAK-EVEN ARV` | 1496217194 | title r1 · note r2 · header r3 · data r4–r19 | `reports/breakeven_arv_2026-12-04.md` |
| `PARKED - DO NOT SEND` | 1696354862 | title r1 · note r2 · header r3 · data r4–r14 | `data/agents/sheet_blocked_rows.json` |

## Send list columns (A–N)

Rank · Address · ZIP · Ask · Bd/Ba · Sqft · $/sqft · Listing agent · Brokerage ·
Phone · Email · BAR @ $15k repairs · Status · Why this rank

16 rows. Rank order is the ranking in the markdown, not a re-sort.

## Break-even columns (A–H)

Property · Ask · Sqft · $/sqft · BAR @ $0 repairs · BAR @ $15k · BAR @ $30k · BAR @ $45k

Formula: `(ask + repairs + 15,000) / 0.67`. Four repair budgets so the walk
produces a number instead of a guess.

## Rounding convention

The sheet carries **exact** bars (e.g. 3619 E 76th = **$147,761**). The markdown
carries the same numbers rounded to the nearest $100 ($147,800). Only the
markdown is rounded; the sheet is the precise copy.

## Verification performed

Both tabs were read back cell-for-cell and diffed against the payload built in
Python from `reports/cleveland_rows_rebuilt_2026-12-04.csv`:

- 16 rows in both, addresses in the same order as the ranking
- every Ask matches the CSV `price` column
- every BAR recomputes from `(ask + 15,000 + 15,000) / 0.67` within $1
- every row has an `@` in the Email column
- no property on the send list appears in the 11-name blocked set
- parked tab holds exactly the 11 blocked rows (1 demolished, 1 short sale,
  9 banned-assignment), set-equal to `sheet_blocked_rows.json`

Four cell-level defects were caught by that read-back and fixed before the final
pass (wrong brokerage string on 3408 Paris, truncated `4/?` on 3305 W 33rd,
placeholder agent/phone text on 3749 E 69th, and a header write that had landed
on row 3 and eaten rank 1). The final diff against the payload is zero cells.
