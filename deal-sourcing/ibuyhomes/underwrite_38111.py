#!/usr/bin/env python3
"""IBUYHOMES Apex Acquisitions Engine - Stage 2 for ZIP 38111 (list price <= $125,000).

Portal snapshot: 2026-12-08.

This module reuses the engine in underwrite.py (analyse / underwrite / dossier)
and writes only to the *_38111 outputs, so the published 13-ZIP Stage 2 files
(stage2_underwriting.csv, verified_candidates.csv, verification_drops.csv,
dossiers/) are left exactly as committed.

Comps: the Redfin AVM comparable-sales endpoint and the Redfin autocomplete
endpoint were both unreachable on 2026-12-08, so every comp here is a closed
sale printed in the "Nearby comparable homes" block of a 38111 subject's Redfin
detail page (plus, for the 38117 sales around Leatherwood, the comps already
verified for the 13-ZIP run). Distances are haversine from the Redfin subject
coordinates to Census-geocoded comp addresses (Public_AR_Current benchmark).
The same method as the 13-ZIP run is applied unchanged.
"""
import csv
import datetime as dt
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import underwrite as U  # noqa: E402
import comps_38111  # noqa: E402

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
    ("3444 Hester Ave", "2026-10-29", 80000, 2, 1.0, 811, 35.090171128771, -89.947458947045,
     "Redfin detail: 3460 Kirby, 1541 Hope"),
    ("1032 Parkland Rd", "2026-05-05", 85000, 3, 1.0, None, 35.103149561567, -89.953526519085,
     "Redfin detail: 3460 Kirby"),
    ("1557 Hope St", "2026-09-09", 135000, 3, 2.0, 993, 35.08858836057, -89.947501248378,
     "Redfin detail: 3460 Kirby, 3875 Fizer"),
    ("2061 Pendleton St", "2026-04-03", 65750, 2, 1.0, None, 35.089053901572, -89.97048412321,
     "Redfin detail: 3460 Kirby"),
    ("1068 Mt Vernon Rd", "2026-07-27", 68500, 2, 1.0, None, 35.10246046231, -89.951142968471,
     "Redfin detail: 3460 Kirby"),
    ("3767 Mandalay Dr", "2026-07-10", 125000, 3, 1.5, 1116, 35.085496710743, -89.937062740913,
     "Redfin detail: 3460 Kirby, 3875 Fizer, 4303 Leatherwood"),
    ("1717 Robin Hood Ln", "2026-08-19", 60000, 2, 1.0, None, 35.084651031193, -89.939553995496,
     "Redfin detail: 1541 Hope"),
    ("1536 Catalina St", "2026-05-29", 105000, 3, 1.0, None, 35.090288810726, -89.943801168948,
     "Redfin detail: 1541 Hope"),
    ("3391 Hadley Rd", "2026-08-26", 71000, 2, 1.0, None, 35.105734331994, -89.949549853658,
     "Redfin detail: 1541 Hope"),
    ("1699 Mary Dr", "2026-08-11", 80000, 2, 1.0, 882, 35.084923077247, -89.943279167992,
     "Redfin detail: 1541 Hope"),
    ("1117 Railton Rd", "2026-11-11", 76292, 3, 1.0, None, 35.101289762414, -89.950200572983,
     "Redfin detail: 1541 Hope"),
    ("1110 Robin Hood Ln", "2026-02-27", 105000, 2, 1.0, 881, 35.101671356873, -89.939686838922,
     "Redfin detail: 3875 Fizer, 3503 Wilshire"),
    ("1521 Hope St", "2026-04-30", 91000, 2, 1.0, 1101, 35.090448121807, -89.948433888651,
     "Redfin detail: 3673 S Deerwood"),
    ("1300 Tyne St", "2026-10-27", 80000, 4, 1.0, None, 35.096488359964, -89.940469290845,
     "Redfin detail: 3673 S Deerwood"),
    ("1018 Goodman St", "2026-10-20", 115000, 3, 1.0, 925, 35.103885353682, -89.934631116713,
     "Redfin detail: 3875 Fizer, 3503 Wilshire"),
    ("4021 Southlawn Ave", "2026-05-26", 116900, 3, 1.5, None, 35.098071851623, -89.928343261086,
     "Redfin detail: 3875 Fizer"),
    ("3621 Vanuys Rd", "2026-09-11", 116900, 3, 1.5, None, 35.101098506371, -89.941820256392,
     "Redfin detail: 3875 Fizer, 3673 S Deerwood, 3503 Wilshire"),
    ("3531 Fawn Cv", "2026-04-30", 95500, 4, 2.0, 1591, 35.096510910821, -89.944304022422,
     "Redfin detail: 3673 S Deerwood"),
    ("3671 Barron Ave", "2026-07-30", 160000, 4, 2.0, None, 35.097206538958, -89.940440694204,
     "Redfin detail: 3673 S Deerwood"),
    ("4055 Kimball Ave", "2026-09-16", 85000, 3, 2.0, None, 35.092511320535, -89.927210132444,
     "Redfin detail: 3673 S Deerwood"),
    ("3325 Douglass Ave", "2026-08-24", 107500, 2, 1.0, None, 35.109269900261, -89.95138605478,
     "Redfin detail: 3503 Wilshire"),
    ("1120 Parkland Rd", "2026-06-30", 120000, 2, 1.0, None, 35.101421426487, -89.953604206149,
     "Redfin detail: 3503 Wilshire"),
    ("3530 Wilshire Rd", "2026-03-06", 106500, 3, 1.0, None, 35.102320236754, -89.945036685987,
     "Redfin detail: 3503 Wilshire"),
    ("1284 Merrycrest Dr", "2026-10-08", 115000, 3, 1.0, None, 35.097359130036, -89.919320523538,
     "Redfin detail: 3859 Fizer"),
    ("3648 Miami Cv", "2026-04-17", 140000, 3, 1.0, None, 35.089637250778, -89.941383228591,
     "Redfin detail: 3859 Fizer"),
    ("3844 Wilshire Rd", "2026-11-16", 178000, 4, 2.0, 2156, 35.101653972587, -89.935102814703,
     "Redfin detail: 3859 Fizer"),
    ("4230 Cherrydale Ave", "2026-10-22", 127660, 3, 1.0, None, 35.095373350234, -89.921151098549,
     "Redfin detail: 4084 Wildwood, 4303 Leatherwood"),
    ("4242 Fredericks Ave", "2026-06-23", 87000, 3, 2.0, 1402, 35.09382039715, -89.920427793059,
     "Redfin detail: 4084 Wildwood"),
    ("3811 S Goodman Cir", "2026-05-29", 174900, 4, 2.0, 1765, 35.097623703734, -89.935300413972,
     "Redfin detail: 4084 Wildwood"),
    ("4347 Rhodes Ave", "2026-09-02", 210000, 3, 2.0, None, 35.095574077076, -89.916969436968,
     "Redfin detail: 4084 Wildwood"),
    ("1381 Oak Ridge Dr", "2026-08-06", 110000, 3, 1.0, 1207, 35.09426505188, -89.923572854505,
     "Redfin detail: 4084 Wildwood, 4303 Leatherwood"),
    ("1224 Oak Ridge Dr", "2026-04-02", 110000, 3, 1.5, 1231, 35.098263047116, -89.923315955848,
     "Redfin detail: 4084 Wildwood"),
    ("1744 Tahiti Ln", "2026-08-31", 115000, 4, 1.0, None, 35.0840092, -89.9098929,
     "Redfin detail: 4303 Leatherwood; 13-ZIP run"),
    ("4059 New Willow Rd", "2026-08-31", 120000, 2, 1.0, None, 35.086461006432, -89.925703491321,
     "Redfin detail: 4303 Leatherwood"),
    ("1282 Marcia Rd", "2026-11-18", 154000, 2, 1.0, None, 35.0966874, -89.9043193,
     "Redfin detail: 4303 Leatherwood; 13-ZIP run"),
    ("4564 Verne Rd", "2026-09-02", 195000, 2, 1.0, None, 35.0937295, -89.9098474,
     "13-ZIP run (Sea Isle file)"),
    ("4545 Flamingo Rd", "2026-09-18", 179000, 2, 1.0, 906, 35.095796671322, -89.910818218391,
     "13-ZIP run (Sea Isle file)"),
    ("4651 Flamingo Dr", "2026-09-02", 162000, 3, 1.0, None, 35.0963212, -89.9070703,
     "13-ZIP run (Sea Isle file)"),
    ("1494 Raymore Rd", "2026-07-02", 159000, 3, 1.0, 981, 35.089855755081, -89.902366750394,
     "13-ZIP run (Sea Isle file)"),
    ("4545 Amboy Dr", "2026-08-04", 220000, 3, 1.0, None, 35.0945606, -89.9104827,
     "13-ZIP run (Sea Isle file)"),
    ("4624 Leatherwood Rd", "2026-09-30", 158800, 3, 1.0, 1083, 35.0868925, -89.907825,
     "13-ZIP run (Sea Isle file)"),
    ("1208 Perkins Ter", "2026-07-16", 187000, 3, 1.0, 1038, 35.0987225, -89.9086391,
     "13-ZIP run (Sea Isle file)"),
    ("1524 Cranford Rd", "2026-07-02", 120000, 3, 2.0, None, 35.089270218093, -89.898161866165,
     "13-ZIP run (Sea Isle file)"),
    ("1570 Dearing Rd", "2026-05-22", 175000, 3, 1.0, None, 35.0887851, -89.9057493,
     "13-ZIP run (Sea Isle file)"),
]


