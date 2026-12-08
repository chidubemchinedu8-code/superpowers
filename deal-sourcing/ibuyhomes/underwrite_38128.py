#!/usr/bin/env python3
"""IBUYHOMES Apex Acquisitions Engine - Stage 2 for ZIP 38128 (list price <= $125,000).

Portal snapshot: 2026-12-08.

This module reuses the engine in underwrite.py (analyse / underwrite / dossier) and
writes only to the *_38128 outputs, so the published 13-ZIP Stage 2 files
(stage2_underwriting.csv, verified_candidates.csv, verification_drops.csv, dossiers/)
and the 38111 / 38122 files are left exactly as committed.

Comps: the Redfin AVM comparable-sales endpoint and the Redfin search API were both
unusable for this ZIP on 2026-12-08 (HTTP 500 / wrong market), so the pool is the
"Recently sold homes" set printed on the three Redfin pages for 38128 - 101
single-family sales closed 2026-09-10 to 2026-12-07 (see comps_38128.py). Redfin would
not accept a sold-date filter on this ZIP, so the pool is the page's own three-month
window rather than the engine's six-month rule; every comp therefore passes the date
test and the limitation is disclosed in each dossier. Distances are haversine from the
subject's coordinates (Redfin map centre, or the Census geocoder where recorded) to
Census-geocoded comp addresses.

Verification: the Redfin detail page (overview section) of every Stage 1 survivor was
read on 2026-12-08; 3769 Black Forest Dr was read on its Zillow detail page. The facts
are recorded in verified_38128_facts.json. This module adds the judgments (rehab tier,
add-ons, condition notes, wedge) and runs the engine.

Rehab tiers follow the standing rule: Medium where the listing is as-is / TLC /
tenant-occupied or the interior is unknown; Light where the description is generic or
updates are documented, with a $10,000 roof and $9,000 HVAC allowance where neither is
documented. A pre-1960 Medium subject also carries the roof allowance, as 552 Stanley Dr
did in the 38122 run.

No portal AVM is available for this run: the Redfin pages render no Redfin Estimate and
Zillow shows no Zestimate for 3769 Black Forest Dr, so the AVM sensitivity row is dropped
from each dossier and the ARV rests on the closed sales alone.

Stage 1 change: the distress bank in stage1_filter.py gained the phrase "needs rehab"
after 3621 Royal Wood Dr ($55,000, "Great Investment Opportunity, needs rehab") was
disqualified on a keyword miss. Re-running Stage 1 on the published 13-ZIP set, the
corrected 13-ZIP set, 38111 and 38122 reproduced their outputs byte for byte; only the
38128 split changed (23 passed / 44 disqualified -> 24 / 43).
"""
import csv
import datetime as dt
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import underwrite as U  # noqa: E402
import comps_38128  # noqa: E402

U.AS_OF = dt.date(2026, 12, 8)  # months() and the dossier header read this global
AS_OF = U.AS_OF
HERE = os.path.dirname(os.path.abspath(__file__))
C = U.C
money = U.money
hav = U.hav

with open(os.path.join(HERE, "verified_38128_facts.json")) as _f:
    FACTS = {k: v for k, v in json.load(_f).items() if not k.startswith("_")}

# Comp pool shown in each dossier: everything within this distance of the subject.
# The engine's own radius test (0.5 mi, else 1.0 mi) is unaffected by the cut-off.
POOL_RADIUS = 1.25

# name, sold, price, beds, baths, sqft, lat, lon, where the sale was seen
POOL = comps_38128.COMPS

