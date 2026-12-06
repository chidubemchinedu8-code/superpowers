"""Sheet/CSV export.

Produces a workbook description (tab -> header + rows) that the CLI writes as
CSVs and the Google Sheets publisher pushes through the connector.

Columns are chosen for how the work actually happens: address and contact on the
left (you dial from there), money in the middle, audit trail on the right.
"""

from __future__ import annotations

import csv
import io
from pathlib import Path

from .core import Deal
from .pipeline import RunResult

DEAL_COLUMNS = [
    "Rank",
    "Status",
    "Grade",
    "Score",
    "Address",
    "City",
    "ZIP",
    "Type",
    "Beds",
    "Baths",
    "Sqft",
    "Year Built",
    "List Price",
    "Orig Price",
    "Cut %",
    "DOM",
    "ARV",
    "ARV $/sqft",
    "Comps",
    "ARV Confidence",
    "Max Offer (MAO)",
    "Open Offer (65%)",
    "Offer % of Ask",
    "Spread $",
    "Spread %",
    "Distress",
    "Distress Band",
    "Contact Name",
    "Phone",
    "Email",
    "Consent",
    "Contact Source",
    "Listing URL",
    "Source",
    "Listing ID",
    "Why Flagged",
    "ARV Method",
]

# The Sheet is a working surface, not an archive: publishing 85 review rows and
# 220 comps makes it unusable. These caps keep every tab scannable; the CSVs in
# out/ keep the complete run.
PUBLISH_REVIEW_LIMIT = 25
PUBLISH_COMP_LIMIT = 80

COMP_COLUMNS = [
    "Subject Address",
    "Subject Listing ID",
    "Comp Address",
    "Sold Price",
    "Sold Date",
    "Sqft",
    "$/sqft",
    "Beds",
    "Baths",
    "Distance mi",
    "Source",
]


def _money(v) -> str:
    if not isinstance(v, int):
        return ""
    return f"-${abs(v):,}" if v < 0 else f"${v:,}"


def _num(v, digits: int = 0) -> str:
    if v is None:
        return ""
    return f"{v:,.{digits}f}"


def _deal_row(deal: Deal, rank: int) -> list[str]:
    l = deal.listing
    uw = deal.underwriting
    c = deal.comps
    check = l.flags.get("compliance")
    contact = l.best_contact()
    ppsf = ""
    if c.arv and l.sqft:
        ppsf = f"{c.arv / l.sqft:,.0f}"
    return [
        str(rank),
        deal.status,
        uw.grade if uw else "",
        f"{deal.score:.1f}",
        l.address,
        l.city,
        l.zip,
        l.property_type,
        _num(l.beds),
        _num(l.baths, 1),
        _num(l.sqft),
        _num(l.year_built),
        _money(l.list_price),
        _money(l.original_price),
        f"{l.price_cut_pct:.1%}" if l.has_price_cut else "",
        _num(l.dom_calc),
        _money(c.arv),
        ppsf,
        str(len(c.comps_used)),
        c.confidence,
        _money(uw.max_offer) if uw else "",
        _money(uw.open_offer) if uw else "",
        f"{uw.offer_pct_of_asking:.0%}" if uw else "",
        _money(uw.spread) if uw else "",
        f"{uw.spread_pct:.1%}" if uw else "",
        str(deal.distress_score),
        _band(deal.distress_score),
        contact.name,
        contact.phone,
        contact.email,
        check.consent if check else "",
        check.channel if check else "",
        f"https://www.google.com/search?q={l.address.replace(' ', '+')}+{l.city}+{l.zip}",
        l.source,
        l.source_id,
        "; ".join(deal.reasons) if deal.reasons else "buy box met",
        c.method,
    ]


def _band(score: int) -> str:
    if score >= 60:
        return "HOT"
    if score >= 35:
        return "WARM"
    if score >= 15:
        return "COOL"
    return "COLD"


