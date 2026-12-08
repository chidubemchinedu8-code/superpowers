#!/usr/bin/env python3
"""IBUYHOMES Apex Acquisitions Engine - Stage 2 for ZIP 38122 (list price <= $125,000).

Portal snapshot: 2026-12-08.

This module reuses the engine in underwrite.py (analyse / underwrite / dossier)
and writes only to the *_38122 outputs, so the published 13-ZIP Stage 2 files
(stage2_underwriting.csv, verified_candidates.csv, verification_drops.csv,
dossiers/) and the 38111 files are left exactly as committed.

Comps: the Redfin AVM comparable-sales endpoint and the Redfin autocomplete
endpoint were both unreachable on 2026-12-08. The subject's own detail page prints
six sales, only three of which qualify, so the "Recently sold homes" block of the
detail pages of the nearest 38122 listings was read as well (574 / 596 / 611 Waring
Rd, 576 Stanley Dr, 906 Wrenwood St, 4394 Owen Ave, 4166 Summer Ave, 465 Gerald Rd,
465 Grahamwood Dr, 481 Vaughn Rd, 464 Sharon Dr, 4370 Given Ave, 781 Eastern Dr).
Distances are haversine from the Redfin subject coordinates to Census-geocoded comp
addresses (Public_AR_Current benchmark). The same method as the 13-ZIP and 38111
runs is applied unchanged, with one addition: where a comp's own Redfin page was
fetched and the sale card printed no square footage, the county-record figure is
used so the +/-15% size rule can be applied. Four comps are affected (481 Vaughn Rd,
464 Sharon Dr, 465 Gerald Rd, 781 Eastern Dr).
"""
import csv
import datetime as dt
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import underwrite as U  # noqa: E402
import comps_38122  # noqa: E402

U.AS_OF = dt.date(2026, 12, 8)  # months() and the dossier header read this global
AS_OF = U.AS_OF
HERE = os.path.dirname(os.path.abspath(__file__))
C = U.C
money = U.money
hav = U.hav

# Comp pool shown in each dossier: everything within this distance of the subject.
# The engine's own radius test (0.5 mi, else 1.0 mi) is unaffected by the cut-off.
POOL_RADIUS = 1.3