# comps_38111.py is the verbatim record of the captured sales; POOL only adds the provenance label.
assert {c[0]: tuple(c[:8]) for c in POOL} == {c[0]: tuple(c) for c in comps_38111.COMPS}, \
    "underwrite_38111.POOL and comps_38111.COMPS disagree"


def comps_for(latlon):
    """Every pooled sale within POOL_RADIUS of the subject, nearest first."""
    rows = [C(n, s, p, b, ba, sq, la, lo, src=src)
            for (n, s, p, b, ba, sq, la, lo, src) in POOL
            if hav(latlon, (la, lo)) <= POOL_RADIUS]
    return sorted(rows, key=lambda c: hav(latlon, c["latlon"]))


SUBJECTS = [
    dict(
        key="leatherwood", address="4303 Leatherwood Ave", zip="38111", latlon=(35.0867638, -89.9185169),
        ask=115000, dom=56, dom_src="Redfin; listed 10/13/2026 = 56 calendar days",
        cuts="1 cut, $10,000 (listed 10/13/2026 at $125,000 > $115,000; Zillow dates the cut 11/23/2026)",
        cuts_n=1, beds=2, baths=1.0, sqft=1212, sqft_src="Redfin public record", yb=1955,
        lot="10,200 sq ft public record (60 x 170 ft); listing card 10,018 sq ft",
        ptype="Single-family detached (brick veneer, 1-story)",
        apn="058157 00010", zoning="R-6", mls="MAAR MLS# 10232310",
        source="Zillow (Agent Listed) + Redfin", agent="Jessica Brown",
        brokerage="REMAX Experts", phone="not published on the portal",
        url="https://www.redfin.com/TN/Memphis/4303-Leatherwood-Ave-38111/home/87680654",
        remarks=['"No showings. Great home in great condition - tenant occupied, do not disturb tenants. '
                 '2 bedroom plus office or 3rd bedroom (laundry is located in this room also)."',
                 '"New paint & miniblinds - 2026. In 2017 the following items were done: AC unit, exterior paint, '
                 'storm doors, ... 30 yr roof, new furnace, updated electrical, new kitchen faucet & sink, '
                 'new laundry hookups ... new toilets, new lights in & out, new outlets, switches ..."',
                 '2019 listing (sold 11/8/2019 at $84,500): "Recently-renovated all-brick 3 bedroom, 1 bathroom '
                 'brick home ... new roof, new air conditioning condenser, updated kitchen and bathrooms, updated '
                 'electrical fixtures ... Recently rented for $850/month."'],
        distress=[("price drop", "seller motivation")],
        condition=["2017 capital work per the listing: 30-year roof, new furnace, new AC unit, updated electrical, "
                   "kitchen and bath fixtures; 2026 paint and miniblinds. The listing calls the home in great condition.",
                   "Tenant occupied with no showings - the interior cannot be verified first-hand, and the 2017 work "
                   "is seller-disclosed only (no roof or HVAC permit surfaced on the public-record tab).",
                   "Bed count conflict: the listing says 2 bedrooms plus an office/3rd bedroom; the public record and "
                   "the 2019 listing say 3 bedrooms. Underwritten as a 2-bed, which applies the stricter $85,000 ARV "
                   "floor and the two-bed comp requirement.",
                   "Year renovated 1971 (public record); 2025 tax $1,431 on a $27,150 assessment "
                   "(Shelby County 25% ratio => county appraised value ~$108,600).",
                   "Prior sales: 11/8/2019 $84,500 (after the 2017 renovation); 9/15/2017 $74,000; 9/30/1975 $18,950.",
                   "Bed-count sensitivity: as a 3-bed (public record) a 4-bed sale enters the comp set and the ARV falls - "
                   "see the sensitivity block below."],
        tier="Light", tier_why="Roof, furnace, AC and electrical are documented 2017 work and the listing calls the "
                               "home in great condition - cosmetic scope only.",
        addons=[],
        avm=110675, avm_trusted=True,
        avm_note="Redfin Estimate $110,675, inside its own comp range ($110,000-$154,000).",
        assessed=108600,
        two_bed_comps=["4059 New Willow Rd", "4564 Verne Rd", "4545 Flamingo Rd"],
        wedge="The seller has a tenant in place and will not allow showings, which is why a financeable, updated brick "
              "house sat 56 days and then took a $10,000 cut. Retail buyers will not waive an inspection on a house "
              "they cannot see. The wedge is that we do not need to see it: the 2017 roof, furnace, AC and electrical "
              "are documented, the county appraised value is $108,600, and we can underwrite the lease instead of the "
              "interior. The obstacle is the price - the formula supports a mid-$40s number against a $115,000 list, "
              "and the five nearest qualifying sales range from $110,000 to $210,000.",
        hook="I buy tenant-occupied properties without disturbing the tenant - no showings, no inspection, 14-day "
             "close, and I will honour the lease.",
    ),
    dict(
        key="fizer-3875", address="3875 Fizer Ave", zip="38111", latlon=(35.0955092, -89.9335061),
        ask=74900, dom=95, dom_src="Redfin; listed 9/4/2026 = 95 calendar days",
        cuts="4 cuts, $40,000 total ($114,900 on 9/4 > $94,900 on 10/6 > $89,900 on 10/29 > $74,900 on 11/19/2026; the 9/25 row was truncated in the capture, so $99,900 is the balance of the $40,000 total)",
        cuts_n=4, beds=3, baths=2.0, sqft=1085, sqft_src="Redfin public record", yb=1993,
        lot="9,147 sq ft (0.21 ac); public record 50 x 186 ft", ptype="Single-family detached (brick veneer ranch, 1-story)",
        apn="058075 00200", zoning="R-6", mls="MAAR MLS# 10229855",
        source="Zillow (Agent Listed) + Redfin + Homes.com", agent="Michelle Woodland-Lidster",
        brokerage="Mainstay Brokerage, LLC", phone="not published on the portal",
        url="https://www.redfin.com/TN/Memphis/3875-Fizer-Ave-38111/home/87679449",
        remarks=['"Step inside this charming 1-story home and discover all the potential it has to offer! ... plenty of '
                 'opportunity to add your personal touches ... Full of character and possibilities, this cute home is '
                 'ready for its next chapter."'],
        distress=[("price drop x4", "seller motivation")],
        condition=["1993 brick-veneer ranch, 3 bedrooms / 2 baths, five rooms, vinyl flooring throughout, living and "
                   "dining combined with the kitchen, central heating and air, driveway/pad, 0.21-acre lot.",
                   "No roof or HVAC disclosure and no permits on the public-record tab - at 33 years old both are "
                   "carried as add-ons.",
                   "2025 tax $1,523 on a $28,900 assessment (county appraised value ~$115,600).",
                   "The prior-sale block on this page is identical to 3859 Fizer Ave's (same three dates and "
                   "prices) and may be a portal carry-over, so it is not used here.",
                   "Four cuts in eleven weeks took the list from $114,900 to $74,900. Redfin offer insights: $74,910 "
                   "and above is a 'strong offer'."],
        tier="Light", tier_why="No as-is language, so the light tier applies - but four cuts in eleven weeks, a list "
                               "$30,000 below the same builder's 1993 ranch two doors away, and a Redfin Estimate 33%-48% below its "
                               "own comps all say the condition may be worse than the copy implies. Re-run at the "
                               "medium tier ($48,825 base) before offering.",
        addons=[("Roof replacement", 10000, "1993 build, age not disclosed, no permit"),
                ("Full HVAC", 9000, "1993 build, age not disclosed, no permit")],
        avm=70289, avm_trusted=False,
        avm_note="Redfin Estimate $70,289 is 33%-48% below every one of its own six comps ($105,000-$135,000); the "
                 "$74,900 list and the 2022 sale at $85,000 are the likely anchors. Treated as unreliable, not as a cap.",
        assessed=115600,
        wedge="Four cuts and $40,000 in eleven weeks is the strongest motivation signal in this ZIP, and the house is "
              "still unsold at 95 days. The seller has already conceded that $114,900 was wrong. The wedge is that we "
              "can be the last stop: a number in the low $20s, a 14-day close, no inspection. The obstacle is the "
              "condition question - if the interior is worse than the light tier assumes, the formula supports under "
              "$9,000, so the first conversation has to be about what the house needs, not about the price.",
        hook="I can close in 14 days, as-is, with no inspection and no repair requests.",
    ),
    dict(
        key="fizer-3859", address="3859 Fizer Ave", zip="38111", latlon=(35.0955281, -89.9339986),
        ask=104900, dom=137, dom_src="Redfin; listed 7/24/2026 = 137 calendar days",
        cuts="1 cut, $10,000 (listed 7/24/2026 at $114,900 > $104,900; Zillow dates the cut 11/19/2026)",
        cuts_n=1, beds=3, baths=2.0, sqft=1050, sqft_src="Redfin public record", yb=1993,
        lot="9,302 sq ft (50 x 186 ft)", ptype="Single-family detached (brick veneer ranch, 1-story)",
        apn="058075 00197", zoning="R-6", mls="MAAR MLS# 10226872",
        source="Zillow (Agent Listed) + Redfin", agent="Carl Purifoy",
        brokerage="Trelora Realty", phone="not published on the portal",
        url="https://www.redfin.com/TN/Memphis/3859-Fizer-Ave-38111/home/87679440",
        remarks=['"Charming 3-bedroom, 2-bath brick home situated on a spacious corner lot in East Memphis. This '
                 'well-maintained residence offers hardwood flooring, a functional layout, a bright living area, an '
                 'eat-in kitchen, and a large backyard..."'],
        distress=[("price drop", "seller motivation")],
        condition=["1993 brick-veneer ranch, 3 bedrooms / 2 baths (primary bath with separate shower and whirlpool "
                   "tub), hardwood in the bedrooms, vinyl elsewhere, one fireplace, central heating and cooling.",
                   "No roof or HVAC disclosure and no permits on the public-record tab - at 33 years old both are "
                   "carried as add-ons.",
                   "2025 tax $1,505 on a $28,550 assessment (county appraised value ~$114,200).",
                   "Prior sales: 2022 $85,000; 2005 $48,800.",
                   "137 days on market with a single $10,000 cut three weeks before the snapshot. Redfin offer "
                   "above is a 'strong offer'."],
        tier="Light", tier_why="No as-is language and the listing calls the home well-maintained; no updates are "
                               "documented, so the roof and HVAC are carried as add-ons.",
        addons=[("Roof replacement", 10000, "1993 build, age not disclosed, no permit"),
                ("Full HVAC", 9000, "1993 build, age not disclosed, no permit")],
        avm=97137, avm_trusted=False,
        avm_note="Redfin Estimate $97,137 is below every one of its own six comps ($115,000-$178,000) and sits between "
                 "the 2022 sale ($85,000) and the comp set. Treated as unreliable, not as a cap.",
        assessed=114200,
        wedge="It is the longest-sitting listing in the set at 137 days, and the seller has cut only once - they are "
              "testing the market, not chasing it. The wedge is patience plus a clean close: a 1993 brick ranch that "
              "needs a roof and an HVAC, bought by someone who will not ask for either. The obstacle is the list - "
              "the formula supports roughly 30 cents on the dollar, and the same builder's 1993 ranch two doors away is already "
              "at $74,900.",
        hook="I buy in Barron Manor as-is and can close in 14 days with no financing contingency and no inspection.",
    ),
    dict(
        key="wilshire", address="3503 Wilshire Rd", zip="38111", latlon=(35.1021206, -89.9459776),
        ask=79900, dom=89, dom_src="Redfin counter; first listed 6/22/2026 = 169 calendar days",
        cuts="4 cuts, $30,000 total (listed 6/22/2026 at $109,900 > $79,900; the last $5,000 cut is dated 12/4/2026 on Zillow; the intermediate steps were not retained)",
        cuts_n=4, beds=3, baths=2.0, sqft=1032, sqft_src="Redfin public record (Zillow/Homes 1,045)", yb=1950,
        lot="6,969 sq ft (Zillow); public record 44 x 137 ft",
        ptype="Single-family detached (1-story traditional, corner lot)",
        apn="058044 00001", zoning="RU-1", mls="MAAR MLS# 10224509",
        source="Zillow (Agent Listed) + Redfin + Homes.com", agent="LaQuita Jordan",
        brokerage="Trelora Realty", phone="not published on the portal",
        url="https://www.redfin.com/TN/Memphis/3503-Wilshire-Rd-38111/home/60704439",
        remarks=['"List price was lowered by $5K"; "Seller is aware HVAC unit is missing"; partially finished basement; '
                 '1,032 sq ft (Redfin).',
                 '"Traditional single-story residential home situated on a prominent corner lot within the Eastside '
                 'subdivision ... forced-air heating configuration and central cooling ..." (Zillow)',
                 '2021 listing (sold 9/22/2021 at $90,000): "DO NOT DISTURB TENANT~DRIVE-BY SHOWINGS ONLY ... Tenant '
                 'on Month-to-Month~Rent is $725/mo. ... Long Term Tenant ... Tenant will stay at property"'],
        distress=[("price drop x4", "seller motivation")],
        condition=["1950 1-story, 3 bedrooms on the lower level, 2 full baths, part hardwood / part carpet, forced-air "
                   "central heat, window-unit cooling, gas water heater, partially finished basement, "
                   "composition-shingle roof, wood/composition siding, driveway/pad.",
                   "The listing discloses that the central HVAC unit is missing - a full replacement is carried as an "
                   "add-on. Roof age is not disclosed and there is no roof permit; the only permit on the public-record "
                   "tab is a 5/14/2026 residential mechanical permit (final).",
                   "Sq ft conflict: 1,045 (Zillow/Homes) vs 1,032 (remarks and public record). Underwritten at 1,032.",
                   "2025 tax $1,067 on a $20,250 assessment (county appraised value ~$81,000).",
                   "Prior sale: 9/22/2021 $90,000 (tenant month-to-month at $725).",
                   "Redfin offer insights: $79,910 and above is a 'strong offer'."],
        tier="Light", tier_why="No as-is language and the only disclosed defect is the missing HVAC unit; cosmetic "
                               "scope plus the two system add-ons.",
        addons=[("Roof replacement", 10000, "1950 build, age not disclosed, no roof permit"),
                ("Full HVAC", 9000, "central unit missing per the listing")],
        avm=73639, avm_trusted=False,
        avm_note="Redfin Estimate $73,639 is below every one of its own six comps ($105,000-$120,000). Treated as "
                 "unreliable, not as a cap.",
        assessed=81000,
        wedge="Four cuts and $30,000 since June, the most recent on 12/4/2026 - the seller is still moving. The "
              "missing HVAC unit is why retail buyers walk: a house with no central air is hard to finance. The wedge "
              "is that we can close without a loan and price the unit in ourselves. The obstacle is the ARV - the "
              "three nearest sales are $68,500, $71,000 and $76,292, so even a light rehab leaves almost nothing at "
              "$79,900.",
        hook="I will buy with the HVAC unit missing - no inspection, no repair requests, 14-day close, and I price "
             "the replacement in myself.",
    ),
    dict(
        key="kirby", address="3460 Kirby Ave", zip="38111", latlon=(35.08941, -89.9473801),
        ask=64900, dom=63, dom_src="Redfin; listed 10/6/2026 = 63 calendar days",
        cuts="1 cut, $5,000 (listed 10/6/2026 at $69,900 > $64,900 on 11/20/2026)",
        cuts_n=1, beds=3, baths=1.0, sqft=947, sqft_src="Redfin public record (Zillow remarks 947)", yb=1952,
        lot="9,558 sq ft public record (54 x 177 ft); Zillow remarks 9,583 sq ft",
        ptype="Single-family detached (1-story, wood siding)",
        apn="058014 00025", zoning="R-6", mls="MAAR MLS# 10231847",
        source="Zillow (Agent Listed) + Redfin + Homes.com", agent="Carl Purifoy",
        brokerage="Trelora Realty", phone="not published on the portal",
        url="https://www.redfin.com/TN/Memphis/3460-Kirby-Ave-38111/home/87678562",
        remarks=['"This single-story residence in the Colonial View subdivision of Memphis features three bedrooms and '
                 'one bathroom across 947 square feet of interior living space ... wood-siding facade ... mature trees '
                 'and a fenced rear yard."'],
        distress=[("price drop", "seller motivation")],
        condition=["1952 1-story, 3 bedrooms / 1 bath, 947 sq ft, wood siding, fenced rear yard, driveway. No system "
                   "disclosures and no permits on the public-record tab.",
                   "2025 tax $885 on a $16,800 assessment (county appraised value ~$67,200).",
                   "Prior sales: 2/13/2020 $31,000; 7/13/2017 $19,500; 5/18/1988 $28,500 - the seller's basis is low, "
                   "so even a $40,000 sale is a gain."],
        tier="Medium", tier_why="No condition remarks and no system disclosures - the interior scope is "
                               "unknown, so the mid tier is the prudent default. A generic description like this was "
                                "underwritten at the light tier in the 13-ZIP run (light-tier MAO $3,325, "
                                "5% of list), so the verdict does not change.",
        addons=[("Roof replacement", 10000, "1952 build, age not disclosed, no permit"),
                ("Full HVAC", 9000, "1952 build, age not disclosed, no permit")],
        avm=59786, avm_trusted=False,
        avm_note="Redfin Estimate $59,786 is below every one of its own six comps ($65,750-$135,000); it appears "
                 "anchored to the 2017-2020 sales. Treated as unreliable, not as a cap.",
        assessed=67200,
        wedge="It is the cheapest house in the set and the seller's basis is $31,000 from 2020, so a low number is not "
              "insulting. The wedge is that we take the 1952 systems and the wood siding without an inspection. The "
              "obstacle is the neighbourhood: the three nearest qualifying sales are $80,000, $80,000 and $135,000, "
              "the median is $80,000, and there is no spread at $64,900.",
        hook="I buy in Colonial View as-is and can close in 14 days with no financing contingency.",
    ),
    dict(
        key="hope", address="1541 Hope St", zip="38111", latlon=(35.089303, -89.9477326),
        ask=82000, dom=22, dom_src="Redfin; listed 11/16/2026 = 22 calendar days",
        cuts="1 cut, $3,000 (listed 11/16/2026 at $85,000 > $82,000 on 11/17/2026)",
        cuts_n=1, beds=3, baths=1.0, sqft=947, sqft_src="Redfin public record (Zillow/Homes 978)", yb=1952,
        lot="29 x 126 ft public record; the portal tile says 3,484 sq ft and '0.26 acres', which contradicts it",
        ptype="Single-family detached (1-story)",
        apn="058014 00027", zoning="R-6", mls="MAAR MLS# 10234479",
        source="Zillow (Agent Listed) + Redfin + Homes.com", agent="Holly Allen",
        brokerage="REI Nation Real Estate Service", phone="not published on the portal",
        url="https://www.redfin.com/TN/Memphis/1541-Hope-St-38111/home/60602153",
        remarks=["No description is published on Zillow, Redfin or Homes.com - the listing carries no remarks at all."],
        distress=[("price drop", "seller motivation")],
        condition=["1952 1-story, 3 bedrooms / 1 bath. No description, no disclosures and no system photos on any "
                   "portal - interior condition is unknown.",
                   "Public-record permit 10/7/2020 (final): residential electrical - meter restored, receptacles and "
                   "exposed wiring removed. That is the signature of a property that had been vacant or condemned; the "
                   "roof and HVAC have no permits and no disclosure.",
                   "Sq ft conflict: 978 (Zillow/Homes) vs 947 (public record). Underwritten at 947.",
                   "2025 tax $943 on a $17,900 assessment (county appraised value ~$71,600).",
                   "Prior sales: 5/2/2000 $45,000; 9/22/1999 $28,500 (bank foreclosure, sold as is); 2/25/1999 $32,200."],
        tier="Medium", tier_why="No remarks, no disclosures and a 2020 electrical re-occupancy permit - interior "
                                "condition is unknown, so the mid tier is the prudent default (the same treatment as a "
                                "sold-as-is listing with no disclosures).",
        addons=[("Roof replacement", 10000, "1952 build, no permit or disclosure"),
                ("Full HVAC", 9000, "1952 build, no permit or disclosure")],
        avm=77582, avm_trusted=True,
        avm_note="Redfin Estimate $77,582, inside its own comp range ($60,000-$105,000).",
        assessed=71600,
        wedge="The seller cut $3,000 the day after listing and has been quiet for three weeks - not impatient yet, but "
              "the house has no description, no disclosures and a 2020 electrical re-occupancy permit. The wedge is a "
              "number that assumes the worst about the interior, which is the only number a buyer without a showing "
              "can justify. The obstacle is that the nearest qualifying sales are $80,000 and $80,000, so the ARV is "
              "$80,000 and the formula is negative at any price.",
        hook="I do not need a showing or a disclosure - I have already pulled the county records and the permit "
             "history, and I will take the property as-is.",
    ),
    dict(
        key="wildwood", address="4084 Wildwood Dr", zip="38111", latlon=(35.0975286, -89.9262924),
        ask=99900, dom=70, dom_src="Redfin counter; first listed 9/18/2026 = 81 calendar days",
        cuts="listed 9/18/2026 at $74,900, raised to $114,900 on 9/21/2026, then 2 cuts "
             "($104,900 on 10/17 > $99,900 on 11/19/2026)",
        cuts_n=2, beds=3, baths=1.5, sqft=1504, sqft_src="Redfin public record", yb=1953,
        lot="6,545 sq ft (60 x 115 ft)", ptype="Single-family detached (1-story traditional)",
        apn="058118 00026", zoning="R-6", mls="MAAR MLS# 10230740",
        source="Zillow (Agent Listed) + Redfin + Homes.com", agent="Michelle Woodland-Lidster",
        brokerage="Mainstay Brokerage, LLC", phone="not published on the portal",
        url="https://www.redfin.com/TN/Memphis/4084-Wildwood-Dr-38111/home/60883886",
        remarks=['"Packed with potential ... The home could benefit from updates and cosmetic improvements ... '
                 'Sold as is."',
                 '"One or more photos may be virtually staged or AI generated" (listing disclosure).',
                 '2013 listing (sold 10/10/2013 at $16,500): "Great investment. 3br/1.5ba with large livingroom could '
                 'be a great rental. Sold AS IS."'],
        distress=[("sold as-is", "physical / as-is"), ("cosmetic updates needed", "physical / as-is"),
                  ("price drop x2", "seller motivation")],
        condition=["1953 1-story, 3 bedrooms / 1.5 baths, 1,504 sq ft, one fireplace, central heating and cooling, "
                   "wood-fenced yard, sidewalks.",
                   "Public-record permits 10/7/2020 (final): residential electrical - electric meter put back and "
                   "inspected. The roof and HVAC have no permits and no disclosure.",
                   "The listing discloses that one or more photos may be virtually staged or AI generated.",
                   "2025 tax $1,655 on a $31,400 assessment (county appraised value ~$125,600).",
                   "Prior sales: 8/15/2019 $48,000; 1/15/2015 $98,500; 5/21/2014 $809,500 (non-market); 10/17/2013 "
                   "$37,000; 10/10/2013 $16,500 (REO, sold as is); 3/23/2004 $79,900; 7/31/1990 $65,000.",
                   "Redfin offer insights: $100,000 and above is a 'strong offer'."],
        tier="Medium", tier_why="Sold as-is with 'could benefit from updates and cosmetic improvements' and no system "
                                "disclosures - the mid tier is the prudent default.",
        addons=[("Roof replacement", 10000, "1953 build, age not disclosed, no permit"),
                ("Full HVAC", 9000, "1953 build, age not disclosed, no permit")],
        avm=89751, avm_trusted=True,
        avm_note="Redfin Estimate $89,751, inside its own comp range ($87,000-$210,000).",
        assessed=125600,
        wedge="The seller opened at $74,900, raised it to $114,900 three days later, and has been cutting back down "
              "ever since - a pricing mistake the market has already corrected twice. The wedge is that we take the "
              "as-is risk on a 1,504 sq ft house with a 2020 electrical permit and no other system history. The "
              "obstacle is size: at 1,504 sq ft the medium rehab alone is $67,680, and the four nearest qualifying "
              "sales average $101,000.",
        hook="I buy as-is in Sherwood Forest and can close in 14 days with no inspection and no repair requests.",
    ),
    dict(
        key="deerwood", address="3673 S Deerwood Ave", zip="38111", latlon=(35.0955018, -89.9402646),
        ask=75000, dom=112, dom_src="Redfin counter; first listed 8/4/2026 = 126 calendar days",
        cuts="3 cuts, $20,000 total ($95,000 > $85,000 > $80,000 > $75,000; last 10/29/2026)",
        cuts_n=3, beds=4, baths=1.0, sqft=1473, sqft_src="Redfin public record (Zillow/listing 1,372)", yb=1954,
        lot="6,098 sq ft per the listing (public record 59 x 110 ft = 6,152 sq ft)",
        ptype="Single-family detached (1.5-story traditional)",
        apn="058031 00016", zoning="R-6", mls="MAAR MLS# 10227615",
        source="Zillow (Agent Listed) + Redfin + Homes.com", agent="Adam Woodring",
        brokerage="Mainstay Brokerage, LLC", phone="not published on the portal",
        url="https://www.redfin.com/TN/Memphis/3673-S-Deerwood-Ave-38111/home/87678740",
        remarks=['"1-story, 4 bedrooms and 1 bathroom home with a functional layout and plenty of potential ... This '
                 'property is being sold as is and offers a great opportunity for buyers looking to renovate, update, '
                 'and make it their own. With some TLC ... Great for investors looking for their next project."',
                 '2011 listing (sold 10/25/2011 at $17,000): "Reduced ... Rented $650 ... Tenant occupied! Priced for '
                 'a quick sale!"'],
        distress=[("sold as-is", "physical / as-is"), ("tlc", "physical / as-is"),
                  ("investor call-out", "seller motivation"), ("price drop x3", "seller motivation")],
        condition=["1954 1.5-story, 4 bedrooms / 1 bath, six rooms, central heating and cooling, driveway/pad. The "
                   "public record shows 1,473 sq ft, built 1955, 1.7 stories; the listing says 1,372 sq ft.",
                   "No roof or HVAC disclosure and no permits on the public-record tab - both carried as add-ons.",
                   "2025 tax $1,316 on a $24,975 assessment (county appraised value ~$99,900).",
                   "Prior sales: 4/13/2022 $7,004,390 (non-market portfolio transfer); 2/29/2012 $240,000; 10/26/2011 "
                   "$187,000; 10/25/2011 $17,000; 2/5/2009 $17,000; 4/30/1998 $55,000. The 2011 listing advertised it as "
                   "tenant-occupied and rented at $650.",
                   "Redfin offer insights: $75,000 and above is a 'strong offer'."],
        tier="Medium", tier_why="Explicit as-is and TLC language with no updates mentioned - interior scope is "
                                "unknown, so the mid tier is the prudent default.",
        addons=[("Roof replacement", 10000, "1954 build, age not disclosed, no permit"),
                ("Full HVAC", 9000, "1954 build, age not disclosed, no permit")],
        avm=69379, avm_trusted=False,
        avm_note="Redfin Estimate $69,379 is below every one of its own six comps ($80,000-$160,000). Treated as "
                 "unreliable, not as a cap.",
        assessed=99900,
        wedge="Three cuts, an as-is disclaimer and an investor call-out - this seller is not waiting for a retail "
              "buyer. The wedge is certainty on a house that needs a full cosmetic and mechanical scope. The obstacle "
              "is the comp set: the two nearest 4-bed sales are $80,000 and $160,000, so the ARV is a $112,000 "
              "estimate with a confidence of 1, and the formula leaves nothing at the list price.",
        hook="I price the as-is condition in myself - no inspection, no repair requests, 14-day close.",
    ),
]