def build_tabs(result: RunResult, cfg: dict) -> dict[str, list[list[str]]]:
    passed = result.passed
    review = result.review
    rejected = result.failed

    tabs: dict[str, list[list[str]]] = {}
    # Deals is what you work. Review is what a human has to decide. Rejected
    # keeps the audit trail so nothing disappears without a stated reason.
    tabs["Deals"] = [DEAL_COLUMNS] + [
        _deal_row(d, i + 1) for i, d in enumerate(passed)
    ]
    published_review = review[:PUBLISH_REVIEW_LIMIT]
    tabs["Review"] = [DEAL_COLUMNS] + [
        _deal_row(d, i + 1) for i, d in enumerate(published_review)
    ]
    tabs["Rejected"] = [DEAL_COLUMNS] + [
        _deal_row(d, i + 1) for i, d in enumerate(rejected)
    ]

    comp_rows: list[list[str]] = [COMP_COLUMNS]
    for deal in passed:
        for comp, dist in deal.comps.comps_used:
            comp_rows.append(
                [
                    deal.listing.address,
                    deal.listing.source_id,
                    comp.address,
                    _money(comp.sold_price),
                    comp.sold_date.isoformat() if comp.sold_date else "",
                    _num(comp.sqft),
                    f"{comp.ppsf:,.0f}" if comp.ppsf else "",
                    _num(comp.beds),
                    _num(comp.baths, 1),
                    f"{dist:.2f}",
                    comp.source_id,
                ]
            )
    tabs["Comps"] = comp_rows[: PUBLISH_COMP_LIMIT + 1]

    uw = cfg.get("underwriting", {})
    tabs["Buy Box"] = [
        ["Setting", "Value", "Note"],
        ["Market", cfg.get("market", ""), "config file drives everything below"],
        ["Min beds", str(cfg.get("min_beds", 3)), "2-bed overlay applies below"],
        ["2-bed min ARV", _money(cfg.get("two_bed_min_arv")), ""],
        ["2-bed min sqft", _num(cfg.get("two_bed_min_sqft")), ""],
        ["2-bed comps within 1 mi", str(cfg.get("two_bed_min_comps_1mi")), ""],
        ["Max sqft", _num(cfg.get("max_sqft")), ""],
        ["Min ARV", _money(cfg.get("min_arv")), ""],
        ["Max ARV", _money(cfg.get("max_arv")), ""],
        ["Min year built", str(cfg.get("min_year_built")), "older = case-by-case review"],
        ["Allowed types", ", ".join(cfg.get("allowed_types", [])), ""],
        ["Banned types", ", ".join(cfg.get("banned_types", [])), "no exceptions"],
        ["ARV factor", f"{uw.get('arv_factor', 0.7):.0%}", "of ARV"],
        ["Wholesale fee", _money(uw.get("wholesale_fee")), "held out of MAO"],
        ["Open offer", f"{(uw.get('offer') or {}).get('open_pct_of_asking', 0.65):.0%} of asking",
         "lowball anchor, then negotiate"],
        ["Repairs", "operator", "inspected and set by you before any offer"],
        ["Liquidity floor", f"{cfg.get('liquidity', {}).get('liquid_min_sold_comps', 8)} sold in "
                            f"{cfg.get('liquidity', {}).get('liquid_radius_miles', 1.0)} mi",
         "below this a market is thin: 3 comps allowed"],
    ] + [
        ["Comps window", f"{cfg.get('comps', {}).get('months', 12)} months", ""],
        ["Comps radius", f"{cfg.get('comps', {}).get('radius_miles', 1.5)} mi", ""],
        ["Min comps", str(cfg.get("comps", {}).get("min_comps", 3)), ""],
    ]

    counts = result.counts()
    tabs["Run Log"] = [
        ["Run at", result.run_at.strftime("%Y-%m-%d %H:%M:%S")],
        ["Config", result.config_path],
        ["Listings evaluated", str(counts["listings"])],
        ["Duplicates collapsed", str(counts.get("duplicates", 0))],
        ["Sold comps in dataset", str(counts["comps"])],
        ["Deals (pass)", str(counts["pass"])],
        ["Review", str(counts["review"])],
        ["Rejected", str(counts["fail"])],
        ["Review rows published", f"{len(published_review)} of {len(review)} "
                                  f"(full list in out/review.csv)"],
        ["Comps tab", "comps behind the Deals tab only (all in out/comps.csv)"],
        [""],
        ["Method", "ARV = weighted median comp $/sqft x subject sqft"],
        ["", "MAO = ARV factor x ARV - wholesale fee (no repair model)"],
        ["", "Open offer = 65% of asking, then negotiate upward"],
        ["", "Comps: 5 in liquid markets, 3 where the market is thin"],
        ["", "Rank = spread% + distress + comp confidence"],
        ["Disclaimer", "Estimates only. Verify every comp, repair, and contact before offering."],
    ]
    width = max(len(r) for r in tabs["Run Log"])
    tabs["Run Log"] = [r + [""] * (width - len(r)) for r in tabs["Run Log"]]
    return tabs


