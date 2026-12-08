#!/usr/bin/env python3
"""IBUYHOMES Apex Acquisitions Engine - Stage 2: surgical comping, underwriting, dossiers.

Portal snapshot date: 2026-12-07 (latest listing updates seen on Redfin/Zillow).

Every input here was hand-verified on a portal detail page or the Redfin AVM
comparable-sales endpoint. Distances are haversine from the portal coordinates.
No zip-band ARV estimates are used.

Method (fixed, applied identically to every subject):
  qualifying comp = SFR, closed <= 6 months, beds within +/-1, sq ft within +/-15%
                    (where published), inside radius, price >= 50% of the median of every
                    sale inside the radius (non-market filter); the 5 nearest qualifying
                    comps are used
  radius          = 0.5 mi; if fewer than 3 qualify there, expand to 1.0 mi
                    (suburban allowance) and label the set "expanded"
  ARV             = median(qualifying set) x (1 + spec adjustment), rounded to $500
  spec adjustment = -4% per half-bath the subject is short of the comp median
                    (cap -8%), +4% per half-bath surplus (cap +8%),
                    +/-5% if subject sqft differs from comp median by >15%
                    (needs >=2 comps with sqft); total cap +/-10%
  confidence      = 4 if >=4 comps, 3 if 3, 2 if 2, 1 if 1;
                    -1 if price range / median > 50%; -1 if |ARV - portal AVM| / ARV > 20%
                    (waived when the AVM is provably inconsistent with its own comps);
                    -1 if fewer than half the comps carry verified sqft and n >= 3;
                    floor 1, cap 5
  rehab           = tier $/sf x sqft + evidenced fixed add-ons
                    (Light 25, Medium 45, Heavy 75; roof 10,000; HVAC 9,000;
                     panel 5,000; water heater 2,000; foundation 12,000)
  Target Buy-In   = ARV x 0.70 - rehab
  MAO             = Target Buy-In - 10,000 assignment fee
  anchor          = MAO x 0.90 (DOM <=14) | x 0.85 (15-45) | x 0.775 (>45 or multiple cuts)
"""
import csv
import datetime as dt
import re
import math
import os
import statistics

AS_OF = dt.date(2026, 12, 7)
HERE = os.path.dirname(os.path.abspath(__file__))
FEE = 10_000
RATES = {"Light": 25, "Medium": 45, "Heavy": 75}
# Negative tier of the directive's keyword bank (weight -3): terms that read as
# renovated or turnkey rather than distressed.
NEGATIVE = ['new construction', 'brand new', 'fully renovated', 'turnkey', 'like new', 'model home',
            'builder', 'luxury', 'move-in ready', 'just renovated', 'completely updated']


def _norm(text):
    return re.sub(r'[^a-z0-9]+', ' ', (text or '').lower()).strip()


def money(v):
    return f"${v:,.0f}"


def hav(a, b):
    r = 3958.8
    la1, lo1, la2, lo2 = map(math.radians, [a[0], a[1], b[0], b[1]])
    d = 2 * math.asin(math.sqrt(math.sin((la2 - la1) / 2) ** 2
                               + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2))
    return r * d


def months(sold):
    if not sold:
        return None
    y, m, d = map(int, sold.split("-"))
    return (AS_OF - dt.date(y, m, d)).days / 30.44


def C(name, sold, price, beds, baths, sqft, lat, lon, src="Redfin AVM comps", exclude=None):
    return dict(name=name, sold=sold, price=price, beds=beds, baths=baths, sqft=sqft,
                latlon=(lat, lon), src=src, exclude=exclude)