# Condition text printed on the sale tile, where the tile carried any.
COMP_NOTES = {
    "3735 Tessland Rd": "tile text: sold strictly AS-IS, no repairs",
    "4178 Crain Rd": "tile text: sold as-is; split level",
    "3091 Coleman Rd": "tile text: Section 8 tenant at $1,495/mo; new roof April 2026",
    "3764 Hanna Dr": "1,500 sq ft per the tile text",
    "3709 Bluff Wood Dr": "1,125 sq ft per the tile text",
    "4246 Hallview Dr": "1,449 sq ft per the tile text; no condition detail",
    "4379 Hunt Cliff Trce": "tile text says 'just under 1,500 square feet' - not recorded as a figure",
    "3954 Chelsea Hill Dr": "1,880 sq ft per the tile text",
    "3830 Dagmar St": "tile text: rental opportunity; 'wholesale offers and contract assignments will not be "
                      "considered'",
    "4788 Royal Elm Cv": "tile text: new roof 2022, new paint and LVP 2026; fireplace; ~1,148 sq ft",
    "4651 Royal View Dr": "tile text: two-story, 1,729 sq ft, 4-5 bedrooms, 2-car garage, 0.27 acre",
    "3524 James Rd": "tile text: 5-acre lot, 2 bed / 1 bath",
    "3399 Margaretta Rd": "tile text: 2-year-old roof and 2-year-old HVAC, vinyl windows, granite",
    "3942 James Rd": "tile text: renovated, 1.72 acres, new HVAC, 2,378 sq ft",
    "4292 Riche Rd": "tile text: 'INVESTORS ONLY, do not disturb tenant'; remarks say 4 bedrooms (tile 3)",
    "3728 Merritt St": "tile text: 3 bed / 1 bath per the remarks (tile says 2 baths); 'a little TLC'; "
                       "photos virtually staged",
    "3605 Merritt Ave": "tile text: HUD-owned (Olympusams), sold as-is, uninsured; 'a little vision and some TLC'",
    "3519 Naylor Dr": "tile text: 1,810 sq ft brick and vinyl, built 1964, original hardwoods, stone fireplace",
    "3567 Hanna Dr": "tile text: move-in ready, updated kitchen, hardwood floors",
    "3707 Vanderwood Dr": "tile text: 'INVESTORS ONLY, do not disturb tenant'",
    "4923 Craigmont Dr": "tile text: renovated with custom builder finishes, nearly half an acre",
    "4709 Raleigh Lagrange Rd": "tile text: 2,082 sq ft, 4 bedrooms",
    "4786 Bluff Wood Cv": "tile text: 1,034 sq ft brick ranch, tile and original hardwoods, 0.08-acre lot",
    "4474 Spring Glen Dr": "tile text: all-brick 3/1; needs cosmetic / drywall work and general updating; roof and "
                           "HVAC both over 10 years old; sold AS-IS; vacant",
    "4530 Spring Valley Dr": "tile text: move-in-ready 3/1, 1,123 sq ft brick veneer, carport and detached garage",
    "3317 Abbottsford Ave": "tile text: 1,026 sq ft ranch built 1971, 3/1, hardwood and carpet, carport",
    "4255 Emerson Cv": "tile text: 3/1 brick ranch, ~1,416 sq ft, hardwood and tile, 2-car carport",
    "3651 Voltaire Ave": "tile text: 1,153 sq ft ranch, 3/1.5, brick veneer, Nam-Ni Estates",
    "4054 Stowe St": "tile text: tenant in place at sale ('income producing investment')",
    "3929 Pippin St": "tile text: move-in-ready brick 3/2, 1,293 sq ft, attached garage",
    "3843 Alex Cv": "tile text: move-in-ready 3/2 ranch, fireplace, 0.27-acre lot, no HOA",
    "3749 Wolf Trail Dr": "tile text: 'well-maintained' 3/1",
    "4387 Hunt Cliff Trce": "tile text: 3/3, fireplace, deck; 'some TLC - just bring your vision'",
    "4169 Sable Dr": "tile text: hardwood and tile, updated primary bath, 2-car garage",
    "3845 Tessland Rd": "tile text: 'Raleigh Brick Ranch! 3BR/2BA move-in ready', ~1,200 sq ft, central HVAC, "
                        "fenced yard (tile facts line says 1 bath)",
    "4086 Haliburton St": "tile text: ~1,200 sq ft, 3/1, six rooms, attached carport; photos may be virtually staged",
    "3795 Black Forest Dr": "tile text: ~1,225 sq ft, 3/2, established neighborhood",
    "4720 Addington Dr": "tile text: 3/2.5, ~1,331 sq ft, 2-car garage, built 2002",
    "3877 Black Forest Dr": "tile text: 1,106 sq ft Timberlake ranch, move-in ready, hardwoods, French doors",
    "4570 Craigmont Dr": "tile text: 4/2, fireplace, hardwood floors, 2-car covered carport",
    "3931 Twilight Cv": "tile text: 'nice move in condition', den with fireplace, solid brick",
    "3719 Battlefield Cv": "tile text: completely modernised interior, new flooring, paint, cabinets and counters; "
                           "~1,988-2,000 sq ft, built 1974 (size not recorded as a figure)",
    "3505 Coleman Rd": "tile text: fireplace, enclosed back porch, fenced yard; photos virtually staged",
    "4054 Stillwood Dr": "tile text: completely renovated - new roof and gutters, new windows, updated plumbing "
                         "and electrical",
    "2692 Battle Creek Dr": "tile text: brick 3/2, fireplace, modern flooring, 2-car garage",
    "4797 Northfield Cir": "tile text: tenant at $1,295/mo, professionally managed; offered with two other "
                           "properties in bulk",
    "3364 Brockcrest Cv": "tile text: 3/1.5, 1-car carport, 'comfortable, functional layout'",
    "3700 Ridgemont Rd": "tile text: 3/1, detached garage, cul-de-sac; photos virtually staged / AI enhanced",
    "2840 Allen Rd": "tile text: move-in-ready 3/1, ~1,400 sq ft",
    "3081 Scenic Hwy": "tile text: sold AS IS with no warranties, cash sale; large lot with two storage buildings",
    "4667 Suesand Cv": "tile text: 'investor special', needs TLC; 4 bed / 3 bath, 3,540 sq ft contemporary",
    "2919 Bede Rd": "tile text: new paint and laminate, roof Dec 2023, water heater Feb 2022; 'no wholesale, "
                    "creative, or seller financing offers'",
}


def comps_for(latlon):
    """Every pooled sale within POOL_RADIUS of the subject, nearest first."""
    return [C(n, s, p, b, ba, sq, la, lo, src=src)
            for (n, s, p, b, ba, sq, la, lo, src) in sorted(POOL, key=lambda r: hav(latlon, (r[6], r[7])))
            if hav(latlon, (la, lo)) <= POOL_RADIUS]


def two_bed_sales(s):
    """Closed 2-bed sales within 1.0 mi / 6 mo that clear the $85,000 Gate 1 floor."""
    return [c for c in s["comps"] if c["beds"] == 2 and c["price"] >= 85000
            and hav(s["latlon"], c["latlon"]) <= 1.0 and (U.months(c["sold"]) or 0) <= 6.0]