# name, sold, price, beds, baths, sqft, lat, lon, where the sale was seen
POOL = [
    ("576 Stanley Dr", "2026-09-23", 125000, 2, 2.0, 1196, 35.147281526128, -89.917115922717,
     "Redfin detail: 596 Waring, 4166 Summer, own page"),
    ("574 Waring Rd", "2026-10-01", 130000, 3, 1.0, 920, 35.147129281404, -89.915973598595,
     "Redfin detail: 481 Vaughn, 596 Waring, 576 Stanley, 611 Waring, 4394 Owen, 4166 Summer, own page"),
    ("596 Waring Rd", "2026-10-02", 120000, 2, 1.0, 918, 35.147585030508, -89.915958859869,
     "Redfin detail: 552 Stanley, 465 Gerald, 574 Waring, 576 Stanley, 611 Waring, 4166 Summer, own page"),
    ("611 Waring Rd", "2026-10-06", 135000, 4, 1.0, 1111, 35.147801338478, -89.916093724181,
     "Redfin detail: 574 Waring, 596 Waring, own page"),
    ("481 Vaughn Rd", "2026-11-10", 230000, 3, 1.5, 1488, 35.144758363514, -89.92233519784,
     "Redfin detail: 552 Stanley, 465 Gerald, 574 Waring, 576 Stanley, own page"),
    ("4166 Summer Ave", "2026-03-16", 134330, 2, 1.0, 900, 35.14905633007, -89.92209864394,
     "Redfin detail: 552 Stanley, own page"),
    ("465 Gerald Rd", "2026-11-13", 196000, 2, 1.0, 1050, 35.144535953392, -89.923609676887,
     "Redfin detail: 552 Stanley, 596 Waring, 4166 Summer, own page"),
    ("4170 Hilldale Ave", "2026-10-13", 275000, 3, 2.0, 1349, 35.142972823753, -89.922648287829,
     "Redfin detail: 481 Vaughn, 465 Gerald"),
    ("781 Eastern Dr", "2026-08-03", 115000, 3, 2.0, 1187, 35.152531181197, -89.920043962619,
     "Redfin detail: 576 Stanley, 4370 Given, own page"),
    ("778 Vaughn Rd", "2026-06-02", 167500, 2, 1.0, None, 35.152777897284, -89.921480911168,
     "Redfin detail: 465 Gerald"),
    ("464 Sharon Dr", "2026-08-28", 205000, 3, 1.0, 950, 35.144867714497, -89.926477219938,
     "Redfin detail: 552 Stanley, 465 Gerald, own page"),
    ("4394 Owen Ave", "2026-07-13", 110000, 3, 1.0, None, 35.155543794848, -89.914194091657,
     "Redfin detail: 574 Waring, own page"),
    ("894 Vaughn Rd", "2026-10-16", 155000, 4, 1.0, None, 35.155687794965, -89.921379844916,
     "Redfin detail: 611 Waring"),
    ("3937 Meade Ave", "2026-06-09", 269000, 3, 2.0, 1300, 35.146111439843, -89.929295357473,
     "Redfin detail: 481 Vaughn, 574 Waring, 576 Stanley"),
    ("4370 Given Ave", "2026-09-23", 190000, 3, 1.0, None, 35.156778331975, -89.914880259962,
     "Redfin detail: 552 Stanley, 574 Waring, 596 Waring, 611 Waring, 4394 Owen, own page"),
    ("949 Sumter St", "2026-09-28", 65000, 3, 1.0, None, 35.157188048571, -89.919752506436,
     "Redfin detail: 4394 Owen"),
    ("955 Bonnie St", "2026-09-14", 80000, 2, 1.0, None, 35.157478703361, -89.918391197291,
     "Redfin detail: 4394 Owen"),
    ("4311 Zelda Ln", "2026-09-23", 200000, 3, 2.0, None, 35.157652797403, -89.916931725196,
     "Redfin detail: 576 Stanley, 611 Waring"),
    ("465 Grahamwood Dr", "2026-11-10", 172000, 2, 1.0, 800, 35.144401968334, -89.931621686248,
     "Redfin detail: 596 Waring, own page"),
    ("499 Lytle St", "2026-08-03", 227000, 3, 1.0, None, 35.145141604242, -89.932561013435,
     "Redfin detail: 465 Grahamwood"),
    ("3890 Lytle Cir", "2026-06-01", 252000, 3, 1.0, None, 35.142810337298, -89.932020550209,
     "Redfin detail: 465 Grahamwood"),
    ("1013 Waring Rd", "2026-06-24", 115000, 3, 1.0, 1008, 35.159127067199, -89.915656690711,
     "Redfin detail: 4394 Owen, 4370 Given"),
    ("606 Isabelle St", "2026-10-16", 135000, 3, 1.0, 1300, 35.148704387983, -89.934461891355,
     "Redfin detail: 481 Vaughn, 465 Grahamwood, 4166 Summer"),
    ("599 Isabelle St", "2026-10-27", 90000, 3, 1.0, None, 35.148591711232, -89.934605485286,
     "Redfin detail: 481 Vaughn"),
    ("3792 Shirlwood Ave", "2026-08-21", 275000, 3, 1.0, None, 35.144174067642, -89.935604757481,
     "Redfin detail: 465 Grahamwood"),
    ("3803 N Montclair Dr", "2026-10-09", 287000, 2, 1.0, 1131, 35.140275018104, -89.934388130754,
     "Redfin detail: 465 Grahamwood"),
    ("3763 Kenwood Ave", "2026-11-06", 315000, 3, 2.0, None, 35.143142221419, -89.935521551342,
     "Redfin detail: 481 Vaughn"),
    ("1091 Wingfield Rd", "2026-10-30", 167000, 2, 1.0, 1037, 35.161074173879, -89.923993716494,
     "Redfin detail: 906 Wrenwood"),
    ("3845 Mimosa Ave", "2026-08-13", 299000, 2, 1.0, 1108, 35.13881529187, -89.934221452607,
     "Redfin detail: 465 Gerald"),
    ("884 Wrenwood St", "2026-05-01", 145000, 3, 1.0, 1180, 35.156149399931, -89.932630898876,
     "Redfin detail: 906 Wrenwood"),
    ("906 Wrenwood St", "2026-10-30", 90000, 2, 1.0, 874, 35.156616901588, -89.932607966929,
     "Redfin detail: 4166 Summer, own page"),
    ("3693 Tutwiler Ave", "2026-05-06", 79900, 2, 1.0, None, 35.151816017692, -89.937833058925,
     "Redfin detail: 906 Wrenwood"),
    ("1199 Shirley Cv", "2026-11-04", 86000, 3, 1.0, 1067, 35.164289780206, -89.923590262931,
     "Redfin detail: 4394 Owen"),
    ("3633 Galloway Ave", "2026-09-02", 216000, 2, 1.0, None, 35.147283942234, -89.940496898206,
     "Redfin detail: 465 Grahamwood"),
    ("3680 Given Ave", "2026-09-18", 80000, 2, 1.0, 1001, 35.156645938334, -89.938033276268,
     "Redfin detail: 906 Wrenwood"),
    ("3728 Rhea Ave", "2026-09-30", 125000, 3, 1.0, 1017, 35.159631580798, -89.936546567046,
     "Redfin detail: 906 Wrenwood"),
]