for _s in SUBJECTS:
    _s["comps"] = comps_for(_s["latlon"])

# --------------------------------------------------------------------------- Stage 1 verification outcome
# All eight survivors are underwritten, so there is no "passed but not underwritten" row.
SURVIVORS_EXTRA = []

DROPS = [
    ("1474 Prescott Rd", "38111", 79900, "Gate 3 - built 1948",
     "Built 1948 (public record); 3 bed, 1,188 sq ft on the tile vs ~1,536 sq ft in the remarks; 1 cut of $5,000",
     "Redfin detail page"),
    ("1626 Robin Hood Ln", "38111", 90000, "Gate 3 - built 1947",
     "Built 1947; 3 bed, 1,646 sq ft; remarks: 'New roof, HVAC and updated kitchen and bath in 2022. Needs TLC'",
     "Redfin detail page"),
    ("3061 Carnes Ave", "38111", 110000, "Gate 3 - built 1932",
     "Built 1932; tile says 2 bed / 1 bath, remarks say 2 bedrooms and 2 bathrooms; photos virtually staged; "
     "1 cut of $5,000", "Redfin detail page"),
    ("1666 Echles St", "38111", 119500, "Gate 3 - built 1949",
     "Built 1949; Realtracs 3641527, 900 sq ft, $133/sf; 'NO FHA FINANCING ... sold AS-IS'; "
     "Anthony Mannie Sr, KAIZEN REALTY", "Redfin detail page"),
    ("3588 Hendricks Ave", "38111", 98950, "Portfolio-only sale (8 listings, $906,000)",
     "Remarks: the owner is selling 8 properties as a package only ($906,000, $96,300 gross income, 7.2% cap); "
     "rented $995/mo through March 2027; Sondretta Green, Keller Williams; 83 DOM",
     "Redfin detail page 60775611"),
]

