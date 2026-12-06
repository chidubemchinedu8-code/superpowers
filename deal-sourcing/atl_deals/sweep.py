"""Validate a sourcing sweep file before anyone acts on it.

A lead list is a contract. These checks are the reason this repo exists:
every property gets a verdict, nothing blocked survives, nothing is invented.
"""

from __future__ import annotations

import csv
from collections import Counter
from pathlib import Path

VERDICTS = {"PASS", "REVIEW", "REJECT"}
STATUSES = {"Active", "PENDING", "SOLD", "OFF MARKET", "CLOSED", "UNVERIFIED"}
SCREENS = {"clean", "BLOCKED", "UNKNOWN"}

REQUIRED = [
    "id", "address", "zip", "price", "status_verified",
    "assignment_screen", "verdict", "reason",
]


def load(path: str | Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def validate(rows: list[dict]) -> list[str]:
    """Return a list of violations. Empty list means the sweep is clean."""
    errs: list[str] = []
    if not rows:
        return ["sweep is empty"]

    missing = [c for c in REQUIRED if c not in rows[0]]
    if missing:
        return [f"missing columns: {missing}"]

    width = len(rows[0])
    for r in rows:
        if len(r) != width or None in r:
            errs.append(f"{r.get('id')}: column count mismatch (shifted fields)")

    for r in rows:
        rid = r.get("id", "?")
        if r.get("verdict") not in VERDICTS:
            errs.append(f"{rid}: invalid verdict {r.get('verdict')!r}")
        if r.get("status_verified") not in STATUSES:
            errs.append(f"{rid}: invalid status {r.get('status_verified')!r}")
        if r.get("assignment_screen") not in SCREENS:
            errs.append(f"{rid}: invalid screen {r.get('assignment_screen')!r}")

        # A listing that forbids assignment can never be a candidate.
        if r.get("assignment_screen") == "BLOCKED" and r.get("verdict") != "REJECT":
            errs.append(f"{rid}: assignment-blocked but verdict is {r.get('verdict')}")

        # Dead listings cannot be candidates.
        if r.get("status_verified") in {"SOLD", "CLOSED", "OFF MARKET"} and r.get("verdict") != "REJECT":
            errs.append(f"{rid}: {r.get('status_verified')} but verdict is {r.get('verdict')}")

        # PASS requires a live, clean property that states its rehab budget.
        #
        # This used to demand a priced rehab_total. That was the same mistake the
        # screener made: the tool was inventing a repair cost and then gating on
        # it. Rehab is the operator's number. What the sweep must carry is a
        # budget - the room the deal has before it stops paying - because a PASS
        # row with no budget is a row nobody can act on either way.
        if r.get("verdict") == "PASS":
            if r.get("status_verified") != "Active":
                errs.append(f"{rid}: PASS with status {r.get('status_verified')}")
            if r.get("assignment_screen") != "clean":
                errs.append(f"{rid}: PASS with assignment screen {r.get('assignment_screen')}")
            if not (r.get("rehab_budget") or "").strip():
                errs.append(f"{rid}: PASS without a rehab budget - the tool does not price repairs")

        if not (r.get("reason") or "").strip():
            errs.append(f"{rid}: no verdict reason")

        try:
            price = float(r.get("price") or 0)
        except ValueError:
            errs.append(f"{rid}: price is not numeric")
            continue
        if price < 0:
            errs.append(f"{rid}: negative price")

    dup_ids = [i for i, c in Counter(r.get("id") for r in rows).items() if c > 1]
    if dup_ids:
        errs.append(f"duplicate ids: {dup_ids}")
    dup_addr = [a for a, c in Counter(r.get("address") for r in rows).items() if c > 1]
    if dup_addr:
        errs.append(f"duplicate addresses: {dup_addr}")

    return errs


def summary(rows: list[dict]) -> dict:
    return {
        "total": len(rows),
        "verdicts": dict(Counter(r["verdict"] for r in rows)),
        "blocked": sum(1 for r in rows if r["assignment_screen"] == "BLOCKED"),
        "dead": sum(1 for r in rows if r["status_verified"] in {"SOLD", "CLOSED", "OFF MARKET"}),
        "with_email": sum(1 for r in rows if (r.get("email") or "") not in ("", "UNVERIFIED")),
    }