SUBJECTS = [
    dict(
        key="sea-isle", address="1485 Sea Isle Rd", zip="38117", latlon=(35.0911222, -89.9110228),
        ask=79900, dom=91, dom_src="Redfin; first listed 8/19/2026 = 111 calendar days",
        cuts="3 cuts, $25,000 total ($104,900 > $94,900 > $89,900 > $79,900; last 11/25/2026)",
        cuts_n=3, beds=2, baths=1.0, sqft=969, sqft_src="Redfin public record", yb=1953,
        lot="0.31 ac (79 x 173 ft)", ptype="Single-family detached (ranch)",
        apn="066025 00018", zoning="R-6", mls="MAAR MLS# 10228704",
        source="Zillow (Agent Listed) + Redfin", agent="Vicki Testerman",
        brokerage="Mainstay Brokerage, LLC", phone="not published on the portal",
        url="https://www.redfin.com/TN/Memphis/1485-Sea-Isle-Rd-38117/home/60882498",
        remarks=['"Calling all investors! Property is being sold as is."',
                 '"Sold as-is"; only 2 listing photos posted ("More photos coming").'],
        distress=[("sold as-is", "physical / as-is"), ("price drop x3", "seller motivation"),
                  ("investor call-out", "seller motivation")],
        condition=["1953 build; no roof, HVAC, panel or water-heater permit history surfaced on the public-record tab.",
                   "Brick veneer / vinyl siding, 1-car attached carport, covered porch.",
                   "2025 tax $1,587 on a $30,100 assessment (Shelby County 25% ratio => county appraised value ~$120,400).",
                   "Flood Factor 3/10; schools Willow Oaks Elem 6/10, Colonial Middle 6/10, Overton High 3/10.",
                   "Prior sales: 1/24/2019 $57,000; 2/28/2014 $33,000 (then leased month-to-month at $750)."],
        tier="Medium", tier_why="Sold as-is with 2 photos and no system disclosures - interior condition is unknown, so the mid tier is the prudent default.",
        addons=[("Roof replacement", 10000, "1953 build, no roof permit or disclosure"),
                ("Full HVAC", 9000, "1953 build, no HVAC permit or disclosure")],
        avm=74021, avm_trusted=False,
        avm_note="Redfin AVM $74,021 is below every one of its own six comps ($115,000-$175,000); it appears anchored to the 2019 sale ($57,000). Treated as unreliable, not as a cap.",
        assessed=120400,
        two_bed_comps=["4545 Flamingo Rd", "4564 Verne Rd", "1282 Marcia Rd"],
        comps=[
            C("4564 Verne Rd", "2026-09-02", 195000, 2, 1.0, None, 35.0937295, -89.9098474,
              src="Redfin AVM comps of 4545 Flamingo Rd"),
            C("4545 Flamingo Rd", "2026-09-18", 179000, 2, 1.0, 906, 35.095796671322, -89.910818218391,
              src="Homes.com sold + Redfin AVM"),
            C("4651 Flamingo Dr", "2026-09-02", 162000, 3, 1.0, None, 35.0963212, -89.9070703),
            C("1494 Raymore Rd", "2026-07-02", 159000, 3, 1.0, 981, 35.089855755081, -89.902366750394),
            C("4545 Amboy Dr", "2026-08-04", 220000, 3, 1.0, None, 35.0945606, -89.9104827,
              src="Redfin AVM comps of 4545 Flamingo Rd"),
            C("4624 Leatherwood Rd", "2026-09-30", 158800, 3, 1.0, 1083, 35.0868925, -89.907825,
              src="Homes.com sold + Redfin AVM"),
            C("1282 Marcia Rd", "2026-11-18", 154000, 2, 1.0, None, 35.0966874, -89.9043193),
            C("1208 Perkins Ter", "2026-07-16", 187000, 3, 1.0, 1038, 35.0987225, -89.9086391,
              src="Redfin AVM comps of 4545 Flamingo Rd"),
            C("1524 Cranford Rd", "2026-07-02", 120000, 3, 2.0, None, 35.089270218093, -89.898161866165),
            C("1570 Dearing Rd", "2026-05-22", 175000, 3, 1.0, None, 35.0887851, -89.9057493),
            C("1744 Tahiti Ln", "2026-08-31", 115000, 4, 1.0, None, 35.0840092, -89.9098929),
        ],
        wedge="The seller has cut $25,000 in three steps and is still sitting at 91 days with two photos and an as-is disclaimer - they want a buyer who does not need to see the inside. The wedge is certainty: no showings, no inspection period, no repair requests, 14-day close, and we absorb the as-is risk the retail buyer will not. The seller also has a 2019 basis of $57,000, so a mid-$40s number is still a gain for them.",
        hook="I do not need a showing - I have already pulled the county records and the permit history, and I will take the property as-is with no inspection period.",
    ),
    dict(
        key="belfast", address="5096 Belfast Dr", zip="38127", latlon=(35.2650737, -90.0347965),
        ask=99900, dom=223, dom_src="Redfin",
        cuts="price reduction advertised in remarks; history not captured",
        cuts_n=1, beds=3, baths=1.0, sqft=1155, sqft_src="Homes.com; Redfin shows no sqft", yb=1972,
        lot="6,098 sq ft", ptype="Single-family detached", apn="not captured", zoning="not captured",
        mls="MAAR MLS# 10219549", source="Homes.com + Redfin", agent="Steve Boysen",
        brokerage="Crye-Leike, Inc., REALTORS", phone="not captured",
        url="https://www.redfin.com/TN/Memphis/5096-Belfast-Dr-38127/home/60835652",
        remarks=['"BACK ON THE MARKET AT NO FAULT OF THE SELLER!! SIGNIFICANT PRICE REDUCTION- PRICED FOR A QUICK SALE !!"',
                 '"brand-new dimensional roof, fresh interior and exterior paint, new A/C condenser and furnace A-coil ... new stove, microwave, and hot water tank"'],
        distress=[("back on the market", "seller motivation"), ("price reduction", "seller motivation")],
        condition=["Already rehabbed: new roof, new HVAC condenser + furnace coil, new water heater, fresh paint inside and out.",
                   "No physical-distress keyword - this is a turnkey flip that fell through.",
                   "Last sold 1/14/2026 for $59,900 (per AVM payload)."],
        tier="Light", tier_why="Roof, HVAC, water heater and paint are all new - only cosmetics remain.",
        addons=[],
        avm=93700, avm_trusted=True, avm_note="Redfin AVM $93,700.",
        comps=[
            C("5030 Breckenwood Dr", "2026-07-27", 172000, 4, 2.0, None, 35.2632189, -90.0308964),
            C("5092 Breckenwood Dr", "2026-08-11", 82500, 4, 1.5, None, 35.2649794, -90.0330459),
            C("5320 Plover Dr", "2026-08-06", 78000, 3, 1.5, None, 35.2714125, -90.0351874),
            C("777 Archie Dr", "2026-06-18", 95000, 3, 1.0, None, 35.2588168, -90.037977),
        ],
        wedge="The seller's flip fell through and the listing is being marketed as a quick sale. The wedge is speed and a clean exit - but the list price is already above the after-repair value, so the only conversation that matters is whether the seller will take a number close to their $59,900 basis.",
        hook="I can close in 14 days with no financing contingency and no inspection, and I will not ask for a single repair.",
    ),
    dict(
        key="beech-grove", address="3433 Beech Grove Rd", zip="38118", latlon=(35.0228488, -89.9492767),
        ask=74900, dom=165, dom_src="Redfin (164 on Zillow)",
        cuts="5 cuts, $30,000 total ($104,900 > $99,900 > $94,900 > $89,900 > $79,900 > $74,900; last 12/4/2026)",
        cuts_n=5, beds=3, baths=1.0, sqft=1260, sqft_src="Redfin public record", yb=1972,
        lot="6,098 sq ft (public record 6,190)", ptype="Single-family detached (ranch)",
        apn="073108 00011", zoning="R-6", mls="MAAR MLS# 10224869",
        source="Zillow (Agent Listed) + Redfin", agent="Carl Purifoy",
        brokerage="Trelora Realty", phone="not published on this listing (629-260-5285 on his other listings)",
        url="https://www.redfin.com/TN/Memphis/3433-Beech-Grove-Rd-38118/home/87700672",
        remarks=['"Move-in ready single-story brick ranch home in East Whitehaven Park."',
                 '"luxury vinyl hardwood plank flooring throughout ... updated countertops, cabinetry ... Central HVAC system installed."'],
        distress=[("price drop x5", "seller motivation")],
        condition=["Kitchen and bath renovated; LVP/laminate flooring; fenced yard; security screens.",
                   "HVAC permits final 12/27/2023 and 2/19/2024 (furnace + evaporator coil).",
                   "Roof age not disclosed and no roof permit - carried as an add-on.",
                   "Sold 9/30/2020 for $66,000; 2025 tax $1,444 on a $27,400 assessment."],
        tier="Light", tier_why="Listing says move-in ready with a renovated kitchen and bath and a 2023-24 HVAC.",
        addons=[("Roof replacement", 10000, "1972 build, age not disclosed, no permit")],
        avm=69546, avm_trusted=True, avm_note="Redfin AVM $69,546.",
        comps=[
            C("3452 Dobbin Ferry Ave", "2026-10-14", 75000, 4, 1.5, None, 35.023849987018, -89.948965798143),
            C("4725 Lofts Rd", "2026-09-30", 76900, 3, 1.5, None, 35.019350899308, -89.95215334522),
            C("3152 Mackham Ave", "2026-10-27", 114000, 3, 2.0, None, 35.033147725802, -89.95872422421),
            C("3157 Morningview Dr", "2026-09-18", 119000, 3, 2.0, 1529, 35.011211681002, -89.958602283409),
            C("4034 Beauchamp Cv", None, 113000, 2, 2.0, 1518, 35.03825452148, -89.957646057969),
            C("3671 Victory Heights Ln S", "2026-06-17", 120000, 4, 1.0, None, 35.044239574827, -89.941266947622),
        ],
        wedge="Five cuts and 165 days on a move-in-ready house means the seller is not getting retail traffic. The wedge is that we are the only buyer who can close without an appraisal or a loan - but the list is already at the in-radius comp median, so there is no wholesale spread to take.",
        hook="I buy in East Whitehaven Park as-is and can close in 14 days with no financing contingency.",
    ),
    dict(
        key="bishops-bridge", address="3958 Bishops Bridge Rd", zip="38118", latlon=(35.0405032, -89.9593693),
        ask=89900, dom=185, dom_src="Zillow (186 cumulative)",
        cuts="4 cuts, $30,000 total ($119,900 > $109,900 > $103,900 > $94,900 > $89,900; last 12/4/2026)",
        cuts_n=4, beds=4, baths=2.0, sqft=1553, sqft_src="Zillow/Redfin", yb=1963,
        lot="0.28 ac (95 x 150 ft)", ptype="Single-family detached (1.5-story)",
        apn="060207 00040", zoning="not captured", mls="MAAR MLS# 10223232",
        source="Zillow (Agent Listed) + Redfin", agent="Carl E Purifoy",
        brokerage="Trelora Realty", phone="629-260-5285",
        url="https://www.redfin.com/TN/Memphis/3958-Bishops-Bridge-Rd-38118/home/60801941",
        remarks=['"Charming and spacious 1.5-story traditional home in the established Oakhaven community."',
                 '"original character with hardwood floors, masonry accents, and a classic brick exterior"'],
        distress=[("price drop x4", "seller motivation")],
        condition=["Original 1963 finishes with hardwood floors; kitchen has a dishwasher and double sink.",
                   "No roof or HVAC disclosure - both carried as add-ons.",
                   "Listing terms Conventional / FHA / VA - financeable, so this is not a distressed sale.",
                   "Last sold 10/17/2019 for $60,000 (per AVM payload)."],
        tier="Light", tier_why="No as-is language and no distress keyword beyond price cuts; cosmetic scope.",
        addons=[("Roof replacement", 10000, "1963 build, age not disclosed"),
                ("Full HVAC", 9000, "1963 build, age not disclosed")],
        avm=81404, avm_trusted=True, avm_note="Redfin AVM $81,404 - 28% below the comp median.",
        comps=[
            C("4044 Bishops Bridge Rd", "2026-10-05", 41000, 4, 2.0, 1438, 35.0381516, -89.9586018,
              src="Redfin AVM comps of 4034 Beauchamp Cv"),
            C("3215 Ladbrook Rd", "2026-09-02", 80000, 3, 2.0, None, 35.0468587, -89.9563948,
              src="Redfin AVM comps of 4034 Beauchamp Cv"),
            C("3195 Beauchamp Dr", "2026-06-01", 155000, 3, 2.0, None, 35.0391326, -89.9578499,
              src="Redfin AVM comps of 4034 Beauchamp Cv"),
            C("3152 Mackham Ave", "2026-10-27", 114000, 3, 2.0, None, 35.0332898, -89.9586754),
            C("4034 Beauchamp Cv", None, 113000, 2, 2.0, 1518, 35.0384352, -89.95744),
            C("3452 Dobbin Ferry Ave", "2026-10-14", 75000, 4, 1.5, None, 35.0239994, -89.9486993),
            C("3157 Morningview Dr", "2026-09-18", 119000, 3, 2.0, 1529, 35.011036, -89.9585557),
            C("3643 W Big Bend Dr", "2026-10-30", 155000, 3, 1.5, 1631, 35.0492197, -90.0004205),
            C("5343 Cosmos Cv", "2026-07-24", 127000, 3, 1.5, None, 35.0024202, -89.9583431),
        ],
        wedge="Four cuts over six months on a 4-bed that is financeable for any retail buyer - the seller is waiting for a number that does not exist in this pocket. The wedge is a clean, fast close on an as-is basis; the obstacle is that only two qualifying sales support the ARV and the portal AVM is 28% lower.",
        hook="I can close in 14 days, as-is, with no inspection and no repair requests.",
    ),
    dict(
        key="cliffdale", address="4171 Cliffdale St", zip="38127", latlon=(35.2395779, -89.9869684),
        ask=54900, dom=149, dom_src="Zillow (150 cumulative)",
        cuts="5 cuts, $25,000 total from $79,900 ($79,900 > $74,900 > $64,900 > $59,900 > $54,900; last 12/4/2026)",
        cuts_n=5, beds=3, baths=1.0, sqft=1223, sqft_src="Zillow", yb=1971,
        lot="0.27 ac (89 x 145 ft)", ptype="Single-family detached", apn="071048 C00020",
        zoning="not captured", mls="MAAR MLS# 10225894",
        source="Zillow (Agent Listed) + Redfin", agent="Carl E Purifoy",
        brokerage="Trelora Realty", phone="629-260-5285",
        url="https://www.redfin.com/TN/Memphis/4171-Cliffdale-St-38127/home/64763781",
        remarks=['"The inviting floor plan features a spacious living area ... leading seamlessly into an efficient, updated kitchen."',
                 '"Each bedroom offers ample closet space"'],
        distress=[("price drop x5", "seller motivation")],
        condition=["Updated kitchen; hardwood and carpet; brick veneer; storage building.",
                   "No as-is language; listing terms Conventional / FHA / VA.",
                   "No roof or HVAC disclosure - both carried as add-ons.",
                   "Last sold 2/19/2020 for $35,000 (per AVM payload)."],
        tier="Light", tier_why="Updated kitchen and no as-is language; cosmetic scope for a Frayser resale.",
        addons=[("Roof replacement", 10000, "1971 build, age not disclosed"),
                ("Full HVAC", 9000, "1971 build, age not disclosed")],
        avm=52198, avm_trusted=True, avm_note="Redfin AVM $52,198 - 44% below the comp median.",
        comps=[
            C("4094 Knob Dr", "2026-11-06", 100000, 3, 1.5, None, 35.2375429, -89.9821248),
            C("2593 Durham Dr", "2026-07-16", 112000, 3, 2.0, 1176, 35.2395299, -89.9771997),
            C("2574 St Elmo Ave", "2026-11-20", 93000, 3, 1.5, None, 35.2331275, -89.977749),
            C("1907 Kingsley Ave", "2026-10-30", 79500, 3, 1.5, None, 35.2347107, -89.9998044),
        ],
        wedge="Five cuts and 149 days on a financeable house in Frayser. The wedge is a cash close with no inspection; the problem is that the formula's maximum is a small fraction of the list, so this only works if the seller is far more motivated than the listing suggests.",
        hook="I buy in Frayser as-is and can close in 14 days with no financing contingency.",
    ),
    dict(
        key="lexie", address="5423 Lexie St", zip="38116", latlon=(35.0004158, -90.0128607),
        ask=74900, dom=164, dom_src="Zillow (165 cumulative)",
        cuts="3 cuts, $20,000 total ($94,900 > $84,900 > $79,900 > $74,900; last 11/14/2026)",
        cuts_n=3, beds=3, baths=1.0, sqft=964, sqft_src="Zillow", yb=1961,
        lot="0.27 ac (80 x 146 ft)", ptype="Single-family detached (ranch)", apn="079163 00012",
        zoning="not captured", mls="MAAR MLS# 10224864",
        source="Zillow (Agent Listed) + Redfin", agent="Carl E Purifoy",
        brokerage="Trelora Realty", phone="629-260-5285",
        url="https://www.redfin.com/TN/Memphis/5423-Lexie-St-38116/home/60892192",
        remarks=['"Charming 3-bedroom, 1-bath home in the Whitehaven area of Memphis."',
                 '"functional floor plan, comfortable living area, eat-in kitchen, covered parking, and a large backyard"'],
        distress=[("price drop x3", "seller motivation")],
        condition=["Hardwood and vinyl floors; central gas heat and central air; slab foundation; brick veneer.",
                   "No as-is language; listing terms Conventional / FHA / VA.",
                   "No roof or HVAC disclosure - both carried as add-ons.",
                   "No assignment restriction in the public remarks (an earlier flag came from the neighbouring auction listing in the raw capture)."],
        tier="Light", tier_why="No as-is language and no distress keyword beyond price cuts.",
        addons=[("Roof replacement", 10000, "1961 build, age not disclosed"),
                ("Full HVAC", 9000, "1961 build, age not disclosed")],
        avm=69701, avm_trusted=True, avm_note="Redfin AVM $69,701.",
        comps=[
            C("1422 Abernathy Rd", "2026-09-24", 53000, 3, 1.0, None, 35.0017676, -90.0164098),
            C("1507 Mary Jane Ave", "2026-06-12", 94000, 3, 1.0, None, 35.0021788, -90.0135382),
            C("5246 Lochinvar Dr", "2026-10-13", 45000, 3, 1.0, None, 35.0051885, -90.0087206),
            C("5360 Haleville Rd", "2026-09-30", 129900, 3, 2.0, None, 35.0021585, -90.0111986),
            C("5025 Millbranch Rd", "2026-09-24", 70000, 3, 1.0, None, 35.0113771, -90.0079692),
            C("8874 Chesterfield Dr, Southaven MS", "2026-11-02", 205000, 3, 1.5, 1385, 34.9900878, -90.006912,
              exclude="out of state - different market"),
        ],
        wedge="Three cuts and 164 days on a house that any retail buyer can finance. The wedge is a fast as-is close; the comp set is so dispersed ($45,000 to $129,900 within half a mile) that no offer should be made until the ARV is confirmed by a local agent.",
        hook="I buy in Whitehaven as-is and can close in 14 days with no financing contingency.",
    ),
    dict(
        key="pamela", address="2287 Pamela Dr", zip="38127", latlon=(35.2235789, -89.9872585),
        ask=99900, dom=238, dom_src="Redfin",
        cuts="none captured (price history not pulled)",
        cuts_n=0, beds=3, baths=1.5, sqft=1339, sqft_src="Homes.com", yb=1963,
        lot="6,534 sq ft", ptype="Single-family detached", apn="not captured", zoning="not captured",
        mls="MAAR MLS# 10219172", source="Homes.com + Redfin", agent="Kyle Couvion",
        brokerage="Reid, REALTORS", phone="not captured",
        url="https://www.redfin.com/TN/Memphis/2287-Pamela-Dr-38127/home/87697045",
        remarks=['"Being sold \'as-is,\' this charming 3-bedroom, 1.5-bath home is tucked away in a quiet court"',
                 '"Recently renovated, this home features fresh, modern finishes throughout, while still leaving room to make it your own."'],
        distress=[("sold as-is", "physical / as-is"), ("238 days on market", "seller motivation")],
        condition=["Recently renovated finishes; 3 bed / 1.5 bath; 1,339 sq ft.",
                   "No roof or HVAC disclosure - both carried as add-ons.",
                   "Last sold 9/25/2023 for $131,500 - the list is $31,600 below the seller's basis."],
        tier="Light", tier_why="Listing says recently renovated with fresh modern finishes.",
        addons=[("Roof replacement", 10000, "1963 build, age not disclosed"),
                ("Full HVAC", 9000, "1963 build, age not disclosed")],
        avm=91319, avm_trusted=True, avm_note="Redfin AVM $91,319.",
        comps=[
            C("2283 Cassie Ave", "2026-10-28", 140000, 4, 1.0, 1392, 35.2196341, -89.9875438),
            C("2328 Millbrook Ave", "2026-10-09", 64900, 3, 1.0, None, 35.2222143, -89.9857279),
            C("3736 W Donna Dr", "2026-10-09", 105000, 4, 2.0, None, 35.2275108, -89.9979074),
            C("2016 Lauretta Ave", "2026-08-26", 73000, 4, 2.0, None, 35.2304127, -89.9965455),
            C("1907 Kingsley Ave", "2026-10-30", 79500, 3, 1.5, None, 35.2347107, -89.9998044),
        ],
        wedge="The seller bought at $131,500 in 2023 and is asking $99,900 after 238 days - they are already taking a loss and want out. The wedge is a clean, fast exit; the obstacle is that the list is above the comp median, so the formula leaves almost nothing for a wholesale offer.",
        hook="I can close in 14 days, as-is, with no inspection period and no repair requests.",
    ),
    dict(
        key="piney-woods", address="3421 Piney Woods Ave", zip="38118", latlon=(35.0243624, -89.9497961),
        ask=75000, dom=310, dom_src="Redfin",
        cuts="none captured (price history not pulled)",
        cuts_n=0, beds=3, baths=1.0, sqft=1024, sqft_src="Homes.com", yb=1972,
        lot="5,662 sq ft", ptype="Single-family detached", apn="not captured", zoning="not captured",
        mls="MAAR MLS# 10213492", source="Homes.com + Redfin", agent="Jason Miller",
        brokerage="eXp Realty, LLC", phone="not captured",
        url="https://www.redfin.com/TN/Memphis/3421-Piney-Woods-Ave-38118/home/87700715",
        remarks=['"3 bedroom 1 bath home in East Whitehaven Park being sold as-is."',
                 '"Solid bones, needs TLC."'],
        distress=[("sold as-is", "physical / as-is"), ("needs TLC", "physical"), ("310 days on market", "seller motivation")],
        condition=["As-is, needs TLC; 310 days on market with 531 views and 26 favourites.",
                   "No roof or HVAC disclosure - both carried as add-ons.",
                   "Last sold 1/1/2021 (price not captured)."],
        tier="Medium", tier_why="Explicit 'needs TLC' and as-is sale with no updates mentioned.",
        addons=[("Roof replacement", 10000, "1972 build, age not disclosed"),
                ("Full HVAC", 9000, "1972 build, age not disclosed")],
        avm=69620, avm_trusted=True, avm_note="Redfin AVM $69,620.",
        comps=[
            C("3452 Dobbin Ferry Ave", "2026-10-14", 75000, 4, 1.5, None, 35.0239994, -89.9486993),
            C("3394 Point Pleasant Ave", "2026-04-08", 54000, 3, 1.0, 1000, 35.0255398, -89.9505241),
            C("4511 Sumners Wells Rd", "2026-10-07", 90000, 3, 2.0, 1146, 35.0253345, -89.951049),
            C("3152 Mackham Ave", "2026-10-27", 114000, 3, 2.0, None, 35.0332898, -89.9586754),
        ],
        wedge="310 days, as-is, 'needs TLC' - the seller has run out of retail buyers. The wedge is that we take the TLC risk without an inspection; the obstacle is that a medium rehab on a $72,000 ARV leaves no room for a wholesale fee at any price near the list.",
        hook="I buy as-is in East Whitehaven Park and do not need an inspection or a showing.",
    ),
    dict(
        key="kerr", address="1368 Kerr Ave", zip="38106", latlon=(35.1070005, -90.0169292),
        ask=55000, dom=18, dom_src="Redfin",
        cuts="1 cut, $15,000 (Dec 1)", cuts_n=1, beds=3, baths=1.0, sqft=1110,
        sqft_src="inventory; portal hides sq ft", yb=1952, lot="4,770 sq ft (53 x 90 ft)",
        ptype="Single-family detached", apn="048011 00034", zoning="RU-1", mls="MAAR MLS# 10234638",
        source="Zillow (Agent Listed) + Redfin", agent="Syerra Lynks",
        brokerage="Keller Williams", phone="not published on the portal",
        url="https://www.redfin.com/TN/Memphis/1368-Kerr-Ave-38106/home/60586532",
        remarks=['"New roof 11/12/2026  Sold as-is  Tenant Occupied!! DO NOT DISTURB TENANT!!"',
                 '"Long term tenant. Currently renting for $835/month"'],
        distress=[("sold as-is", "physical / as-is"), ("price cut", "seller motivation"),
                  ("tenant occupied", "financing / possession")],
        condition=["New roof 11/12/2026. Electrical panel and water heater permits final 10/07/2020.",
                   "No HVAC permit on a 1952 build - carried as an add-on.",
                   "Tenant in place at $835/month, long-term; showings restricted.",
                   "Bed count conflict: public record 2 beds, MLS tile 3 beds. Underwritten as 3.",
                   "2025 tax $633 on a $12,000 assessment; sold 2/13/2015 for $55,250."],
        tier="Medium", tier_why="As-is sale with a tenant in place and no interior disclosure.",
        addons=[("Full HVAC", 9000, "1952 build, no replacement permit")],
        avm=49516, avm_trusted=True, avm_note="Redfin AVM $49,516 - 35% below the comp median.",
        comps=[
            C("1380 Gill Ave", "2026-07-06", 110000, 3, 2.0, 1114, 35.107579805617, -90.016333068731),
            C("1439 Pillow St", "2026-08-03", 75000, 3, 1.0, 1582, 35.107282181838, -90.015008799014),
            C("1434 Rayner St", "2026-06-30", 80000, 3, 1.0, 1420, 35.106893114526, -90.011481706475),
            C("1410 Hemlock St", "2026-07-31", 28000, 3, 1.0, 1032, 35.108465755279, -90.02266603979),
            C("1713 Foster Ave", "2026-09-04", 77000, 3, 1.0, None, 35.112397340201, -90.005364963328),
            C("1100 Rozelle St", "2026-08-21", 70000, 3, 1.0, None, 35.116182446737, -90.006173989694),
        ],
        wedge="The seller already paid for a new roof in November and still cut $15,000 - they have spent money and want out. The friction for them is the tenant: retail buyers need showings and the listing says 'DO NOT DISTURB TENANT'. The wedge is that we never need to see the inside, we take the lease and the tenant as-is, and we ask for nothing. That removes the seller's main objection to a discounted price.",
        hook="I do not need to see the inside. I take the tenant and the lease as-is at $835/month, with no inspection and no repair requests.",
    ),
    dict(
        key="tulane", address="4975 Tulane Rd", zip="38109", latlon=(35.0126764, -90.0433835),
        ask=49900, dom=87, dom_src="Zillow (76 cumulative)",
        cuts="3 cuts, $30,000 total ($79,900 > $69,900 > $64,900 > $49,900; last 12/3/2026)",
        cuts_n=3, beds=3, baths=1.0, sqft=1127, sqft_src="Zillow", yb=1968,
        lot="0.34 ac (158 x 227 ft)", ptype="Single-family detached", apn="076114 00015",
        zoning="not captured", mls="MAAR MLS# 10230219",
        source="Zillow (Agent Listed) + Redfin", agent="Michelle Woodland-Lidster",
        brokerage="Mainstay Brokerage, LLC", phone="678-281-9234",
        url="https://www.redfin.com/TN/Memphis/4975-Tulane-Rd-38109/home/87717306",
        remarks=['"Calling all investors! This 1-story home offers 3 bedrooms and 1,127 square feet ... plenty of potential for your next investment project."',
                 '"Property to be sold as-is. Roof may be tarped and appear different than photos."'],
        distress=[("sold as-is", "physical / as-is"), ("roof tarp", "physical"),
                  ("investor special", "seller motivation"), ("price drop x3", "seller motivation")],
        condition=["Roof may be tarped - roof replacement carried as an add-on.",
                   "1968 build; central heat and air present, age unknown - HVAC carried as an add-on.",
                   "1-car attached carport; brick veneer; 0.34-acre lot.",
                   "2025 tax $1,217 on a $23,075 assessment."],
        tier="Medium", tier_why="Investor special sold as-is with a tarped roof.",
        addons=[("Roof replacement", 10000, "listing says the roof may be tarped"),
                ("Full HVAC", 9000, "1968 build, age not disclosed")],
        avm=42985, avm_trusted=True, avm_note="Redfin AVM $42,985 - 49% below the comp median.",
        comps=[
            C("4791 Gill Dr", "2026-07-17", 113000, 3, 1.5, 1145, 35.0176509, -90.0525724),
            C("4923 Berta Rd", "2026-10-19", 20000, 2, 1.0, None, 35.0140183, -90.0461252),
            C("215 Leaning Trees Ln", "2026-11-02", 65000, 3, 1.0, None, 35.0121797, -90.0568918),
            C("4598 Whitepine St", "2026-09-09", 109900, 3, 1.5, None, 35.0231744, -90.0441532),
            C("554 Howard Dr", "2026-01-15", 125000, 4, 2.0, 1200, 35.0117476, -90.045321),
            C("336 Burwood Dr", "2026-07-02", 62000, 3, 1.5, None, 35.0175748, -90.0528121),
        ],
        wedge="Three cuts in six weeks, a tarped roof and an investor call-out - the seller is openly asking for a contractor. The wedge is that we price the roof and the unknowns in ourselves and close without an inspection. The obstacle is the comp set: nothing qualifies inside half a mile and the four sales within a mile range from $62,000 to $113,000.",
        hook="I price the roof and the as-is condition in myself - no inspection, no repair requests, 14-day close.",
    ),
]