HEADER = ("*Portal snapshot 2026-12-08. Comps: closed sales printed in the 'Nearby comparable homes' block of each "
          "subject's Redfin detail page (the AVM comparable-sales endpoint was unreachable on 2026-12-08); distances "
          "are haversine from the Redfin subject coordinates to Census-geocoded comp addresses. Template rebuilt from "
          "the directive's section list - see README_38111.md.*")


def leatherwood_bed_block():
    """The listing calls it a 2-bed + office, the public record a 3-bed; show both readings."""
    s2 = next(x for x in SUBJECTS if x["key"] == "leatherwood")
    s3 = dict(s2, beds=3)
    s3.pop("two_bed_comps", None)
    r2, r3 = U.underwrite(s2), U.underwrite(s3)

    def row(label, r):
        names = ", ".join(c["name"] for c in r["used"])
        return (f"| {label} | {names} | {money(r['arv'])} | {money(r['rehab'])} | {money(r['mao'])} | "
                f"{r['mao_pct_list']:.0%} | {r['verdict']} |")

    return (
        "**Bed-count sensitivity - the listing says 2 bedrooms plus an office; the public record and the 2019 "
        "listing say 3**\n\n"
        "| Reading | Five nearest qualifying sales | ARV | Rehab | MAO | % of list | Verdict |\n"
        "|---|---|---|---|---|---|---|\n"
        + row("2 bed + office (base case)", r2) + "\n"
        + row("3 bedrooms (public record)", r3) + "\n\n"
        f"As a 3-bed the two-bed gate does not apply, but 1744 Tahiti Ln (4/1, $115,000, 0.52 mi) then qualifies "
        f"and the median falls from {money(r2['med'])} to {money(r3['med'])}. Confirm the bedroom count with the "
        "listing agent before offering - the verdict turns on it.\n\n"
    )