def two_bed_gate_text(s):
    """The Gate 1 evidence line for a 2-bed subject."""
    near = sorted((c for c in s["comps"] if c["beds"] == 2 and hav(s["latlon"], c["latlon"]) <= 1.0),
                  key=lambda c: hav(s["latlon"], c["latlon"]))
    if s["two_bed_comps"]:
        parts = [f"{c['name']} {money(c['price'])} ({hav(s['latlon'], c['latlon']):.2f} mi)"
                 for c in s["two_bed_comps"]]
        return f"{len(s['two_bed_comps'])} two-bed sales within 1.0 mi / 6 mo (>=3): " + ", ".join(parts)
    if near:
        parts = [f"{c['name']} {money(c['price'])}" for c in near]
        return (f"0 two-bed sales within 1.0 mi / 6 mo clear the $85,000 floor (>=3 required); the 2-bed sales "
                f"inside 1.0 mi are all below it: " + ", ".join(parts))
    return ("0 two-bed sales within 1.0 mi / 6 mo (>=3 required); no 2-bed sale in the 38128 pool lies within "
            "1.0 mi of the subject")


# --------------------------------------------------------------------------- subjects
ROOF_ADDON = ("Roof replacement", 10000, "age not disclosed; no permit history pulled")
HVAC_ADDON = ("HVAC replacement", 9000, "age not disclosed; no permit history pulled")
HVAC_MISSING = ("HVAC replacement", 9000, "listing states the HVAC unit is missing")
HVAC_UNDOC = ("HVAC replacement", 9000, "not mentioned in the listing; the roof is documented new")
LIGHT_ROOF_HVAC = [ROOF_ADDON, HVAC_ADDON]

LIGHT_WHY = ("The listing is a generic marketing description with no condition disclosure and no documented "
             "updates, so the light tier is used with a roof and an HVAC allowance because neither is documented.")
MEDIUM_ASIS_WHY = "Sold as-is with no interior description and no inspection, so the mid tier is the prudent default."
MEDIUM_TENANT_WHY = ("Tenant-occupied and the interior cannot be inspected, so the mid tier is the prudent "
                     "default.")
MEDIUM_TLC_WHY = "The listing markets the home as needing TLC, so the mid tier is the prudent default."
MEDIUM_ROOF_WHY = ("Sold as-is with no interior description, so the mid tier is the prudent default; a pre-1960 "
                   "build with no roof documentation also carries the roof allowance, as 552 Stanley Dr did in "
                   "the 38122 run.")

AVM_NOTE = ("No portal AVM was available for this run: the Redfin detail pages render no Redfin Estimate and "
            "Zillow shows no Zestimate for 3769 Black Forest Dr. The ARV rests on the closed-sale comps alone.")
VERIFY_SCOPE = ("Verification scope: the Redfin detail page's overview section (price, beds/baths, description, "
                "year built, lot size, days on market, listing agent, MLS number). Parcel number, zoning, tax "
                "assessment and prior sales were not captured for this run.")
VERIFY_SCOPE_ZILLOW = ("Verification scope: the Zillow detail page (price, beds/baths, sq ft, description, year "
                       "built, lot size, days on market, listing agent, MLS number, parcel number, tax "
                       "assessment, price history). Zoning was not captured.")

