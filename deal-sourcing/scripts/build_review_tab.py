#!/usr/bin/env python3
"""Build the `REVIEW - 45 LIVE` sheet payload from the audited 52-row export.

Source of truth: reports/review45_payload.json (generated 2026-12-04 from
/tmp/export52.json minus the 7 dead rows, joined to the contact inventory).

The 7 removed rows and why:
  2027 Bader Ave SW   SOLD 2026-09-22 $78,000   (was rank #1)
  1090 Ira St SW      SOLD 2026-08-06 $111,500
  1241 Lyle Ave       SOLD 2026-10-02 $115,000  (21% below ask)
  1057 Washington Ave SOLD 2026-11-02 $105,000  (22% below ask)
  3200 Magnolia St    status disputed, agent page says Sold $45,000
  120 Camelot Dr      PENDING (MLS 7841190)
  1660 Stanton #5G    complex rebuilt UNPERMITTED after 2023 demolition

Rank bands:  A = ceiling high >= $75,000
             B = ceiling high >= $40,000
             C = ceiling high  > 0
             D = pass (none survive in this file)
"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COLS = 19  # ARV LOW / ARV HIGH added 2026-12-04 at G/H
PAYLOAD = ROOT / "reports" / "review45_payload.json"

def load():
    rows = json.loads(PAYLOAD.read_text())
    header, data = rows[0], rows[1:]
    assert len(header) == COLS, f"header is {len(header)} cols, expected {COLS}"
    assert len(data) == 45, f"{len(data)} data rows, expected 45"
    for i, r in enumerate(data, start=2):
        assert len(r) == COLS, f"row {i} has {len(r)} cols"
    return header, data

def bands(data):
    from collections import Counter
    return Counter(r[10] for r in data), Counter(r[11] for r in data)

if __name__ == "__main__":
    header, data = load()
    b, c = bands(data)
    print(f"{len(data)} rows x {len(header)} cols - OK")
    print("bands:", dict(b))
    print("contacts:", dict(c))
    if "--json" in sys.argv:
        print(json.dumps([header] + data))