# --------------------------------------------------------------------------- Stage 1 verification outcome
SURVIVORS_EXTRA = [
    dict(address="1654 Ely St", zip="38106", ask=49900, status="DISQUALIFIED at verification",
         reason="Channel: co-listed on Auction.com (lender-owned auction). Zillow shows 'Also listed on MAAR, Auction.com'; public record shows a 6/3/2026 sale at $102,547, consistent with a foreclosure acquisition. Permitted-source rule excludes Auction.com and bank REOs.",
         evidence="Zillow detail page 42146474; built 1958, 3/1, 831 sq ft, 110 DOM, 3 cuts to $49,900, Section 8 tenant at ~$1,000/mo."),
    dict(address="3451 Birdsong Ferry Rd", zip="38118", ask=49900, status="DISQUALIFIED at Gate 1/2 after comping",
         reason="2-bed with no 2-bed sold comp within 1.0 mi in 6 months (all six nearby sales are 3-4 bed) and an implied 2-bed ARV of ~$54,000 (3/1, 1,000 sq ft sale at 3394 Point Pleasant Ave) - below the $85,000 two-bed floor.",
         evidence="Redfin detail page 87633715; built 1972, 2/1, 1,002 sq ft, 201 DOM, 5 cuts to $49,900; AVM $45,896."),
]