# comps_38122.py is the verbatim record of the captured sales; POOL only adds the provenance label.
assert {c[0]: tuple(c[:8]) for c in POOL} == {c[0]: tuple(c) for c in comps_38122.COMPS}, \
    "underwrite_38122.POOL and comps_38122.COMPS disagree"

# What each comp's own Redfin page says about it, where that page was fetched. The engine's
# "turnkey" filter cannot be machine-checked from the sale cards, so the condition read is
# printed against the comp in the dossier table.
COMP_NOTES = {
    "576 Stanley Dr": "next door to the subject; tenant-occupied at $1,340/mo at sale; built 1950",
    "574 Waring Rd": "tenant-occupied at $1,550/mo at sale (lease to 9/30/2026); investor sale; built 1950",
    "596 Waring Rd": "tenant-occupied at $1,300/mo at sale; investor sale; built 1950",
    "611 Waring Rd": "vacant at sale, 'investment opportunity or owner/occupant'; built 1950",
    "481 Vaughn Rd": "county record 1,488 sq ft, renovated 1983; 2020 listing: new kitchen, roof, heat and air; "
                    "High Point Terrace",
    "4166 Summer Ave": "renovated rental at $750/mo month-to-month; part of a 103-home package; built 1947",
    "465 Gerald Rd": "county record 1,050 sq ft and 3 beds (listing 2); 'updated ... newer roof, appliances, "
                     "updated kitchen'; High Point Terrace",
    "781 Eastern Dr": "sale card 3/2 with no size; county record 2/1 and 1,187 sq ft; built 1951",
    "464 Sharon Dr": "county record 950 sq ft, renovated 2002; updated kitchen and renovated bath; "
                     "High Point Terrace",
    "4394 Owen Ave": "sold as-is, 'needs a little TLC'; AC 2023, furnace 2022, roof ~5 years; built 1950",
    "4370 Given Ave": "renovated 'down to the joists', encapsulated crawl space; built 1951; size not published",
    "465 Grahamwood Dr": "'great condition inside and out'; HVAC under 2 years, roof ~9 years, water heater 2026; "
                        "built 1951",
    "906 Wrenwood St": "as-is sale, listed $99,500 nine weeks earlier; built 1948",
}


def comps_for(latlon):
    """Every pooled sale within POOL_RADIUS of the subject, nearest first."""
    return [C(n, s, p, b, ba, sq, la, lo)
            for (n, s, p, b, ba, sq, la, lo, src) in sorted(POOL, key=lambda r: hav(latlon, (r[6], r[7])))
            if hav(latlon, (la, lo)) <= POOL_RADIUS]


# Two-bed gate: closed 2-bed sales within 1.0 mi in the last six months that clear the
# $85,000 floor. Counted whether or not they fall inside the +/-15% size band, so this is
# a separate list from the ARV set. 781 Eastern Dr is 2-bed on the county record but was
# marketed as a 3-bed, so it is not counted.
TWO_BED_GATE = ["576 Stanley Dr", "596 Waring Rd", "465 Gerald Rd", "465 Grahamwood Dr"]