# key, address, tier, tier_why, addons, distress, documented, optional extras
SPECS = [
    dict(key="kerwin", address="3639 Kerwin Dr", tier="Light", tier_why=LIGHT_WHY, addons=LIGHT_ROOF_HVAC,
         distress=[("price drop $10,000 (11/14/2026)", "seller motivation")],
         documented=["Listing: single-level brick ranch, centralised living room with a brick masonry fireplace, "
                     "3-bedroom wing, private rear yard. No updates are documented."],
         wedge_extra="The five nearest sales span $127,000 to $240,000, and a sale on the same street at 4056 "
                     "Kerwin Dr closed at $45,000 on 2026-11-06 (0.79 mi, outside the radius), so the ARV is "
                     "the least reliable number in this file."),
    dict(key="black-forest", address="3769 Black Forest Dr", tier="Light", tier_why=LIGHT_WHY,
         addons=LIGHT_ROOF_HVAC,
         distress=[("price drop $10,000 (12/3/2026)", "seller motivation")],
         documented=["Zillow: central heat and air, brick veneer, 10,018 sq ft lot, Timberlake Sec B. No updates "
                     "are documented."],
         verify_scope=VERIFY_SCOPE_ZILLOW,
         wedge_extra="Zillow prints a tax assessed value of $120,400 against a $73,000 comp ARV; the closed "
                     "sales on the same block are the market, but the gap is worth noting before any offer."),
    dict(key="wordsworth", address="3694 Wordsworth Ave", tier="Medium", tier_why=MEDIUM_ASIS_WHY, addons=[],
         distress=[("sold as-is", "physical / as-is")],
         documented=["Listing: 3-bedroom, 1.5-bath home sold AS-IS. No interior description and no updates "
                     "are documented."]),
    dict(key="windermere-4167", address="4167 Windermere Rd", tier="Light", tier_why=LIGHT_WHY,
         addons=LIGHT_ROOF_HVAC,
         distress=[("price drop $10,000 (12/4/2026)", "seller motivation")],
         documented=["Listing: open kitchen and dining space, living room with a wood-burning stove fireplace, "
                     "hardwood flooring, attached carport, 0.204-acre lot in Nam Ni Estates. No updates are "
                     "documented."]),
    dict(key="egypt-central-3272", address="3272 Egypt Central Rd", tier="Light", tier_why=LIGHT_WHY,
         addons=LIGHT_ROOF_HVAC,
         distress=[("price drop $5,000 (12/4/2026)", "seller motivation")],
         documented=["Listing: functional floor plan, spacious living area, covered parking, generously sized "
                     "lot, one non-conforming extra room. No updates are documented."]),
    dict(key="royal-wood", address="3621 Royal Wood Dr", tier="Medium", tier_why=MEDIUM_ASIS_WHY, addons=[],
         distress=[("needs rehab", "physical"),
                   ("Pre-Foreclosure tag (Homes.com)", "financing / seller motivation")],
         documented=["Listing: 'Great Investment Opportunity, needs rehab.' No interior description and no "
                     "updates are documented. Homes.com tags the listing Pre-Foreclosure."],
         wedge_extra="A sale 0.02 mi away at 3627 Royal Wood Dr closed at $130,000 on 2026-09-25 (3/1, 948 sq ft), "
                     "so this verdict is sensitive to the ARV: at that ARV the formula would allow $39,105, or "
                     "71% of the list price. See the extra sensitivity row."),
    dict(key="walsingham", address="3777 Walsingham Dr", tier="Light", tier_why=LIGHT_WHY,
         addons=LIGHT_ROOF_HVAC,
         distress=[("price drop $15,000 (11/20/2026)", "seller motivation")],
         documented=["Listing: functional single-level plan, six rooms. No updates are documented."]),
    dict(key="russelwood-3613", address="3613 Russelwood Dr", tier="Light", tier_why=LIGHT_WHY,
         addons=LIGHT_ROOF_HVAC,
         distress=[("price drop $5,000 (11/19/2026)", "seller motivation")],
         documented=["Listing: bright open floor plan, kitchen with modern appliances, primary suite with "
                     "en-suite bath, generous backyard. No updates are documented."]),
    dict(key="dante", address="3919 Dante Ave", tier="Light", tier_why=LIGHT_WHY, addons=LIGHT_ROOF_HVAC,
         distress=[("price drop $3,000 (12/5/2026)", "seller motivation")],
         documented=["Listing: 'functional layout and plenty of potential'. No updates are documented."]),
    dict(key="elk-point-3418", address="3418 Elk Point Dr", tier="Medium", tier_why=MEDIUM_ASIS_WHY, addons=[],
         distress=[("sold as is", "physical / as-is"),
                   ("seller relocating and motivated", "seller motivation")],
         documented=["Listing: new windows throughout, all appliances stay, partial brick, covered carport, "
                     "storage room; seller relocating and motivated; sold AS IS."]),
    dict(key="russelwood-3607", address="3607 Russelwood Dr", tier="Light",
         tier_why="No updates are documented and the listing states that the HVAC unit is missing, so the light "
                  "tier is used with both a roof and an HVAC allowance.",
         addons=[ROOF_ADDON, HVAC_MISSING],
         distress=[("price drop $5,000 (Dec 2026)", "seller motivation"),
                   ("HVAC unit missing", "physical")],
         documented=["Listing: 4 bed / 2 bath, 1,620 sq ft per updated Shelby County tax records; 'Seller is "
                     "aware HVAC unit is missing'; private yard. No other updates are documented."]),
    dict(key="trudy", address="4247 Trudy St", tier="Light", tier_why=LIGHT_WHY, addons=LIGHT_ROOF_HVAC,
         distress=[("price drop $10,000 (12/4/2026)", "seller motivation")],
         documented=["Listing: 14x11 family room, 8x8 laundry room, attached one-car carport, partially fenced "
                     "backyard, rear patio, storage shed. No updates are documented."]),
    dict(key="hobson", address="4130 Hobson Rd", tier="Medium", tier_why=MEDIUM_TLC_WHY, addons=[],
         distress=[("needs TLC", "physical"),
                   ("price drop $20,000 (Homes.com, undated)", "seller motivation")],
         documented=["Listing: 1-car attached carport; 'Ready for some TLC' - a canvas for updates and "
                     "improvements."]),
    dict(key="tessland", address="3842 Tessland Rd", tier="Light", tier_why=LIGHT_WHY, addons=LIGHT_ROOF_HVAC,
         distress=[("price drop $5,000 (12/4/2026)", "seller motivation")],
         documented=["Listing: fireplace, functional kitchen, generous backyard. No updates are documented."]),
    dict(key="keystone", address="3351 Keystone Ave", tier="Light", tier_why=LIGHT_WHY, addons=LIGHT_ROOF_HVAC,
         distress=[("price drop $10,000 (Homes.com, undated)", "seller motivation")],
         documented=["Listing: functional floor plan, covered parking, sizable backyard. No updates are "
                     "documented."]),
    dict(key="naylor", address="3716 Naylor Dr", tier="Medium", tier_why=MEDIUM_ASIS_WHY, addons=[],
         distress=[("sold as is", "physical / as-is"),
                   ("investor / renovator call-out", "seller motivation"),
                   ("price drop $10,000 (11/20/2026)", "seller motivation")],
         documented=["Listing: 1-car attached carport, functional floor plan, 'ready for updates and "
                     "improvements'; sold as is. No updates are documented."]),
    dict(key="keokee", address="3426 Keokee Cv", tier="Light",
         tier_why="A new roof, updated tile flooring and updated tub surrounds are documented, so the light "
                  "tier is used; the HVAC is not mentioned, so an HVAC allowance is added.",
         addons=[HVAC_UNDOC],
         distress=[("price drop $3,000 (11/16/2026)", "seller motivation"),
                   ("flip / BRRR call-out", "seller motivation")],
         documented=["Listing: 'excellent flip or BRRR opportunity'; new roof, updated tile flooring and tub "
                     "surrounds, brick exterior with vinyl siding. The HVAC is not mentioned."]),
    dict(key="james", address="3062 James Rd", tier="Medium", tier_why=MEDIUM_ROOF_WHY, addons=[ROOF_ADDON],
         distress=[("sold as-is", "physical / as-is"),
                   ("investor special / value-add", "physical / seller motivation")],
         documented=["Listing: 'Investor special', value-add, strong rental demand, sold as-is; 1.24-acre lot, "
                     "2 parking spaces. No interior description and no updates are documented."],
         wedge_extra="Only three sales qualify within 1.0 mi, two of them 2-bed homes and one of those on five "
                     "acres, so the ARV confidence is 1/5."),
    dict(key="spring-glen", address="4575 Spring Glen Dr", tier="Medium", tier_why=MEDIUM_TENANT_WHY, addons=[],
         distress=[("sold as-is", "physical / as-is"),
                   ("tenant-occupied; showings only with an accepted offer", "seller motivation"),
                   ("price drop $2,000 (11/24/2026)", "seller motivation")],
         documented=["Listing: tenant-occupied at $835/month month-to-month (estimated market rent $950); new "
                     "carpet and exterior paint; sold AS-IS; showings only with an accepted offer and proof of "
                     "funds; photos reflect pre-tenancy condition."]),
    dict(key="davis", address="1874 Davis Cir", tier="Medium", tier_why=MEDIUM_ROOF_WHY, addons=[ROOF_ADDON],
         distress=[("sold as-is, where-is", "physical / as-is")],
         documented=["Listing: sold AS-IS, WHERE-IS; call the listing agent for questions or to view. No "
                     "interior description and no updates are documented."]),
    dict(key="wolf-trail", address="3711 Wolf Trail Dr", tier="Medium", tier_why=MEDIUM_TENANT_WHY, addons=[],
         distress=[("tenant-occupied; drive-by only", "seller motivation"),
                   ("price drop $1,000 (Homes.com, undated)", "seller motivation")],
         documented=["Listing: tenant's rights - drive-by only, no sign on the property, no showings without an "
                     "accepted offer, do not disturb tenants. No interior description and no updates are "
                     "documented."]),
    dict(key="windermere-3615", address="3615 Windermere Rd", tier="Light", tier_why=LIGHT_WHY,
         addons=LIGHT_ROOF_HVAC,
         distress=[("price drop $5,000 (11/19/2026)", "seller motivation")],
         documented=["Listing: 1-car attached carport, functional single-level plan, 'bring your own updates'. "
                     "No updates are documented."]),
]