DROPS = [
    ("2157 Wabash Ave", "38114", 23000, "Seller bans assignments", '"No Wholesalers, No Assignments, No Seller Financing ... Cash ONLY ... MUST SHOW PROOF OF FUNDS"', "Zillow 42171027"),
    ("3044 Green Rd", "38109", 25000, "Gate 3 - built 1934; short sale", "Built 1934; 'Seller attempting short sale, will require bank approval'", "Redfin 87711243"),
    ("432 W Peebles Rd", "38109", 37500, "Gate 3 - built 1923", "Built 1923 (public record); ask cut to $37,500", "Redfin 87617302"),
    ("2055 Burnham Ave", "38127", 49000, "Gate 3 - built 1925", "Built 1925; 2/2, 1,574 sq ft", "Zillow 42225801"),
    ("778 S Parkway E", "38106", 50000, "Gate 3 - built 1912; seller refuses assignment", "Built 1912; 'Seller will not consider seller financing or assignment of contract offers'", "Homes.com mn224ysp5xxmg"),
    ("3506 Kensett Dr", "38127", 52000, "Seller bans assignments", '"Assignable Offers will not be considered"; owner-agent', "Redfin tile / raw capture"),
    ("1456 N Hollywood St", "38108", 58000, "Gate 3 - built 1927", "Built 1927; 2/1, 912 sq ft", "Zillow 42159254"),
    ("1401 Michigan St", "38106", 60000, "Gate 3 - built 1939", "Built 1939; 3/2, 1,021 sq ft", "Zillow 2078132189"),
    ("2469 Dexter Ave", "38108", 60000, "Gate 3 - built 1930", "Built 1930; 3/1, 1,147 sq ft", "Zillow 42159112"),
    ("890 Craft Rd", "38116", 65000, "Off market; Gate 3 - built 1884", "Off market - last sold 11/13/2019 for $45,000; built 1884", "Redfin 87718232"),
    ("5433 Loch Lomond Rd", "38116", 65000, "Channel - auction", '"SOLD THRU AUCTION"; 5% buyer premium, seller addendum, OFAC clearance', "Redfin 87723574"),
    ("487 E Gage Ave", "38106", 69900, "Seller bans assignments", '"No wholesalers, contract assignments, or seller financing"', "Redfin 60641585"),
    ("4254 Sidney Rd", "38116", 69900, "Under contract", "Status: Pending as of 12/7/2026 (149 DOM, built 1964)", "Redfin 87718841"),
    ("3172 Manhattan Ave", "38112", 74950, "Gate 3 - built 1940; portfolio-only sale", "Built 1940; 'Owner is selling properties as a large package only and will not sell separately' (8 listings, $906,000)", "Zillow 42152069"),
    ("1570 E McLemore Ave", "38106", 84900, "Gate 3 - built 1929", "Built 1929; 4/2, 2,338 sq ft", "Zillow 42142390"),
    ("914 Crockett St", "38107", 85000, "Gate 3 - built 1948", "Built 1948; 3/2, 1,599 sq ft", "Zillow 42132781"),
    ("855 Dickinson St", "38107", 86000, "Channel - bank REO (VA); Gate 3 - built 1929", '"OWNED BY THE SECRETARY OF VETERAN AFFAIRS"; foreclosed 3/24/2026; built 1929", "Zillow 42149701'),
    ("3725 Wax Myrtle Dr", "38115", 93999, "Seller bans assignments", '"NO wholesale, assignment or creative financing offers will be accepted"', "Zillow 161606186"),
    ("3562 Fuller Rd", "38118", 95000, "Gate 3 - built 1945", "Built 1945; 4/2, 1,901 sq ft", "Zillow 42231197"),
    ("2628 Burns Ave", "38114", 100000, "Channel - bank REO; Gate 3 - built 1940", '"Bank foreclosure"; listed by bank 11/27/2026; built 1940', "Zillow 42171610"),
    ("5578 Cottonwood Rd", "38115", 100000, "Channel - auction", '"PROPERTY BEING SOLD THRU AUCTION"; 5% buyer premium', "Zillow 42240274"),
    ("3054 Coleman Ave", "38112", 90000, "Gate 3 - built 1947; 30-property portfolio sale",
     '"Investors only. rental property with an active lease in place. Currently leased at $900 per month. This property is part of a 30-property package."; built 1947',
     "Redfin 60590926 / Zillow 42179058"),
]