SUBJECTS = [
    dict(
        key="stanley", address="552 Stanley Dr", zip="38122", latlon=(35.1463851, -89.9170903),
        ask=75000, dom=107,
        dom_src="Redfin counter; first listed 8/22/2026 = 108 calendar days, which is also what Redfin's "
                 "offer-insights panel shows",
        cuts="4 cuts, $20,000 total ($95,000 > $92,500 > $89,999 > $85,000 > $75,000; last 11/14/2026 on "
             "Redfin, 11/13 on Zillow)",
        cuts_n=4, beds=2, baths=1.0, sqft=922, sqft_src="county record; Zillow tile agrees", yb=1950,
        lot="0.25 acre (59 x 164 ft)",
        ptype="Single-family detached (1-story traditional)",
        apn="054018 00021", zoning="R-6", mls="MAAR MLS# 10228965",
        source="Zillow + Redfin + Homes.com", agent="Todd Adams", brokerage="Keller Williams",
        phone="not shown on the page; Redfin says it is available behind its contact button",
        url="https://www.redfin.com/TN/Memphis/552-Stanley-Dr-38122/home/87675930",
        remarks=['"Great investment property. Sold in \'As Is\' condition. 2 Bed, 1 bath, original hardwood '
                 'floors. Sun/office room could be an addition bedroom? Fenced in large backyard. Carport and '
                 'HUGE SHOP / storage building. Updated HVAC Carrier unit."'],
        distress=[("sold as-is", "physical / as-is"), ("investor call-out", "seller motivation"),
                  ("price drop x4", "seller motivation")],
        condition=["1950 1-story, 2 bedrooms / 1 bath, 922 sq ft, six rooms including a sun room, hardwood "
                   "throughout, central heating and cooling, brick veneer on a conventional foundation, "
                   "composition shingle roof, one covered parking space plus a driveway, wood-fenced yard, "
                   "storage building.",
                   "Public-record permits: one only - 10/7/2020 (final), residential electrical: 'Replace the "
                   "electrical service after a tree limb fell and pulled it off the house.' No roof, HVAC or "
                   "plumbing permit, so the listing's 'Updated HVAC Carrier unit' is unverified.",
                   "2025 tax $1,311 on a $24,875 assessment (county appraised value ~$99,500).",
                   "Prior sales: 10/3/2001 $48,000; 8/30/1994 $48,000. Nothing since 2001.",
                   "Redfin offer insights: $75,000 and above is a 'strong offer' (75% chance or better); 108 days "
                   "on market against a 47-day average; sale-to-list 96.4%.",
                   "Redfin rental estimate $1,138/month. The two sales on the next block (574 and 596 Waring Rd) "
                   "were tenant-occupied at $1,550 and $1,300 a month when they closed in October 2026."],
        tier="Medium", tier_why="Sold 'As Is' with original hardwood floors and no kitchen, bath, roof or plumbing "
                                "disclosure; only the HVAC is claimed updated and no permit backs it. Interior "
                                "scope is unknown, so the mid tier is the prudent default.",
        addons=[("Roof replacement", 10000, "1950 build, age not disclosed, no permit")],
        avm=67546, avm_trusted=False,
        avm_note="Redfin Estimate $67,546 is below every one of the six sales on its own page ($120,000-$230,000) "
                 "and 48% under the comp ARV. Treated as unreliable, not as a cap.",
        assessed=99500,
        wedge="Four cuts and $20,000 since 22 August, the last one $10,000 - the seller is walking the price down "
              "in steps and is now $7,454 above Redfin's own estimate after 108 days. The wedge is that the two "
              "nearest sales were tenant-occupied investor purchases, so the exit is a landlord rather than a "
              "retail buyer. The obstacle is the spread: at $75,000 the formula allows $29,510, and the seller "
              "would have to take about 39 cents on the dollar for the numbers to work.",
        hook="I buy as-is in the Summer Ave corridor and can close in 14 days with no inspection and no repair "
              "requests.",
    ),
]

for _s in SUBJECTS:
    _s["comps"] = comps_for(_s["latlon"])
    _s["two_bed_comps"] = [c for c in _s["comps"] if c["name"] in TWO_BED_GATE]