def write_csvs(tabs: dict[str, list[list[str]]], out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for name, rows in tabs.items():
        path = out_dir / f"{name.lower().replace(' ', '_')}.csv"
        with path.open("w", newline="", encoding="utf-8") as fh:
            csv.writer(fh).writerows(rows)
        written.append(path)
    return written


def tabs_to_json(tabs: dict[str, list[list[str]]]) -> str:
    import json

    return json.dumps(tabs, indent=1)


def print_summary(result: RunResult) -> str:
    buf = io.StringIO()
    counts = result.counts()
    buf.write(
        f"Evaluated {counts['listings']} listings against {counts['comps']} sold comps -> "
        f"{counts['pass']} pass, {counts['review']} review, {counts['fail']} reject\n"
    )
    for i, deal in enumerate(result.passed[:15], 1):
        l = deal.listing
        uw = deal.underwriting
        buf.write(
            f"{i:>2}. {l.address:<32} {l.city:<12} {l.beds}bd/{l.sqft or '?':>5}sf  "
            f"list ${l.list_price or 0:>9,}  ARV ${deal.arv or 0:>9,}  "
            f"MAO ${uw.max_offer if uw else 0:>9,}  open ${uw.open_offer if uw else 0:>9,}  "
            f"spread {uw.spread_pct if uw else 0:+.0%}  "
            f"grade {uw.grade if uw else '-'}  distress {deal.distress_score}\n"
        )
    return buf.getvalue()


def render_dossier(d: dict) -> str:
    """Render the operator's exact acquisition dossier card.

    Field names map to their directive:
      address, list_price, dom, price_cuts, beds, baths, sqft, year_built,
      triggers, condition_note, arv_low, arv_high, comp_count, arv_psf,
      comp1, comp2, rehab_budget, condition_class, mao, anchor,
      agent, brokerage, phone, email, url, leverage, buyer_spread
    """
    def m(v):
        return f"${v:,.0f}" if isinstance(v, (int, float)) and v else "-"

    def c(k):
        v = d.get(k)
        return f"{v:,}" if isinstance(v, (int, float)) and v else "-"

    low, high = d.get("arv_low"), d.get("arv_high")
    arv_txt = (
        f"{m(low)}\u2013{m(high)}" if low and high and low != high else m(low)
    )
    cuts = d.get("price_cuts")
    cut_txt = f"Yes \u2014 {m(cuts)}" if cuts else "No / not stated"

    lines = [
        f"### \U0001F4CD {d.get('address','')}",
        f"* **List Price:** {m(d.get('list_price'))} | "
        f"**DOM:** {d.get('dom','-')} | **Price Reductions:** {cut_txt}",
        f"* **Property Details:** {d.get('beds','-')} Beds | {d.get('baths','-')} Baths "
        f"| {c(d.get('sqft'))} SqFt | Year Built: {d.get('year_built','-')}",
        f"* **Distress Triggers:** {', '.join(d.get('triggers') or []) or '-'}",
        f"* **Condition:** {d.get('condition_note','-')}",
        "",
        "#### \U0001F4CA UNDERWRITING BREAKDOWN",
        f"* **Estimated ARV:** {arv_txt} *(from {d.get('comp_count','?')} comps, "
        + (f"${d['arv_psf']:,.0f}/SqFt)*" if d.get("arv_psf") else "rate not stated)*")
        if d.get("arv_psf")
        else f"* **Estimated ARV:** {arv_txt}",
    ]
    for i, key in ((1, "comp1"), (2, "comp2")):
        if d.get(key):
            lines.append(f"  {i}. {d[key]}")
    lines += [
        # Budget, never cost. The sheet states what the spread can absorb and
        # leaves the price of the work to whoever walks the house. Condition is
        # already reported above as prose; it does not carry a number here.
        f"* **Rehab Budget:** **{m(d.get('rehab_budget'))}**"
        " \u2794 *you price the work*"
        if d.get("rehab_budget") is not None
        else "* **Rehab Budget:** **-** *(no ask supplied)*",
        f"* **MAO:** **{m(d.get('mao'))}**",
        f"* **Recommended Initial Offer (65% of ask):** **{m(d.get('anchor'))}**",
    ]
    if d.get("buyer_spread") is not None:
        flag = "OK" if d["buyer_spread"] >= 15000 else "TOO THIN"
        lines.append(
            f"* **End-buyer spread:** ${d['buyer_spread']:,} ({flag}; needs $15,000)"
        )
    lines += [
        "",
        "#### \U0001F464 LISTING AGENT & DEAL CONTACT",
        f"* **Listing Agent:** {d.get('agent','-')}",
        f"* **Brokerage:** {d.get('brokerage','-')}",
        f"* **Phone:** {d.get('phone','-')} | **Email:** {d.get('email','-')}",
        f"* **Listing URL:** {d.get('url','-')}",
        "",
        "#### \U0001F3AF TACTICAL NEGOTIATION ANGLE",
        f"* **The Leverage Point:** {d.get('leverage','-')}",
    ]
    return "\n".join(lines)