# --------------------------------------------------------------------------- computation
def analyse(s):
    rows = []
    for c in s["comps"]:
        r = dict(c)
        r["dist"] = hav(s["latlon"], c["latlon"])
        r["months"] = months(c["sold"])
        r["ppsf"] = c["price"] / c["sqft"] if c["sqft"] else None
        r["sqft_delta"] = (c["sqft"] - s["sqft"]) / s["sqft"] if c["sqft"] else None
        r["beds_ok"] = abs(c["beds"] - s["beds"]) <= 1
        r["date_ok"] = r["months"] is None or r["months"] <= 6.0
        r["reasons"] = []
        if c["exclude"]:
            r["reasons"].append(c["exclude"])
        if not r["beds_ok"]:
            r["reasons"].append(f"{c['beds']} beds (outside +/-1)")
        if not r["date_ok"]:
            r["reasons"].append(f"closed {r['months']:.1f} mo ago")
        rows.append(r)

    for r in rows:
        if r["sqft"] and abs(r["sqft_delta"]) > 0.15:
            r["reasons"].append(f"{r['sqft']:,} sq ft (outside +/-15% of {s['sqft']:,})")

    # Radius: 0.5 mi if it yields 3+ qualifying sales, otherwise the 1.0 mi suburban allowance.
    # The non-market test is made against every sale inside the radius, whatever its bed count
    # or date, so a single distressed transfer cannot drag the median it is tested against.
    for radius in (0.5, 1.0):
        for r in rows:
            r["reasons"] = [x for x in r["reasons"] if not x.startswith("non-market")]
        ctx = [r["price"] for r in rows if r["dist"] <= radius and not r["exclude"]]
        ctx_med = statistics.median(ctx) if ctx else 0
        for r in rows:
            if r["dist"] <= radius and ctx_med and r["price"] < 0.5 * ctx_med:
                r["reasons"].append(
                    f"non-market transfer ({money(r['price'])} = {r['price'] / ctx_med:.0%} of the "
                    f"{money(ctx_med)} in-radius median)")
        pool = [r for r in rows if r["dist"] <= radius and not r["reasons"]]
        if len(pool) >= 3 or radius == 1.0:
            break
    for r in rows:
        if r["dist"] > radius and not r["reasons"]:
            r["reasons"].append(f"{r['dist']:.2f} mi (outside the {radius:.1f} mi radius)")
    qualifying = sorted(pool, key=lambda x: x["dist"])
    used = qualifying[:5]
    for r in qualifying[5:]:
        r["reasons"].append("qualifying, but outside the 3-5 comp cap (5 nearest used)")
    return rows, used, radius, qualifying, ctx_med