# --------------------------------------------------------------------------- Stage 1 verification outcome
# The only other Stage 1 survivor failed Gate 3 on its detail page.
SURVIVORS_EXTRA = []

DROPS = [
    ("3437 Coleman Ave", "38122", 124950, "Gate 3 - built 1920",
     "Built 1920 (Redfin detail page); 3 bed / 1 bath, 1,350 sq ft, 9,583 sq ft lot; vacant, 'New Floor, New "
     "Paint inside out and New HVAC SYSTEM'; 1 cut of $5,000 (12/4/2026); 174 days on Redfin; MLS# 10224177, "
     "KC Lam / Cordova Realty",
     "Redfin detail page"),
]

HEADER = ("*Portal snapshot 2026-12-08. Comps: closed sales printed in the 'Recently sold homes' block of the "
          "subject's Redfin detail page and of the detail pages of the nearest 38122 listings (the AVM "
          "comparable-sales endpoint was unreachable on 2026-12-08); distances are haversine from the Redfin "
          "subject coordinates to Census-geocoded comp addresses. Sq ft is the figure on the sale card, or the "
          "county record where the card printed none and the comp's own page was fetched. Template rebuilt from "
          "the directive's section list - see README_38122.md.*")

FILTERS_LINE = (
    "- **Filters not machine-checked:** comp age (year built) and turnkey condition. Where a comp's own Redfin "
    "page was fetched, its age and listing condition are printed against it in the table above. The +/-15% sq ft "
    "rule is applied where the sale card or the county record publishes a size."
)


def two_bed_gate_text(s):
    """The Gate 1 evidence line: every counted two-bed sale, nearest first."""
    parts = []
    for name in TWO_BED_GATE:
        c = next(x for x in s["comps"] if x["name"] == name)
        d = hav(s["latlon"], c["latlon"])
        m = U.months(c["sold"])
        assert c["beds"] == 2 and d <= 1.0 and m <= 6.0 and c["price"] >= 85000, name
        extra = ""
        if c["sqft"] and abs(c["sqft"] - s["sqft"]) / s["sqft"] > 0.15:
            extra = (f", {c['sqft']:,} sq ft - outside the +/-15% size band, so it is not in the ARV set; "
                     f"counted here only as evidence that 2-bed sales clear the $85,000 floor")
        parts.append(f"{c['name']} {money(c['price'])} ({d:.2f} mi{extra})")
    return f"{len(TWO_BED_GATE)} two-bed sales within 1.0 mi / 6 mo (>=3): " + ", ".join(parts)


def stanley_comp_block(s, r):
    """The ARV set is three sales from two different pockets; show what each reading does."""
    def with_comp(name, **kw):
        return [dict(c, **kw) if c["name"] == name else c for c in s["comps"]]

    def without(*names):
        return [c for c in s["comps"] if c["name"] not in names]

    readings = [
        ("Base case: engine rules, county-record sizes", s["comps"]),
        ("781 Eastern Dr on its sale-card data (3/2, no size published)",
         with_comp("781 Eastern Dr", sqft=None)),
        ("Without 465 Gerald Rd (renovated, High Point Terrace)", without("465 Gerald Rd")),
        ("Without the four renovated High Point Terrace sales (Gerald, Sharon, Given, Grahamwood)",
         without("465 Gerald Rd", "464 Sharon Dr", "4370 Given Ave", "465 Grahamwood Dr")),
    ]

    def row(label, res):
        names = ", ".join(f"{c['name']} {money(c['price'])} ({c['dist']:.2f} mi)" for c in res["used"])
        return (f"| {label} | {names} | {res['radius']:.1f} mi | {money(res['arv'])} | {money(res['rehab'])} | "
                f"{money(res['mao'])} | {res['mao_pct_list']:.0%} | {res['verdict']} |")

    results = [(lbl, U.underwrite(dict(s, comps=comps))) for lbl, comps in readings]
    maos = [res["mao"] for _, res in results]
    light = next(x for x in r["sens"] if x[0] == "Comp ARV, light rehab + add-ons")
    be40 = (0.40 * s["ask"] + r["rehab"] + U.FEE) / 0.70

    return (
        "**Comp-set sensitivity - the ARV set is three sales from two different pockets**\n\n"
        "| Reading | Qualifying sales used | Radius | ARV | Rehab | MAO | % of list | Verdict |\n"
        "|---|---|---|---|---|---|---|---|\n"
        + "\n".join(row(lbl, res) for lbl, res in results) + "\n\n"
        f"Every reading lands between {money(min(maos))} and {money(max(maos))} of MAO "
        f"({min(maos) / s['ask']:.0%}-{max(maos) / s['ask']:.0%} of the {money(s['ask'])} list), so the NO DEAL "
        f"verdict does not turn on which reading is taken. The base case misses the 40% MARGINAL line by "
        f"{money(0.40 * s['ask'] - r['mao'])} of MAO: the ARV would have to reach {money(be40)} for the formula "
        f"to clear it. The other route to MARGINAL is the light-rehab row above ({money(light[3])}, "
        f"{light[3] / s['ask']:.0%} of list), which the listing's as-is language does not support. If the "
        f"listing's HVAC claim fails on inspection, add $9,000: MAO {money(r['mao'] - 9000)} "
        f"({(r['mao'] - 9000) / s['ask']:.0%} of list).\n\n"
    )