def lot_text(sqft):
    return f"{sqft / 43560:.2f} acre ({sqft:,} sq ft)" if sqft else "not captured"


def build(spec):
    f = FACTS[spec["address"]]
    agent, brokerage = f["agent"].rsplit(" / ", 1)
    mls = f["mls"]
    ptype = f["ptype"]
    condition = [f"{f['year_built']} build, {f['beds']} bed / {f['baths']:g} bath, {f['sqft']:,} sq ft, "
                 f"{lot_text(f['lot_sqft'])}; {ptype[0].lower() + ptype[1:]}."]
    condition += spec["documented"]
    condition.append("Roof, HVAC, plumbing and electrical ages are not disclosed and no permit history was "
                     "pulled; the interior was not inspected.")
    condition.append(f"Portal price history: {f['cuts']}. {f['dom']} days on the {f['dom_src']}.")
    condition.append(f"Listing text below: {f['desc_src']}.")
    if f.get("redfin_note"):
        condition.append(f["redfin_note"])
    if f.get("tax_note"):
        condition.append(f["tax_note"])
    condition.append(spec.get("verify_scope", VERIFY_SCOPE))
    return dict(
        key=spec["key"], address=spec["address"], zip="38128", latlon=(f["lat"], f["lon"]),
        ask=f["ask"], dom=f["dom"], dom_src=f["dom_src"],
        cuts=f["cuts"], cuts_n=f["cuts_n"], beds=f["beds"], baths=f["baths"], sqft=f["sqft"],
        sqft_src=f["sqft_src"], yb=f["year_built"], lot=lot_text(f["lot_sqft"]), ptype=ptype,
        apn=f.get("apn", "not captured"), zoning=f.get("zoning", "not captured"),
        mls=("MAAR MLS# " + mls) if mls.isdigit() else "REALTRACS #" + mls,
        source=f["portals"], agent=agent, brokerage=brokerage, phone=f["phone"], url=f["source"],
        remarks=['"' + f["desc"] + '"'], distress=spec["distress"], condition=condition,
        tier=spec["tier"], tier_why=spec["tier_why"], addons=spec["addons"],
        avm=0, avm_trusted=False, avm_note=AVM_NOTE, assessed=f.get("assessed"),
        assessed_label=f.get("assessed_label"), wedge_extra=spec.get("wedge_extra"),
        hook="I buy as-is in the Raleigh / Egypt area and can close in 14 days with no inspection and no repair "
             "requests.",
    )


SUBJECTS = [build(s) for s in SPECS]
for _s in SUBJECTS:
    _s["comps"] = comps_for(_s["latlon"])
    _s["two_bed_comps"] = two_bed_sales(_s)

# --------------------------------------------------------------------------- Stage 1 verification outcome
# Two of the 24 Stage 1 survivors did not reach Stage 2.
DROPS = [
    ("3044 Egypt Central Rd", "38128", 100000, "Gate 3 - built 1909",
     "Built 1909 (Redfin detail page); 3 bed / 2 bath, 1,639 sq ft on 1.46 acres with a large detached shop; "
     "'will require repairs and updates and is being sold as-is'; Michael French / Southern Middle Realty; "
     "REALTRACS #3525867",
     "Redfin detail page"),
    ("3353 Elk Point Dr", "38128", 107950, "Package-only - not purchasable separately",
     "'Owner is selling properties as a large package only and will not sell separately' - eight MLS listings "
     "offered at $906,000 (gross annual income $96,300, 7.2% cap); tenant at $895/month through March 2027; "
     "built 1972; 3 bed / 1 bath, 993 sq ft; Sondretta Green / Keller Williams; MLS# 10230496",
     "Redfin detail page"),
]