def spec_adjustment(s, used):
    adj, notes = 0.0, []
    if used:
        med_b = statistics.median([r["baths"] for r in used])
        short = med_b - s["baths"]
        if abs(short) >= 0.25:
            # short > 0 means the subject has fewer baths than the comp median -> mark down
            pct = max(-0.08, min(0.08, -0.08 * short))
            adj += pct
            notes.append(f"{pct:+.0%} baths (comp median {med_b:g} vs subject {s['baths']:g})")
    sq = [r["sqft"] for r in used if r["sqft"]]
    if len(sq) >= 2:
        med_s = statistics.median(sq)
        d = (s["sqft"] - med_s) / med_s
        if abs(d) > 0.15:
            pct = 0.05 if d > 0 else -0.05
            adj += pct
            notes.append(f"{pct:+.0%} size (comp median {med_s:,.0f} sf vs subject {s['sqft']:,} sf)")
    adj = max(-0.10, min(0.10, adj))
    return adj, notes


def confidence(s, used, arv):
    n = len(used)
    c = 4 if n >= 4 else n
    notes = []
    prices = [r["price"] for r in used]
    spread = (max(prices) - min(prices)) / statistics.median(prices) if prices else 0
    if spread > 0.5:
        c -= 1
        notes.append(f"price range is {spread:.0%} of the median")
    if s["avm"] and abs(arv - s["avm"]) / arv > 0.20:
        if s["avm_trusted"]:
            c -= 1
            notes.append(f"portal AVM is {abs(arv - s['avm']) / arv:.0%} from the comp median")
        else:
            notes.append("portal AVM divergence waived (AVM inconsistent with its own comps)")
    if n >= 3 and sum(1 for r in used if r["sqft"]) < n / 2:
        c -= 1
        notes.append("fewer than half the comps carry verified sq ft")
    if s.get("assessed") and abs(arv - s["assessed"]) / arv > 0.20:
        c -= 1
        notes.append(f"county appraised value is {abs(arv - s['assessed']) / arv:.0%} below the comp median")
    if any(r["sold"] is None for r in used):
        c = min(c, 2)
        notes.append("a comp has no verified closing date")
    return max(1, min(5, c)), spread, notes


def underwrite(s):
    rows, used, radius, qualifying, ctx_med = analyse(s)
    adj, adj_notes = spec_adjustment(s, used)
    med = statistics.median([r["price"] for r in used]) if used else 0
    all_med = statistics.median([r["price"] for r in qualifying]) if qualifying else 0
    arv = round(med * (1 + adj) / 500) * 500 if used else 0
    conf, spread, conf_notes = confidence(s, used, arv)
    base = s["sqft"] * RATES[s["tier"]]
    addons = sum(a[1] for a in s["addons"])
    rehab = base + addons
    cap = arv * 0.70 - rehab
    mao = cap - FEE
    if s["dom"] <= 14:
        pct = 0.90
    elif s["dom"] <= 45:
        pct = 0.85
    else:
        pct = 0.775
    anchor = mao * pct if mao > 0 else 0

    def mao_at(arv_x, rehab_x):
        return arv_x * 0.70 - rehab_x - FEE

    light = s["sqft"] * RATES["Light"]
    heavy = s["sqft"] * RATES["Heavy"] + addons
    sens = [
        ("Base case (comp ARV, " + s["tier"].lower() + " rehab + add-ons)", arv, rehab),
        ("Portal AVM as ARV", s["avm"], rehab),
        ("Comp ARV, light rehab + add-ons", arv, light + addons),
        ("Comp ARV, light rehab, no add-ons", arv, light),
        ("Comp ARV, heavy rehab + add-ons", arv, heavy),
    ]
    if s.get("assessed"):
        sens.insert(2, ("County appraised value as ARV", s["assessed"], rehab))
    sens = [(lbl, a, rh, mao_at(a, rh)) for lbl, a, rh in sens]

    floor = 85000 if s["beds"] == 2 else 75000
    gate2 = arv >= floor
    if not gate2:
        verdict = "NO DEAL - GATE 2"
        line = (f"ARV {money(arv)} is below the {money(floor)} Gate 2 floor for a {s['beds']}-bed. "
                f"Disqualified on the buy box, independent of the offer math.")
    elif mao <= 0:
        verdict = "NO DEAL"
        line = f"MAO is negative ({money(mao)}). The 70% rule minus rehab and the $10,000 fee leaves nothing at any price."
    elif mao < 0.40 * s["ask"]:
        verdict = "NO DEAL"
        line = f"MAO {money(mao)} is {mao / s['ask']:.0%} of the {money(s['ask'])} list. No realistic offer clears the formula."
    elif mao < 0.70 * s["ask"]:
        verdict = "MARGINAL"
        line = f"MAO {money(mao)} is {mao / s['ask']:.0%} of the {money(s['ask'])} list. Only a deep-discount offer clears the formula."
    else:
        verdict = "VIABLE"
        line = f"MAO {money(mao)} is {mao / s['ask']:.0%} of the {money(s['ask'])} list."
    return dict(rows=rows, used=used, radius=radius, qualifying=qualifying, all_med=all_med,
                ctx_med=ctx_med,
                gate2=gate2, adj=adj, adj_notes=adj_notes, med=med, arv=arv,
                conf=conf, spread=spread, conf_notes=conf_notes, base=base, addons=addons, rehab=rehab,
                cap=cap, mao=mao, anchor=anchor, anchor_pct=pct, verdict=verdict, verdict_line=line,
                sens=sens, mao_pct_list=mao / s["ask"] if s["ask"] else 0)


