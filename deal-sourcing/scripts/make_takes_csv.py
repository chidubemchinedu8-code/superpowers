#!/usr/bin/env python3
"""Project the TAKE band of a probe CSV into the 10-column takes file used for the Sheets tab.

    python3 scripts/make_takes_csv.py --probe reports/memphis_public_probe.csv \
        --out reports/memphis_takes_for_sheets.csv

Row order follows the probe. Running it on the published probe reproduces the
published takes file byte for byte; running it on the corrected probe produces
the corrected takes that belong on the second tab.
"""
import argparse
import csv

COLS = ["address", "zip", "ask", "sqft", "beds", "rehab_budget", "fsbo", "price_cut",
        "assignable", "listings_for"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--probe", required=True, help="probe CSV written by `python3 -m atl_deals screen`")
    ap.add_argument("--out", required=True, help="takes CSV to write")
    a = ap.parse_args()

    with open(a.probe, newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["band"] == "TAKE"]

    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)

    print(f"{len(rows)} TAKE rows -> {a.out}")


if __name__ == "__main__":
    main()
