"""Command line entry point.

    python -m atl_deals sample                 # regenerate the realistic seed
    python -m atl_deals run --csv data/listings.sample.csv
    python -m atl_deals run --fixture data/reso_property.sample.json
    python -m atl_deals payload Deals --limit 25 --cols 18
    python -m atl_deals calibrate              # re-score against real closed deals
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import calibration, exit_test as exit_mod, ingest, reso, sheet
from .pipeline import load_config, run

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = ROOT / "out"


def _load_listings(args) -> list:
    if args.fixture:
        return reso.load_fixture(args.fixture)
    if args.reso:
        return reso.fetch_listings()
    return ingest.read_listings(Path(args.csv).read_text(encoding="utf-8"), source=args.source)


def cmd_run(args) -> int:
    cfg_path = args.config or str(ROOT / "config" / "buybox.atlanta.json")
    cfg = load_config(cfg_path)
    listings = _load_listings(args)
    comps_path = args.comps or str(DATA / "comps.sample.csv")
    comps = ingest.read_comps(Path(comps_path).read_text(encoding="utf-8"))

    dnc = Path(args.dnc) if args.dnc else DATA / "dnc.csv"
    consent = Path(args.consent) if args.consent else DATA / "consent.csv"

    result = run(
        listings,
        comps,
        cfg,
        config_path=cfg_path,
        dnc_path=dnc,
        consent_path=consent,
    )
    tabs = sheet.build_tabs(result, cfg)
    written = sheet.write_csvs(tabs, OUT)
    (OUT / "run.json").write_text(json.dumps(tabs), encoding="utf-8")

    print(sheet.print_summary(result))
    print("Wrote:", ", ".join(p.name for p in written))
    if args.verbose:
        for deal in result.passed:
            print(f"\n{deal.listing.address}")
            for rule in deal.rules:
                print("   ", rule)
    return 0


def cmd_payload(args) -> int:
    payload_path = OUT / "run.json"
    if not payload_path.exists():
        print("No run found. Run `python -m atl_deals run` first.", file=sys.stderr)
        return 2
    tabs = json.loads(payload_path.read_text(encoding="utf-8"))
    if args.name not in tabs:
        print(f"Unknown tab {args.name}. Available: {', '.join(tabs)}", file=sys.stderr)
        return 2
    rows = tabs[args.name]
    if args.start <= 1:
        header, body = rows[:1], rows[1:]
    else:
        header, body = [], rows[args.start - 1 :]
    body = body[: args.limit] if args.limit else body
    if args.cols:
        header = [r[: args.cols] for r in header]
        body = [r[: args.cols] for r in body]
    values = header + body
    print(json.dumps(values, separators=(",", ":")))
    return 0


def cmd_sample(args) -> int:
    from .sample import write_seed

    write_seed(DATA)
    print(f"Seed written to {DATA}")
    return 0


def cmd_calibrate(args) -> int:
    """Re-score the engine against deals that actually closed."""
    cfg_path = args.config or str(ROOT / "config" / "buybox.atlanta.json")
    cfg = load_config(cfg_path)
    uw = cfg.get("underwriting", {})
    offer = uw.get("offer", {})
    results = calibration.run(
        Path(args.file) if args.file else None,
        arv_factor=float(uw.get("arv_factor", 0.70)),
        fee=int(uw.get("wholesale_fee", 10_000)),
        open_pct=float(offer.get("open_pct_of_asking", 0.65)),
    )
    print(calibration.format_table(results))
    if args.json:
        import json as _json

        print(
            _json.dumps(
                [
                    {
                        "deal_id": r.deal.deal_id,
                        "asking": r.deal.asking,
                        "contracted": r.deal.contracted,
                        "mao": r.mao,
                        "open_offer": r.open_offer,
                        "closed_below_mao": r.closed_below_mao,
                        "anchor_below_close": r.open_below_close,
                        "lift_needed": round(r.open_to_close_lift, 4),
                    }
                    for r in results
                ],
                indent=1,
            )
        )
    return 0 if all(r.closed_below_mao for r in results) else 1


def cmd_exit(args) -> int:
    """Test whether a funded buyer exists at your intended assignment price."""
    cfg = load_config(args.config or str(ROOT / "config" / "buybox.atlanta.json"))
    r = exit_mod.test_exit(
        arv=args.arv,
        contract_price=args.contract,
        repairs=args.repairs,
        cfg=cfg,
        assignment_price=args.sell,
        fee=args.fee,
    )
    print(f"ARV                    {args.arv:>10,}")
    print(f"buyer ceiling (70%)    {r.buyer_ceiling:>10,}")
    print(f"assignment price       {args.sell or args.contract + args.fee:>10,}")
    print(f"repairs                {args.repairs:>10,}")
    print(f"buyer all-in           {r.buyer_all_in:>10,}")
    print(f"BUYER SPREAD           {r.buyer_spread:>10,}   (min {r.min_buyer_spread:,})")
    print(f"max assignment price   {r.max_assignment:>10,}")
    print(f"max fee at contract    {r.max_fee_at_contract:>10,}   (min {r.min_assignment_fee:,})")
    print(f"max contract for $10k  "
          f"{exit_mod.max_contract_for(args.arv, args.repairs, cfg):>10,}")
    print()
    print("VERDICT:", "WORKABLE" if r.workable else "NO BUYER SPREAD")
    if not r.workable:
        print("  " + r.reason)
    return 0 if r.workable else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="atl_deals", description="Atlanta wholesale deal sourcing")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_run = sub.add_parser("run", help="score listings and write Sheet payload")
    src = p_run.add_mutually_exclusive_group(required=False)
    src.add_argument("--csv", default=str(DATA / "listings.sample.csv"))
    src.add_argument("--fixture", help="saved RESO OData JSON payload")
    src.add_argument("--reso", action="store_true", help="hit RESO_BASE_URL live")
    p_run.add_argument("--source", default="csv")
    p_run.add_argument("--comps", default=None)
    p_run.add_argument("--config", default=None)
    p_run.add_argument("--dnc", default=None)
    p_run.add_argument("--consent", default=None)
    p_run.add_argument("--verbose", action="store_true")
    p_run.set_defaults(func=cmd_run)

    p_payload = sub.add_parser("payload", help="print connector-ready JSON for one tab")
    p_payload.add_argument("name")
    p_payload.add_argument("--limit", type=int, default=25)
    p_payload.add_argument("--start", type=int, default=1, help="first data row (1-based)")
    p_payload.add_argument("--cols", type=int, default=0)
    p_payload.set_defaults(func=cmd_payload)

    p_cal = sub.add_parser(
        "calibrate", help="score the engine against deals that actually closed"
    )
    p_cal.add_argument("--file", default=None, help="alternate deals_actual.csv")
    p_cal.add_argument("--config", default=None)
    p_cal.add_argument("--json", action="store_true", help="also emit JSON")
    p_cal.set_defaults(func=cmd_calibrate)

    p_exit = sub.add_parser(
        "exit", help="test whether a funded buyer exists at your assignment price"
    )
    p_exit.add_argument("--arv", type=int, required=True)
    p_exit.add_argument("--contract", type=int, required=True, help="your contract price")
    p_exit.add_argument("--repairs", type=int, required=True, help="your repair estimate")
    p_exit.add_argument("--sell", type=int, default=None, help="assignment price to buyer")
    p_exit.add_argument("--fee", type=int, default=10_000)
    p_exit.add_argument("--config", default=None)
    p_exit.set_defaults(func=cmd_exit)

    p_sample = sub.add_parser("sample", help="write the seed dataset")
    p_sample.set_defaults(func=cmd_sample)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