# --------------------------------------------------------------------------- dossier
def gate_table(s, r):
    g1 = (f"{s['beds']} beds, {s['sqft']:,} sq ft - 3+ beds accepted, under 4,000 sq ft"
          if s["beds"] >= 3 else
          f"{s['beds']} beds, {s['sqft']:,} sq ft (>=900); ARV {money(r['arv'])} (>= $85,000); "
          f"{len(s.get('two_bed_comps', []))} two-bed sales within 1.0 mi / 6 mo (>=3)")
    res1 = "PASS" if s["beds"] >= 3 or len(s.get("two_bed_comps", [])) >= 3 else "FAIL"
    return [
        ("Gate 0 - property type", "SFR or 2-4 units; no mobile/modular, land, commercial, 5+ units, unverified condo",
         s["ptype"], "PASS"),
        ("Gate 1 - beds & size", "1-bed forbidden; 2-bed needs >=900 sq ft + ARV >=$85,000 + >=3 two-bed comps; 3+ beds OK",
         g1, res1),
        ("Gate 2 - ARV band", "$75,000-$500,000 ($85,000 floor for 2-beds)",
         f"{money(r['arv'])} (comp median {money(r['med'])} {r['adj']:+.0%})", "PASS" if r["arv"] >= (85000 if s["beds"] == 2 else 75000) else "FAIL"),
        ("Gate 3 - year built", ">=1950 (pre-1950 only in OH, case by case)", str(s["yb"]), "PASS" if s["yb"] >= 1950 else "FAIL"),
        ("Distress matrix", ">=1 physical, financing or seller-motivation keyword",
         "; ".join(f"{k} ({c})" for k, c in s["distress"]), "PASS"),
        ("Source / channel", "Permitted portals only; no auction, REO, sheriff/tax, institutional",
         s["source"] + " - " + s["mls"], "PASS"),
        ("Assignment", "Seller must allow assignment of contract",
         "No restriction in the public remarks", "PASS"),
    ]


def outreach(s, r):
    first = s["agent"].split()[0]
    if r["mao"] > 0:
        offer = money(round(r["anchor"] / 100) * 100)
        ceiling = money(round(r["mao"] / 100) * 100)
        money_line = (f"Offer: {offer} cash, 14-day close, no financing contingency, no inspection period, "
                      f"no repair requests. I can go to {ceiling} if title is clean and the seller can close "
                      f"inside 30 days.")
        guard = ""
    else:
        money_line = ("Offer: [NO FORMULA-SUPPORTED OFFER - the 70% rule leaves "
                      f"{money(r['mao'])} at the comp ARV. Do not send this until the ARV is re-underwritten.]")
        guard = ("> **Do not send.** The formula produces a negative MAO at the current ARV. "
                 "This script is here so the file is complete, not because the numbers support an offer.\n\n")
    return (
        f"{guard}"
        f"**Subject:** Cash, as-is, 14-day close - {s['address']}\n\n"
        f"Hi {first},\n\n"
        f"I saw {s['address']} is at {money(s['ask'])} after {s['cuts_n']} price cut"
        f"{'s' if s['cuts_n'] != 1 else ''} and {s['dom']} days on the market. {s['hook']}\n\n"
        f"{money_line}\n\n"
        f"I will send proof of funds with the offer and use a local title company. If the seller will "
        f"consider it, I can have a signed purchase agreement to you within the hour.\n\n"
        f"{first}, is the seller open to that number? If not, what is the lowest they would take?\n\n"
        f"Thanks,\n[Your name]\n[Your company]\n[Your phone]"
    )