def annotate_comp_rows(txt):
    """Append the hand-read condition note to the table row of each comp whose page was fetched."""
    out = []
    for line in txt.split("\n"):
        m = re.match(r"^\| \d+ \| ([^|]+?) \|", line)
        if m and m.group(1) in COMP_NOTES and line.rstrip().endswith("|"):
            line = line.rstrip()[:-1].rstrip() + " (note: " + COMP_NOTES[m.group(1)] + ") |"
        out.append(line)
    return "\n".join(out)


def dossier_38122(s, r):
    """The 13-ZIP dossier template with the provenance lines corrected for this run."""
    txt = U.dossier(s, r)
    txt = re.sub(r"\*Portal snapshot .*?see README\.\*", HEADER, txt, count=1)
    txt = re.sub(r"- \*\*Filters not verifiable from the data:\*\*.*?published\.", FILTERS_LINE, txt, count=1)
    txt = annotate_comp_rows(txt)
    txt = txt.replace(f"{len(TWO_BED_GATE)} two-bed sales within 1.0 mi / 6 mo (>=3)", two_bed_gate_text(s), 1)
    if r["verdict"] == "NO DEAL" and r["mao"] > 0:
        guard = (f"> **Do not send.** The verdict is NO DEAL: the formula's maximum is {money(r['mao'])} "
                 f"({r['mao_pct_list']:.0%} of the {money(s['ask'])} list). The script is here so the file is "
                 "complete, not because the numbers support an offer at this price.\n\n")
        subj = f"**Subject:** Cash, as-is, 14-day close - {s['address']}"
        txt = txt.replace(subj, guard + subj, 1)
    if s["key"] == "stanley":
        txt = txt.replace("### DEAL CONTACT", stanley_comp_block(s, r) + "### DEAL CONTACT", 1)
    return txt