def dossier_38111(s, r):
    """The 13-ZIP dossier template with the provenance lines corrected for this run."""
    txt = U.dossier(s, r)
    txt = re.sub(r"\*Portal snapshot .*?see README\.\*", HEADER, txt, count=1)
    txt = txt.replace("are not exposed by the AVM payload",
                      "are not exposed by the detail-page comp cards")
    if s["tier"] == "Light":
        rm = U.underwrite(dict(s, tier="Medium"))
        row = (f"| Comp ARV, medium rehab + add-ons | {money(rm['arv'])} | {money(rm['rehab'])} | "
               f"{money(rm['mao'])} |")
        txt = re.sub(r"^(\| Comp ARV, heavy rehab \+ add-ons \|)", row + r"\n\1", txt, count=1, flags=re.M)
    if r["verdict"] == "NO DEAL" and r["mao"] > 0:
        guard = (f"> **Do not send.** The verdict is NO DEAL: the formula's maximum is {money(r['mao'])} "
                 f"({r['mao_pct_list']:.0%} of the {money(s['ask'])} list). The script is here so the file is "
                 "complete, not because the numbers support an offer at this price.\n\n")
        subj = f"**Subject:** Cash, as-is, 14-day close - {s['address']}"
        txt = txt.replace(subj, guard + subj, 1)
    if s["key"] == "leatherwood":
        txt = txt.replace(
            "3 two-bed sales within 1.0 mi / 6 mo (>=3)",
            "3 two-bed sales within 1.0 mi / 6 mo (>=3): 4059 New Willow $120,000 (0.41 mi), 4564 Verne "
            "$195,000 (0.69 mi), 4545 Flamingo $179,000 (0.76 mi, 906 sq ft - outside the +/-15% size band, so "
            "it is not in the ARV set; counted here only as evidence that 2-bed sales clear the $85,000 floor)", 1)
        txt = txt.replace("### DEAL CONTACT", leatherwood_bed_block() + "### DEAL CONTACT", 1)
    return txt