HEADER = ("*Portal snapshot 2026-12-08. Comps: the 101 single-family sales printed on the three 'Recently sold' "
          "pages for ZIP 38128 on Redfin (closed 2026-09-10 to 2026-12-07; Redfin would not accept a sold-date "
          "filter for this ZIP, so the pool is the page's own three-month window rather than the engine's six). "
          "Distances are haversine from the subject's coordinates to Census-geocoded comp addresses. "
          "Sq ft is the figure on the sale tile or in its text; where neither exists the +/-15% size rule is not "
          "applied. Template rebuilt from the directive's section list - see README_38128.md.*")

FILTERS_LINE = (
    "- **Filters not machine-checked:** comp age (year built) and turnkey condition. The sale tiles do not print "
    "a year built, and only the tiles on pages 1-2 carry listing text; where a tile's text describes condition it "
    "is printed against the row above. The +/-15% sq ft rule is applied where a size is published."
)


def annotate_comp_rows(txt):
    """Append the tile's condition text to the table row of each comp that has one."""
    out = []
    for line in txt.split("\n"):
        m = re.match(r"^\| \d+ \| ([^|]+?) \|", line)
        if m and m.group(1) in COMP_NOTES and line.rstrip().endswith("|"):
            line = line.rstrip()[:-1].rstrip() + " (note: " + COMP_NOTES[m.group(1)] + ") |"
        out.append(line)
    return "\n".join(out)


def wedge_text(s, r):
    floor = 85000 if s["beds"] == 2 else 75000
    hist = f"History: {s['cuts']}; {s['dom']} days on the market."
    if r["verdict"] == "NO DEAL - NO COMPS":
        base = (f"No qualifying closed sale lies within 1.0 mi of the subject in the 38128 three-month pool, so "
                f"there is no ARV to underwrite against and no formula-supported offer. {hist}")
    elif r["verdict"] == "NO DEAL - GATE 2":
        base = (f"The five nearest qualifying sales put the ARV at {money(r['arv'])}, below the {money(floor)} "
                f"Gate 2 floor for a {s['beds']}-bed, so the file is out of the buy box before the offer math. "
                f"The seller is asking {money(s['ask'])}, which is {s['ask'] / r['arv']:.0%} of that ARV. {hist}")
    elif r["mao"] <= 0:
        base = (f"At {money(s['ask'])} the formula leaves {money(r['mao'])}: 70% of the {money(r['arv'])} comp ARV "
                f"({money(r['arv'] * 0.70)}) does not cover the {money(r['rehab'])} rehab budget and the $10,000 "
                f"fee. Even at a zero offer the file only works if the ARV is higher than the nearest sales say. "
                f"{hist}")
    else:
        base = (f"At {money(s['ask'])} the formula allows {money(r['mao'])} ({r['mao_pct_list']:.0%} of list) and "
                f"an anchor of {money(r['anchor'])} at {s['dom']} days, on a {money(r['arv'])} comp ARV "
                f"(confidence {r['conf']}/5). The seller would have to take about "
                f"{r['mao'] / s['ask'] * 100:.0f} cents on the dollar. {hist}")
    return base + (" " + s["wedge_extra"] if s.get("wedge_extra") else "")


def breakeven_arv(s, r, share=1.0):
    """The ARV at which MAO equals `share` of the list price."""
    return (share * s["ask"] + r["rehab"] + U.FEE) / 0.70


def no_comps_math(s, r):
    """Replaces the offer-math and sensitivity tables when no comp qualifies."""
    near = [x for x in r["rows"] if x["dist"] <= 1.0]
    parts = []
    for x in near:
        size = f"{x['sqft']:,} sq ft" if x["sqft"] else "no size printed"
        parts.append(f"{x['name']} ({x['beds']}-bed, {size}, {money(x['price'])}, {x['dist']:.2f} mi; excluded: "
                     f"{'; '.join(x['reasons'])})")
    same_bed = [x for x in r["rows"] if x["beds"] == s["beds"] and not x["exclude"]]
    nearest = min(same_bed, key=lambda x: x["dist"]) if same_bed else None
    lim = (f"The 38128 pool holds {len(near)} sale{'s' if len(near) != 1 else ''} within 1.0 mi: "
           + "; ".join(parts) + ". ")
    if nearest:
        lim += (f"The nearest {s['beds']}-bed pool sale of any size is {nearest['name']} at "
                f"{nearest['dist']:.2f} mi ({money(nearest['price'])}). ")
    lim += "The rule's radius is 1.0 mi, so no ARV can be established from this ZIP's three-month pool."
    return (f"**Offer math**\n\nNo offer math: without an ARV the 70% rule cannot be applied, so there is no "
            f"target buy-in, no MAO and no anchor. The rehab budget above is the tier estimate only.\n\n"
            f"For reference, at the {money(s['ask'])} list price the formula would break even at an ARV of "
            f"{money(breakeven_arv(s, r))} and would reach the 40% MARGINAL floor at "
            f"{money(breakeven_arv(s, r, 0.40))}.\n\n**Pool limitation.** {lim}\n")


def no_comps_script(s):
    return ("> **Do not send.** There is no ARV, so there is no formula-supported offer.\n\n"
            "No script is issued for this file. Re-underwrite it if a qualifying "
            f"{s['beds']}-bed sale closes within 1.0 mi, or if a wider pool (the neighbouring ZIP codes) is "
            "allowed for this subject.\n")