def main():
    ddir = os.path.join(HERE, "dossiers_38122")
    os.makedirs(ddir, exist_ok=True)
    results = [(s, U.underwrite(s)) for s in SUBJECTS]

    order = {"VIABLE": 0, "MARGINAL": 1, "NO DEAL": 2}
    results.sort(key=lambda x: (order.get(x[1]["verdict"], 3), -x[1]["mao"]))

    with open(os.path.join(HERE, "stage2_38122_underwriting.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["address", "zip", "ask", "dom", "beds", "baths", "sqft", "year_built", "comps_used",
                    "radius_mi", "comp_median", "spec_adj", "arv", "arv_confidence", "portal_avm",
                    "rehab_tier", "rehab_base", "rehab_addons", "rehab_total", "target_buy_in", "mao",
                    "anchor", "anchor_pct", "mao_pct_of_list", "verdict"])
        for s, r in results:
            w.writerow([s["address"], s["zip"], s["ask"], s["dom"], s["beds"], s["baths"], s["sqft"], s["yb"],
                        len(r["used"]), r["radius"], round(r["med"]), f"{r['adj']:+.0%}", r["arv"], r["conf"],
                        s["avm"], s["tier"], r["base"], r["addons"], r["rehab"], round(r["cap"]), round(r["mao"]),
                        round(r["anchor"]), f"{r['anchor_pct']:.1%}", f"{r['mao_pct_list']:.0%}", r["verdict"]])

    for fn in os.listdir(ddir):
        if fn.endswith(".md"):
            os.remove(os.path.join(ddir, fn))
    for i, (s, r) in enumerate(results, 1):
        slug = s["address"].lower().replace(" ", "-")
        with open(os.path.join(ddir, f"{i:02d}-{slug}.md"), "w") as f:
            f.write(dossier_38122(s, r))

    with open(os.path.join(HERE, "verified_38122_candidates.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["address", "zip", "ask", "beds", "baths", "sqft", "year_built", "dom", "status",
                    "stage2_verdict", "arv", "mao", "evidence"])
        for s, r in results:
            w.writerow([s["address"], s["zip"], s["ask"], s["beds"], s["baths"], s["sqft"], s["yb"], s["dom"],
                        "PASSED - dossier issued", r["verdict"], r["arv"], round(r["mao"]), s["url"]])
        for e in SURVIVORS_EXTRA:
            w.writerow([e["address"], e["zip"], e["ask"], "", "", "", "", "", e["status"], "n/a", "", "",
                        e["reason"] + " | " + e["evidence"]])

    with open(os.path.join(HERE, "verification_38122_drops.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["address", "zip", "ask_at_verification", "drop_reason", "evidence", "source"])
        for d in DROPS:
            w.writerow(d)

    with open(os.path.join(HERE, "verified_38122_facts.json"), "w") as f:
        json.dump({
            "as_of": AS_OF.isoformat(),
            "note": ("Facts captured from the subject's Redfin detail page on 2026-12-08, from the detail pages "
                     "of the nearest 38122 listings, and from the search captures in "
                     "data/raw/*_38122_2026-12-08.txt. Details that could not be re-verified were omitted rather "
                     "than reconstructed."),
            "subjects": [{k: s.get(k) for k in (
                "address", "zip", "latlon", "ask", "dom", "dom_src", "cuts", "cuts_n", "beds", "baths", "sqft",
                "sqft_src", "yb", "lot", "ptype", "apn", "zoning", "mls", "source", "agent", "brokerage", "url",
                "avm", "assessed", "tier", "condition")} for s, _ in results],
            "drops": [dict(zip(("address", "zip", "ask", "reason", "evidence", "source"), d)) for d in DROPS],
        }, f, indent=1)

    print(f"{'ADDRESS':24s} {'ASK':>9s} {'COMPS':>5s} {'RAD':>4s} {'ARV':>9s} {'CONF':>4s} {'REHAB':>9s} "
          f"{'MAO':>9s} {'ANCHOR':>9s} {'MAO/LIST':>8s}  VERDICT")
    for s, r in results:
        print(f"{s['address']:24s} {money(s['ask']):>9s} {len(r['used']):>5d} {r['radius']:>4.1f} "
              f"{money(r['arv']):>9s} {r['conf']:>4d} {money(r['rehab']):>9s} {money(r['mao']):>9s} "
              f"{(money(r['anchor']) if r['anchor'] else '-'):>9s} {r['mao_pct_list']:>7.0%}  {r['verdict']}")
    print()
    for s, r in results:
        print(f"--- {s['address']} ({s['tier']}, {s['beds']}bd/{s['baths']:g}ba, {s['sqft']:,} sf) ---")
        print(f"   used: " + "; ".join(f"{c['name']} {money(c['price'])} ({c['dist']:.2f} mi, "
                                        f"{c['beds']}/{c['baths']:g}, {c['sqft'] or '-'} sf, {c['sold']})"
                                        for c in r["used"]))
        print(f"   spec adj {r['adj']:+.0%} {r['adj_notes']} | conf notes: {r['conf_notes']}")
        for lbl, a, rh, m in r["sens"]:
            print(f"   {lbl:44s} ARV {money(a):>9s}  rehab {money(rh):>8s}  MAO {money(m):>9s}")


if __name__ == "__main__":
    main()