def main():
    ddir = os.path.join(HERE, "dossiers_38111")
    os.makedirs(ddir, exist_ok=True)
    results = [(s, U.underwrite(s)) for s in SUBJECTS]

    order = {"VIABLE": 0, "MARGINAL": 1, "NO DEAL": 2}
    results.sort(key=lambda x: (order.get(x[1]["verdict"], 3), -x[1]["mao"]))

    with open(os.path.join(HERE, "stage2_38111_underwriting.csv"), "w", newline="") as f:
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
            f.write(dossier_38111(s, r))

    with open(os.path.join(HERE, "verified_38111_candidates.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["address", "zip", "ask", "beds", "baths", "sqft", "year_built", "dom", "status",
                    "stage2_verdict", "arv", "mao", "evidence"])
        for s, r in results:
            w.writerow([s["address"], s["zip"], s["ask"], s["beds"], s["baths"], s["sqft"], s["yb"], s["dom"],
                        "PASSED - dossier issued", r["verdict"], r["arv"], round(r["mao"]), s["url"]])
        for e in SURVIVORS_EXTRA:
            w.writerow([e["address"], e["zip"], e["ask"], "", "", "", "", "", e["status"], "n/a", "", "",
                        e["reason"] + " | " + e["evidence"]])

    with open(os.path.join(HERE, "verification_38111_drops.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["address", "zip", "ask_at_verification", "drop_reason", "evidence", "source"])
        for d in DROPS:
            w.writerow(d)

    with open(os.path.join(HERE, "verified_38111_facts.json"), "w") as f:
        json.dump({
            "as_of": AS_OF.isoformat(),
            "note": ("Facts captured from each subject's Redfin detail page on 2026-12-08 and from the search "
                     "captures in data/raw/*_38111_2026-12-08.txt. Price-history rows that were truncated or not "
                     "retained are labelled in the cuts field; details that could not be re-verified were omitted "
                     "rather than reconstructed."),
            "subjects": [{k: s.get(k) for k in (
                "address", "zip", "latlon", "ask", "dom", "dom_src", "cuts", "cuts_n", "beds", "baths", "sqft",
                "sqft_src", "yb", "lot", "ptype", "apn", "zoning", "mls", "source", "agent", "brokerage", "url",
                "avm", "assessed", "condition")} for s, _ in results],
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