def dossier_38128(s, r):
    """The 13-ZIP dossier template with the provenance lines corrected for this run."""
    txt = U.dossier(s, r)
    txt = re.sub(r"\*Portal snapshot .*?see README\.\*", HEADER, txt, count=1)
    txt = re.sub(r"- \*\*Filters not verifiable from the data:\*\*.*?published\.", FILTERS_LINE, txt, count=1)
    txt = annotate_comp_rows(txt)
    if s["beds"] == 2:
        txt = txt.replace(f"{len(s['two_bed_comps'])} two-bed sales within 1.0 mi / 6 mo (>=3)",
                          two_bed_gate_text(s), 1)
    # No portal AVM exists for this run, so its sensitivity row is dropped.
    txt = re.sub(r"^\| Portal AVM as ARV \|.*\n", "", txt, flags=re.M)
    # The engine words the county-appraisal lines for a county figure; this run has one Zillow figure instead.
    if s.get("assessed"):
        lbl = s.get("assessed_label") or "County appraised value"
        direction = "above" if s["assessed"] > r["arv"] else "below"
        txt = txt.replace("County appraised value as ARV", f"{lbl} as ARV")
        txt = txt.replace("- **County appraised value (2025 assessment / 0.25):**", f"- **{lbl}:**")
        txt = re.sub(r"county appraised value is (\d+%) below the comp median",
                     lambda m: f"{lbl} is {m.group(1)} {direction} the comp median", txt)

    if r["verdict"] == "NO DEAL - NO COMPS":
        txt = txt.replace("| $0 (comp median $0 +0%) | **FAIL** |",
                          "| no qualifying comp within 1.0 mi - ARV not established | **FAIL** |")
        txt = txt.replace("- **ARV: $0**  **[ARV CONFIDENCE: 1/5]**",
                          "- **ARV: not established** - no qualifying closed sale within 1.0 mi")
        txt = txt.replace("- **Confidence notes:** comp set is tight and verified",
                          "- **Confidence notes:** not applicable - there is no comp set")
        i = txt.index("**Offer math**")
        j = txt.index("### DEAL CONTACT")
        txt = txt[:i] + no_comps_math(s, r) + "\n" + txt[j:]
        k = txt.index("### READY-TO-SEND OUTREACH SCRIPT")
        txt = txt[:k] + "### READY-TO-SEND OUTREACH SCRIPT\n\n" + no_comps_script(s)
        return txt

    if r["verdict"] == "MARGINAL":
        # The engine labels this figure "Breakeven ARV at the list price", but the formula it uses
        # ((0.70 x ask + rehab + fee) / 0.70) is the ARV at which MAO reaches 70% of list - the VIABLE
        # threshold. Relabelled here; the published dossiers keep the engine's wording.
        viable = (0.70 * s["ask"] + r["rehab"] + U.FEE) / 0.70
        m = re.search(r"^Breakeven ARV at the list price: .*\n", txt, flags=re.M)
        txt = txt[:m.start()] + (
            f"ARV needed for a VIABLE verdict (MAO at 70% of the {money(s['ask'])} list): {money(viable)}. "
            f"ARV at which the formula would cover the full list price: {money(breakeven_arv(s, r))}. "
            f"The spread only exists if the ARV holds and the rehab comes in at or below the budget.\n"
        ) + txt[m.end():]

    extra = []
    if r["verdict"] != "MARGINAL":
        extra.append(f"Breakeven ARV at the list price: {money(breakeven_arv(s, r))} (0.70 x ARV - "
                     f"{money(r['rehab'])} rehab - $10,000 = the {money(s['ask'])} list). The file only reaches "
                     f"the 40% MARGINAL floor at an ARV of {money(breakeven_arv(s, r, 0.40))}.")
    if s["key"] == "royal-wood":
        near = min(r["rows"], key=lambda x: x["dist"])
        mao = near["price"] * 0.70 - r["rehab"] - U.FEE
        txt = txt.replace("| Comp ARV, heavy rehab + add-ons |",
                          f"| Nearest sale as ARV ({near['name']}, {near['dist']:.2f} mi) | {money(near['price'])} "
                          f"| {money(r['rehab'])} | {money(mao)} |\n| Comp ARV, heavy rehab + add-ons |", 1)
        extra.append(f"The nearest sale is {near['name']} at {money(near['price'])} ({near['dist']:.2f} mi, "
                     f"closed {near['sold']}). Used as the ARV it would allow {money(mao)}, "
                     f"{mao / s['ask']:.0%} of the list price. The rule's answer is the five-nearest median, so "
                     f"the verdict stands; the row is here because that sale is the strongest single data point "
                     f"in the file.")
    if extra:
        anchor_line = "| Comp ARV, heavy rehab + add-ons |"
        i = txt.index(anchor_line)
        j = txt.index("\n", i) + 1
        txt = txt[:j] + "\n" + "\n\n".join(extra) + "\n" + txt[j:]
    if r["verdict"].startswith("NO DEAL") and r["mao"] > 0:
        guard = (f"> **Do not send.** The verdict is {r['verdict']}: the formula's maximum is {money(r['mao'])} "
                 f"({r['mao_pct_list']:.0%} of the {money(s['ask'])} list). The script is here so the file is "
                 "complete, not because the numbers support an offer at this price.\n\n")
        subj = f"**Subject:** Cash, as-is, 14-day close - {s['address']}"
        txt = txt.replace(subj, guard + subj, 1)
    if r["verdict"] == "MARGINAL" and r["conf"] <= 2:
        guard = (f"> **Caution.** The ARV confidence is {r['conf']}/5. Do not send an offer at the anchor until "
                 "the ARV is re-underwritten on a tighter comp set.\n\n")
        subj = f"**Subject:** Cash, as-is, 14-day close - {s['address']}"
        txt = txt.replace(subj, guard + subj, 1)
    return txt


