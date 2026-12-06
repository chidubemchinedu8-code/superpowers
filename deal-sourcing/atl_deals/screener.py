"""Screener: many listings in, a ranked callable list out.

This is the automated replacement for hand-screening one market at a time.
It takes an inventory CSV and a market config, and emits one row per property
with a tier, a size-adjusted ARV, a repair estimate, both ceilings, the
discount needed, and a band. Nothing is dropped; everything is explained.

Usage:

    python -m atl_deals.screener \\
        --config config/buybox.memphis.json \\
        --listings data/memphis_inventory.csv \\
        --out reports/memphis_screened.csv

Inventory CSV needs: address, zip, ask, sqft. Optional: beds, baths,
year_built, type, remarks, dom, agent, phone, email.
"""

from __future__ import annotations

import argparse
import csv
import json
from dataclasses import asdict
from pathlib import Path

from . import condition, opportunity, remarks
from .dedupe import merge_rows
from .condition import ConditionModel

ROOT = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

def load_config(path: str | Path) -> dict:
    """Read a market config. Fails loudly on the things that silently skew a run."""
    cfg = json.loads(Path(path).read_text(encoding="utf-8"))
    if "arv_bands" not in cfg or not cfg["arv_bands"]:
        raise ValueError(f"{path}: no arv_bands. Without bands every ARV is zero.")
    if "underwriting" not in cfg:
        raise ValueError(f"{path}: no underwriting block.")
    return cfg


def thresholds(cfg: dict) -> dict:
    uw = cfg.get("underwriting", {})
    return {
        "factor": float(uw.get("arv_factor", 0.70)),
        "fee": int(uw.get("wholesale_fee", 10_000)),
        "min_profit": int(uw.get("min_profit_take", 12_000)),
        "max_haircut": float(uw.get("max_haircut_negotiate", 0.25)),
        "watch_haircut": float(uw.get("max_haircut_watch", 0.40)),
        # Renamed: this was max_profit_before_verify, which read as a profit
        # target. It is a data-error tripwire on the rehab budget.
        "max_profit": int(uw.get("ceiling_gate_before_verify",
                                 uw.get("max_profit_before_verify", 75_000))),
        "min_budget": int(uw.get("min_rehab_budget_take", 25_000)),
    }


def band_for(cfg: dict, zipc: str) -> tuple[float, float] | None:
    raw = cfg["arv_bands"].get(zipc)
    if not raw:
        return None
    return float(raw[0]), float(raw[1])


# ---------------------------------------------------------------------------
# Row handling
# ---------------------------------------------------------------------------

def _int(value, default=0) -> int:
    if value in (None, "", "-", "-"):
        return default
    try:
        return int(round(float(str(value).replace("$", "").replace(",", "").strip())))
    except (TypeError, ValueError):
        return default


def screen_row(cfg: dict, row: dict) -> opportunity.Opportunity | None:
    """Screen one inventory row. Returns None only when ungradeable."""
    zipc = str(row.get("zip", "")).strip()
    ask = _int(row.get("ask"))
    sqft = _int(row.get("sqft")) or None
    band = band_for(cfg, zipc)
    if band is None:
        return None
    if ask <= 0:
        return None

    cond: ConditionModel = condition.model(
        band,
        sqft,
        remarks=row.get("remarks"),
        tier=(row.get("tier") or None),
        ask=ask,
    )
    th = thresholds(cfg)
    return opportunity.evaluate(
        address=row.get("address", ""),
        ask=ask,
        cond=cond,
        status=(row.get("status") or opportunity.STATUS_UNKNOWN).strip().lower(),
        status_evidence=(row.get("status_evidence") or "").strip(),
        **th,
    )


def screen(cfg: dict, rows: list[dict]) -> tuple[list[opportunity.Opportunity], list[dict]]:
    """Screen many rows. Returns (ranked opportunities, ungradeable rows)."""
    out: list[opportunity.Opportunity] = []
    skipped: list[dict] = []
    for row in rows:
        opp = screen_row(cfg, row)
        if opp is None:
            skipped.append(row)
        else:
            out.append(opp)
    return opportunity.rank(out), skipped


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------

HEADERS = [
    "band", "assignable", "assign_blockers", "assign_restrictions",
    "fsbo", "price_cut", "listings_for", "notes",
    "status", "status_evidence", "address", "zip", "ask", "sqft", "beds",
    "tier", "tier_reason",
    "arv_low", "arv_high", "rehab_budget", "ceiling_assign", "ceiling_double_close",
    "profit_assign", "profit_double_close", "discount_needed", "exit_mode",
]


def to_rows(opps: list[opportunity.Opportunity], src: dict[str, dict]) -> list[dict]:
    """Flatten to CSV rows, re-joining source fields by address."""
    rows = []
    for o in opps:
        s = src.get(o.address, {})
        a = remarks.screen_remarks(s.get("remarks", ""))
        rows.append({
            "band": o.band,
            "assignable": a["assignable"],
            "assign_blockers": "|".join(a["blockers"]),
            "assign_restrictions": "|".join(a["restrictions"]),
            "fsbo": s.get("fsbo", ""),
            "price_cut": s.get("price_cut", ""),
            "listings_for": s.get("listings_for", ""),
            "notes": s.get("notes", ""),
            "status": o.status,
            "status_evidence": o.status_evidence,
            "address": o.address,
            "zip": s.get("zip", ""),
            "ask": o.ask,
            "sqft": o.cond.sqft or "",
            "beds": s.get("beds", ""),
            "tier": o.cond.tier,
            "tier_reason": o.cond.tier_reason,
            "arv_low": o.cond.arv_low,
            "arv_high": o.cond.arv_high,
            "rehab_budget": o.rehab_budget,
            "ceiling_assign": o.ceiling_assign,
            "ceiling_double_close": o.ceiling_double_close,
            "profit_assign": o.profit_assign,
            "profit_double_close": o.profit_double_close,
            "discount_needed": o.discount_needed,
            "exit_mode": o.exit_mode,
        })
    return rows


def write_csv(path: str | Path, rows: list[dict]) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=HEADERS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Screen a market's inventory into a ranked list.")
    ap.add_argument("--config", required=True)
    ap.add_argument("--listings", required=True)
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)

    cfg = load_config(args.config)
    with Path(args.listings).open(newline="", encoding="utf-8") as fh:
        raw = list(csv.DictReader(fh))

    # Collapse duplicate rows BEFORE screening. Screening the same property
    # twice double-counts it and can report two different profits for one house.
    rows = merge_rows(raw)
    dupes = len(raw) - len(rows)

    opps, skipped = screen(cfg, rows)
    src = {r.get("address", ""): r for r in rows}

    print(f"market: {cfg.get('market')}")
    print(f"read {len(raw)} rows, {dupes} duplicate rows merged, {len(rows)} properties")
    print(f"graded {len(opps)}, ungradeable {len(skipped)}")
    counts: dict[str, int] = {}
    for o in opps:
        counts[o.band] = counts.get(o.band, 0) + 1
    for b in (opportunity.BAND_TAKE, opportunity.BAND_THIN,
              opportunity.BAND_NEGOTIATE, opportunity.BAND_VERIFY,
              opportunity.BAND_WATCH, opportunity.BAND_PASS):
        print(f"  {b:10} {counts.get(b, 0)}")

    if args.out:
        write_csv(args.out, to_rows(opps, src))
        print(f"wrote {args.out}")
    else:
        for o in opps[:25]:
            print(f"  {o.band:10} {o.explain()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
