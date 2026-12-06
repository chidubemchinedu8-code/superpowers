#!/usr/bin/env python3
"""Rebuild the REVIEW - 45 LIVE rows from review45_payload.json.

Why this exists
---------------
The sheet's column A ("#") is NOT the sheet row number. Real-estate rows were
screened on the way in, so the numbers run 2, 3, 5, 6, 7 ... with gaps at 4, 11,
16, 31, 34, 49. The mapping that actually holds is:

    sheet_row = payload_index + 1        (index 0 is the header)

Addressing cells by the "#" value therefore lands on the wrong house. That is how
a correction meant for 2661 Baker Ridge ("#23") got written onto 194 Carver, and a
price cut meant for 1314 Camelot ("#8") got written onto 1895 Maywood.

Rule: never address a row by "#". Address it by address, or rebuild the block.

Ceilings are always derived from the row's own ARV band and ask:

    ceil = arv * 0.70 - 10_000 - ask

so a price edit can never leave a stale ceiling behind it.
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
PAYLOAD = HERE / "review45_payload.json"

COLS = list("ABCDEFGHIJKLMNOPQ")
FIRST_ROW = 2      # data starts at sheet row 2
LAST_ROW = 46      # last main-list row; 45 rows, blank row 47, append block 49+


def money(x: int) -> str:
    return f"${x:,.0f}" if x >= 0 else f"-${abs(x):,.0f}"


def num(s) -> float:
    return float(str(s).replace("$", "").replace(",", ""))


def _unused_ceiling(arv, ask):
    lo = round(num(arv) * 0.70 - 10_000 - num(ask))
    hi = None
    return lo, hi


def build():
    data = json.loads(PAYLOAD.read_text())
    header, rows = data[0], data[1:]
    if header[0] != "#":
        sys.exit("payload header changed - refusing to guess")

    out = []
    for r in rows:
        r = list(r[:17])
        r[8] = money(round(num(r[6]) * 0.70 - 10_000 - num(r[4])))
        r[9] = money(round(num(r[7]) * 0.70 - 10_000 - num(r[4])))
        out.append(r)

    assert len(out) == LAST_ROW - FIRST_ROW + 1, (
        f"expected {LAST_ROW - FIRST_ROW + 1} rows, got {len(out)}"
    )
    for row in out:
        assert len(row) == 17, f"row {row[1]} has {len(row)} cols, need 17"
    return out


if __name__ == "__main__":
    rows = build()
    print(f"{len(rows)} rows -> A{FIRST_ROW}:Q{LAST_ROW}")
    print(json.dumps(rows))

# ---------------------------------------------------------------------------
# Two more traps, both of which cost real rework on 2026-12-04:
#
# 1. The append block is NOT contiguous with the main list. The main list ends
#    at sheet row 46, row 47 is blank, row 48 is a banner, row 49 is a SECOND
#    header, and the appended rows start at row 50. Counting rows by hand
#    across that gap is how the price cuts for 1049 Smith and 619 Camelot
#    landed on the wrong lines. Address the block as one range or not at all.
#
# 2. Ceilings in the append block were computed at a different time from the
#    asks and silently drifted - 5308 Joan of Arc was showing a ceiling about
#    $16,000 too generous. ALWAYS derive the ceiling in the same pass that sets
#    the ask. Never hand-copy a ceiling between edits.
#
# Verifying by eye does not catch either one. Verify by reading the cells back
# and diffing address/ask/ceiling against the payload.