def main():
    ddir = os.path.join(HERE, "dossiers_38128")
    os.makedirs(ddir, exist_ok=True)
    results = []
    for s in SUBJECTS:
        r = U.underwrite(s)
        if not r["used"]:
            r["verdict"] = "NO DEAL - NO COMPS"
            r["verdict_line"] = ("No qualifying closed sale within 1.0 mi in the 38128 three-month pool, so the "
                                 "ARV cannot be established. The file is closed rather than underwritten on an "
                                 "assumed ARV.")
        elif s["beds"] == 2 and len(s["two_bed_comps"]) < 3:
            r["verdict_line"] += (" Gate 1 also fails: no two-bed sale of $85,000 or more lies within 1.0 mi of "
                                  "the subject (>=3 required).")
        s["wedge"] = wedge_text(s, r)
        results.append((s, r))

    order = {"VIABLE": 0, "MARGINAL": 1, "NO DEAL": 2, "NO DEAL - GATE 2": 2, "NO DEAL - NO COMPS": 3}
    results.sort(key=lambda x: (order.get(x[1]["verdict"], 3), -x[1]["mao"]))

    with open(os.path.join(HERE, "stage2_38128_underwriting.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["address", "zip", "ask", "dom", "beds", "baths", "sqft", "year_built", "comps_used",
                    "radius_mi", "comp_median", "spec_adj", "arv", "arv_confidence", "portal_avm",
                    "rehab_tier", "rehab_base", "rehab_addons", "rehab_total", "target_buy_in", "mao",
                    "anchor", "anchor_pct", "mao_pct_of_list", "verdict"])
        for s, r in results:
            if r["used"]:
                w.writerow([s["address"], s["zip"], s["ask"], s["dom"], s["beds"], s["baths"], s["sqft"], s["yb"],
                            len(r["used"]), r["radius"], round(r["med"]), f"{r['adj']:+.0%}", r["arv"], r["conf"],
                            "n/a", s["tier"], r["base"], r["addons"], r["rehab"], round(r["cap"]), round(r["mao"]),
                            round(r["anchor"]), f"{r['anchor_pct']:.1%}", f"{r['mao_pct_list']:.0%}",
                            r["verdict"]])
            else:
                w.writerow([s["address"], s["zip"], s["ask"], s["dom"], s["beds"], s["baths"], s["sqft"], s["yb"],
                            0, r["radius"], "", "", "", "", "n/a", s["tier"], r["base"], r["addons"], r["rehab"],
                            "", "", "", "", "", r["verdict"]])

    for fn in os.listdir(ddir):
        if fn.endswith(".md"):
            os.remove(os.path.join(ddir, fn))
    for i, (s, r) in enumerate(results, 1):
        slug = s["address"].lower().replace(" ", "-")
        with open(os.path.join(ddir, f"{i:02d}-{slug}.md"), "w") as f:
            f.write(dossier_38128(s, r))

    with open(os.path.join(HERE, "verified_38128_candidates.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["address", "zip", "ask", "beds", "baths", "sqft", "year_built", "dom", "status",
                    "stage2_verdict", "arv", "mao", "evidence"])
        for s, r in results:
            status = "PASSED - dossier issued" if r["used"] else "PASSED - dossier issued (no comps; not priced)"
            w.writerow([s["address"], s["zip"], s["ask"], s["beds"], s["baths"], s["sqft"], s["yb"], s["dom"],
                        status, r["verdict"], r["arv"] if r["used"] else "",
                        round(r["mao"]) if r["used"] else "", s["url"]])

    with open(os.path.join(HERE, "verification_38128_drops.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["address", "zip", "ask_at_verification", "drop_reason", "evidence", "source"])
        for d in DROPS:
            w.writerow(d)

    print(f"{'ADDRESS':24s} {'ASK':>9s} {'COMPS':>5s} {'RAD':>4s} {'ARV':>9s} {'CONF':>4s} {'REHAB':>9s} "
          f"{'MAO':>9s} {'ANCHOR':>9s} {'MAO/LIST':>8s}  VERDICT")
    for s, r in results:
        if r["used"]:
            print(f"{s['address']:24s} {money(s['ask']):>9s} {len(r['used']):>5d} {r['radius']:>4.1f} "
                  f"{money(r['arv']):>9s} {r['conf']:>4d} {money(r['rehab']):>9s} {money(r['mao']):>9s} "
                  f"{(money(r['anchor']) if r['anchor'] else '-'):>9s} {r['mao_pct_list']:>7.0%}  {r['verdict']}")
        else:
            print(f"{s['address']:24s} {money(s['ask']):>9s} {0:>5d} {r['radius']:>4.1f} {'n/a':>9s} {'-':>4s} "
                  f"{money(r['rehab']):>9s} {'n/a':>9s} {'-':>9s} {'-':>8s}  {r['verdict']}")
    print()
    for s, r in results:
        print(f"--- {s['address']} ({s['tier']}, {s['beds']}bd/{s['baths']:g}ba, {s['sqft']:,} sf) ---")
        print("   used: " + "; ".join(f"{c['name']} {money(c['price'])} ({c['dist']:.2f} mi, "
                                       f"{c['beds']}/{c['baths']:g}, {c['sqft'] or '-'} sf, {c['sold']})"
                                       for c in r["used"]))
        print(f"   spec adj {r['adj']:+.0%} {r['adj_notes']} | conf notes: {r['conf_notes']}")
        for lbl, a, rh, m in r["sens"]:
            if lbl == "Portal AVM as ARV":
                continue
            print(f"   {lbl:44s} ARV {money(a):>9s}  rehab {money(rh):>8s}  MAO {money(m):>9s}")


if __name__ == "__main__":
    main()