def dossier(s, r):
    L = []
    A = L.append
    A("# IBUYHOMES QUALIFIED DEAL DOSSIER")
    A(f"## {s['address']}, Memphis, TN {s['zip']}")
    A("")
    A(f"**VERDICT: {r['verdict']}** - {r['verdict_line']}")
    A("")
    A(f"*Portal snapshot {AS_OF.isoformat()}. Comps: Redfin AVM comparable-sales endpoint and Homes.com sold lists; "
      f"distances are haversine from portal coordinates. Template rebuilt from the directive's section list - "
      f"see README.*")
    A("")
    A("### PROPERTY / SOURCE / SPECS")
    A(f"- **Property:** {s['address']}, Memphis, TN {s['zip']} - {s['ptype']}")
    A(f"- **Source:** {s['source']} - {s['mls']}")
    A(f"- **Listing URL:** {s['url']}")
    A(f"- **List price:** {money(s['ask'])} | **DOM:** {s['dom']} ({s['dom_src']}) | **Price reductions:** {s['cuts']}")
    A(f"- **Specs:** {s['beds']} beds | {s['baths']:g} baths | {s['sqft']:,} sq ft ({s['sqft_src']}) | built {s['yb']} | lot {s['lot']}")
    A(f"- **Parcel / zoning:** {s['apn']} | {s['zoning']}")
    A("")
    A("### BUY-BOX CRITERIA VERIFICATION")
    A("| Gate | Requirement | This property | Result |")
    A("|---|---|---|---|")
    for g, req, val, res in gate_table(s, r):
        A(f"| {g} | {req} | {val} | **{res}** |")
    A("")
    A("### DISTRESS FLAGS")
    for k, cat in s["distress"]:
        A(f"- **{k}** - {cat}")
    A("")
    A("Listing language:")
    for q in s["remarks"]:
        A(f"- {q}")
    blob = ' ' + _norm(' '.join(s["remarks"])) + ' '
    neg = [t for t in NEGATIVE if (' ' + _norm(t) + ' ') in blob
           and not (t == 'luxury' and ' luxury vinyl ' in blob)]
    if neg:
        A(f"- **Negative keywords (directive bank, weight -3):** {', '.join(neg)} - the listing reads as "
          f"renovated or turnkey rather than distressed; the distress pass rests on the terms listed above.")
    A("")
    A("### CONDITION AUDIT")
    for c in s["condition"]:
        A(f"- {c}")
    A(f"- **Rehab tier:** {s['tier']} (${RATES[s['tier']]}/sq ft) - {s['tier_why']}")
    A("")
    A("### UNDERWRITING & SPREAD")
    A(f"**Sold comps** (radius used: {r['radius']:.1f} mi; {len(r['used'])} qualifying of {len(r['rows'])} reviewed)")
    A("")
    A("| # | Address | Sold | Price | Beds/Baths | Sq ft | $/sq ft | Distance | Used |")
    A("|---|---|---|---|---|---|---|---|---|")
    for i, c in enumerate(sorted(r["rows"], key=lambda x: x["dist"]), 1):
        used = not c["reasons"]
        why = "" if used else " - " + "; ".join(c["reasons"])
        A(f"| {i} | {c['name']} | {c['sold'] or 'n/a'} | {money(c['price'])} | {c['beds']}/{c['baths']:g} | "
          f"{c['sqft'] or '-'} | {money(c['ppsf']) if c['ppsf'] else '-'} | {c['dist']:.2f} mi | "
          f"{'YES' if used else 'no'}{why} |")
    A("")
    A(f"- **Comp median:** {money(r['med'])} ({len(r['used'])} comps, range {money(min(c['price'] for c in r['used']))}"
      f"-{money(max(c['price'] for c in r['used']))})" if r["used"] else "- **Comp median:** n/a")
    if len(r["qualifying"]) > len(r["used"]):
        A(f"- **Beyond the cap:** {len(r['qualifying'])} sales qualify in total; the 5 nearest are used per the "
          f"3-5 comp rule. Median of all {len(r['qualifying'])} would be {money(r['all_med'])}.")
    A("- **Filters not verifiable from the data:** comp age (year built) and turnkey condition are not exposed by "
      "the AVM payload, so 'similar age' and 'turnkey' were not machine-checked. The +/-15% sq ft rule is applied "
      "only where the comp's sq ft is published.")
    A(f"- **In-radius context median (all sales, any bed count):** {money(r['ctx_med'])} - used only to "
      f"identify non-market transfers (anything under 50% of it is excluded and disclosed above)")
    A(f"- **Spec adjustment:** {r['adj']:+.0%}" + (" - " + "; ".join(r["adj_notes"]) if r["adj_notes"] else " - none needed"))
    A(f"- **ARV: {money(r['arv'])}**  **[ARV CONFIDENCE: {r['conf']}/5]**")
    A(f"- **Confidence notes:** {'; '.join(r['conf_notes']) if r['conf_notes'] else 'comp set is tight and verified'}")
    A(f"- **Cross-check:** {s['avm_note']}")
    if s.get("assessed"):
        A(f"- **County appraised value (2025 assessment / 0.25):** {money(s['assessed'])}")
    A("")
    A("**Rehab budget**")
    A("")
    A("| Item | Basis | Amount |")
    A("|---|---|---|")
    A(f"| {s['tier']} rehab | {s['sqft']:,} sq ft x ${RATES[s['tier']]}/sq ft | {money(r['base'])} |")
    for name, amt, ev in s["addons"]:
        A(f"| {name} | {ev} | {money(amt)} |")
    A(f"| **Total** | | **{money(r['rehab'])}** |")
    A("")
    A("**Offer math**")
    A("")
    A("| Line | Formula | Amount |")
    A("|---|---|---|")
    A(f"| ARV | comp median {r['adj']:+.0%} | {money(r['arv'])} |")
    A(f"| 70% of ARV | {money(r['arv'])} x 0.70 | {money(r['arv'] * 0.70)} |")
    A(f"| less rehab | | ({money(r['rehab'])}) |")
    A(f"| **IBUYHOMES Target Buy-In** | ARV x 70% - rehab | **{money(r['cap'])}** |")
    A(f"| less assignment fee | | ({money(FEE)}) |")
    A(f"| **MAO** | Target Buy-In - $10,000 | **{money(r['mao'])}** |")
    if r["mao"] > 0:
        A(f"| **Cash anchor** | MAO x {r['anchor_pct']:.1%} (DOM {s['dom']}"
          f"{', multiple cuts' if s['cuts_n'] > 1 else ''}) | **{money(r['anchor'])}** |")
        A(f"| List price | | {money(s['ask'])} ({r['mao_pct_list']:.0%} of list is the most the formula allows) |")
    else:
        A(f"| Cash anchor | n/a - MAO is not positive | - |")
        A(f"| List price | | {money(s['ask'])} |")
    A("")
    A("**Sensitivity**")
    A("")
    A("| Scenario | ARV | Rehab | MAO |")
    A("|---|---|---|---|")
    for lbl, a, rh, m in r["sens"]:
        A(f"| {lbl} | {money(a)} | {money(rh)} | {money(m)} |")
    A("")
    if r["verdict"] == "MARGINAL":
        be = (0.70 * s["ask"] + r["rehab"] + FEE) / 0.70
        A(f"Breakeven ARV at the list price: {money(be)}. The spread only exists if the ARV holds and the rehab "
          f"comes in at or below the budget.")
        A("")
    A("### DEAL CONTACT")
    A(f"- **Listing agent:** {s['agent']}")
    A(f"- **Brokerage:** {s['brokerage']}")
    A(f"- **Phone:** {s['phone']}")
    A(f"- **MLS:** {s['mls']}")
    A(f"- **Portal:** {s['url']}")
    A("- **Route:** portal contact form or the brokerage main line; ask for the listing agent by name and reference the MLS number.")
    A("")
    A("### PSYCHOLOGICAL WEDGE")
    A(s["wedge"])
    A("")
    A("### READY-TO-SEND OUTREACH SCRIPT")
    A(outreach(s, r))
    A("")
    return "\n".join(L)


def main():
    os.makedirs(os.path.join(HERE, "dossiers"), exist_ok=True)
    results = []
    for s in SUBJECTS:
        r = underwrite(s)
        results.append((s, r))

    order = {"VIABLE": 0, "MARGINAL": 1, "NO DEAL": 2}
    results.sort(key=lambda x: (order.get(x[1]["verdict"], 3), -x[1]["mao"]))

    with open(os.path.join(HERE, "stage2_underwriting.csv"), "w", newline="") as f:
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

    ddir = os.path.join(HERE, "dossiers")
    for fn in os.listdir(ddir):
        if fn.endswith(".md"):
            os.remove(os.path.join(ddir, fn))
    for i, (s, r) in enumerate(results, 1):
        slug = s["address"].lower().replace(" ", "-")
        with open(os.path.join(HERE, "dossiers", f"{i:02d}-{slug}.md"), "w") as f:
            f.write(dossier(s, r))

    with open(os.path.join(HERE, "verified_candidates.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["address", "zip", "ask", "beds", "baths", "sqft", "year_built", "dom", "status",
                    "stage2_verdict", "arv", "mao", "evidence"])
        for s, r in results:
            w.writerow([s["address"], s["zip"], s["ask"], s["beds"], s["baths"], s["sqft"], s["yb"], s["dom"],
                        "PASSED - dossier issued", r["verdict"], r["arv"], round(r["mao"]), s["url"]])
        for e in SURVIVORS_EXTRA:
            w.writerow([e["address"], e["zip"], e["ask"], "", "", "", "", "", e["status"], "n/a", "", "",
                        e["reason"] + " | " + e["evidence"]])

    with open(os.path.join(HERE, "verification_drops.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["address", "zip", "ask_at_verification", "drop_reason", "evidence", "source"])
        for d in DROPS:
            w.writerow(d)

    print(f"{'ADDRESS':26s} {'ASK':>9s} {'COMPS':>5s} {'ARV':>9s} {'CONF':>4s} {'REHAB':>9s} {'MAO':>9s} "
          f"{'ANCHOR':>9s} {'MAO/LIST':>8s}  VERDICT")
    for s, r in results:
        print(f"{s['address']:26s} {money(s['ask']):>9s} {len(r['used']):>5d} {money(r['arv']):>9s} "
              f"{r['conf']:>4d} {money(r['rehab']):>9s} {money(r['mao']):>9s} "
              f"{(money(r['anchor']) if r['anchor'] else '-'):>9s} {r['mao_pct_list']:>7.0%}  {r['verdict']}")
    print()
    for s, r in results:
        if r["verdict"] != "NO DEAL":
            print(f"--- {s['address']} sensitivity ---")
            for lbl, a, rh, m in r["sens"]:
                print(f"   {lbl:44s} ARV {money(a):>9s}  rehab {money(rh):>8s}  MAO {money(m):>9s}")


if __name__ == "__main__":
    main()
