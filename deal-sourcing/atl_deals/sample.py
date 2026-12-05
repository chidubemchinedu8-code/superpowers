"""Realistic Atlanta seed data.

Includes neighborhoods that actually exist inside the Atlanta city limits plus
the close-in suburbs wholesale buyers work (East Point, College Park, Decatur,
Clarkston, Stone Mountain, Forest Park, Riverdale, Hapeville), with genuine
lat/lon clusters so distance-based comp selection is exercised for real.

Every address is synthetic-but-plausible. Nothing here is a real listing, a real
seller, or a real agent. Phone numbers use the 555-01xx range reserved for
fiction. Swap in a real feed before acting on anything.
"""

from __future__ import annotations

import csv
import json
import random
from pathlib import Path

SEED = 20261204

# name, lat, lon, typical $/sqft for a renovated sale, typical year built
HOODS = {
    "East Point": (33.6796, -84.4394, 168, 1962),
    "College Park": (33.6534, -84.4494, 175, 1965),
    "Hapeville": (33.6601, -84.4102, 182, 1958),
    "Forest Park": (33.6226, -84.3696, 142, 1968),
    "Riverdale": (33.5726, -84.4133, 138, 1972),
    "Decatur": (33.7748, -84.2963, 245, 1955),
    "Clarkston": (33.8096, -84.2402, 172, 1964),
    "Stone Mountain": (33.8082, -84.1702, 158, 1971),
    "West End": (33.7377, -84.4238, 165, 1948),
    "Pittsburgh": (33.7306, -84.4041, 152, 1949),
    "Cascade Heights": (33.7301, -84.4741, 178, 1966),
    "Grove Park": (33.7735, -84.4590, 168, 1957),
    "Kirkwood": (33.7565, -84.3352, 268, 1940),
    "East Atlanta": (33.7405, -84.3434, 258, 1947),
    "Lakewood Heights": (33.7043, -84.3802, 148, 1953),
    "Capitol View": (33.7185, -84.4091, 158, 1950),
    "Summerhill": (33.7373, -84.3870, 225, 1940),
    "Adamsville": (33.7624, -84.5114, 142, 1964),
    "Greenbriar": (33.7062, -84.5262, 145, 1968),
    "Tucker": (33.8545, -84.2174, 178, 1974),
    "Sandy Springs": (33.9243, -84.3785, 288, 1985),
    "Brookhaven": (33.8651, -84.3388, 302, 1955),
    "Chamblee": (33.8920, -84.2988, 232, 1960),
    "Doraville": (33.8982, -84.2833, 186, 1962),
    "Norcross": (33.9412, -84.2135, 172, 1980),
    "Mableton": (33.8187, -84.5824, 158, 1976),
    "Fairburn": (33.5637, -84.5816, 142, 1995),
    "Union City": (33.5871, -84.5424, 148, 1988),
    "Redan": (33.7454, -84.1419, 132, 1986),
    "Snellville": (33.8573, -84.0199, 148, 1992),
}

STREETS = [
    "Peachtree", "Pryor", "Main", "Dodson", "Cleveland", "Headland", "Washington",
    "Morrow", "Jonesboro", "Old National", "Flat Shoals", "Glenwood", "Memorial",
    "Candler", "Columbia", "Moreland", "Bouldercrest", "Fayetteville", "River",
    "Spring", "Oak", "Maple", "Dogwood", "Magnolia", "Courtland", "Buford",
    "Lawrenceville", "Roswell", "Ponce de Leon", "Sylvan", "Clifton", "Hosea",
]
SUFFIX = ["St", "Dr", "Rd", "Ave", "Ln", "Ct", "Way", "Trl", "Cir", "Pl"]

FIRST = ["Marcus", "Denise", "Terrell", "Alicia", "Cedric", "Monique", "Darnell", "Keisha",
         "Rodney", "Yolanda", "Andre", "Tasha", "Jerome", "Patrice", "Otis", "Renee",
         "Quinton", "Simone", "Reggie", "Camille"]
LAST = ["Watkins", "Bell", "Freeman", "Dukes", "Hollis", "Pruitt", "Mosley", "Gaines",
        "Rucker", "Teague", "Baptiste", "Whitfield", "Coulter", "Sizemore", "Harpe",
        "Lassiter", "Bunkley", "Ogletree", "Pinkney", "Maddox"]
BROKERAGES = ["Peachtree Realty Partners", "A-Town Property Group", "Chattahoochee Realty",
              "Resurgens Real Estate", "Empire South Realty", "BLVD Property Shop"]

HOT = [
    "Probate sale, sold as-is. Bring your contractor. Needs TLC throughout.",
    "Estate sale. Investor special, cash only. Original condition, roof and HVAC dated.",
    "Motivated seller, must sell. Foundation work needed, priced accordingly.",
    "Fire damage in rear addition. Shell condition, no showings without agent.",
    "Tenant occupied, long-term renter. Sold as-is, cash offer preferred.",
    "Water damage in basement. As-is sale, seller will not make repairs.",
    "Handyman special. Gutted kitchen and baths, all systems need replacement.",
    "Back on market after financing fell through. Needs work, priced to sell.",
    "Priced below market for quick sale. Vacant and easy to show.",
    "Short sale, lender approval required. Deferred maintenance throughout.",
]
WARM = [
    "Dated but livable. New price reflects cosmetic updates needed.",
    "Price reduced. Occupied by owner, relocation timeline is flexible.",
    "Solid bones with original condition kitchen and baths. Sweat equity opportunity.",
    "Back on market. Needs paint and flooring, mechanicals appear serviceable.",
    "Relocation sale. Opportunity for value-add buyer, some deferred maintenance.",
    "Auction listing. Cash offers considered, sold as-is with no disclosures.",
]
NEUTRAL = [
    "Well maintained ranch with updated kitchen. Move-in ready.",
    "Charming bungalow near the park. Recent roof and HVAC.",
    "Spacious home with fenced yard and detached garage.",
    "Nice lot, mature trees, close to schools and shopping.",
]
TURNKEY = [
    "Fully renovated. New construction finishes throughout, turnkey.",
    "Like new, brand new build by local builder. Model home finishes.",
]

PROP_MIX = [("SFR", 80), ("TOWNHOUSE", 7), ("CONDO", 7), ("MANUFACTURED", 2), ("MULTI", 4)]
BUILDINGS = {
    "Park Place Condominiums": "Park Place Condominiums",
    "Lenox Green Townhomes": "Lenox Green Townhomes",
    "Riverbend Villas": "Riverbend Villas",
}


def _pick(rng: random.Random, pairs):
    total = sum(w for _, w in pairs)
    r = rng.uniform(0, total)
    acc = 0
    for value, weight in pairs:
        acc += weight
        if r <= acc:
            return value
    return pairs[-1][0]


def _phone(rng: random.Random) -> str:
    return f"({rng.choice(['404','470','678','770'])}) 555-01{rng.randint(0,99):02d}"


def _email(rng: random.Random, name: str, domain: str) -> str:
    first, _, last = name.partition(" ")
    return f"{first.lower()}.{last.lower()}@{domain}".replace(" ", "")


def _house_number(rng) -> int:
    return rng.randint(100, 4999)


def generate(today_iso: str = "2026-12-04") -> tuple[list[dict], list[dict]]:
    import datetime as dt

    rng = random.Random(SEED)
    today = dt.date.fromisoformat(today_iso)
    hoods = list(HOODS.items())

    listings: list[dict] = []
    comps: list[dict] = []
    used_addresses: set[str] = set()

    def address(hood):
        for _ in range(20):
            addr = f"{_house_number(rng)} {rng.choice(STREETS)} {rng.choice(SUFFIX)}"
            if (addr, hood) not in used_addresses:
                used_addresses.add((addr, hood))
                return addr
        return f"{_house_number(rng)} {rng.choice(STREETS)} {rng.choice(SUFFIX)}"

    # ---- sold comps: 3-7 per neighborhood, 0-14 months old ----------------
    comp_id = 1
    for hood, (lat, lon, ppsf, yr) in hoods:
        for _ in range(rng.randint(6, 9)):
            ptype = _pick(rng, [("SFR", 84), ("TOWNHOUSE", 8), ("CONDO", 8)])
            beds = rng.choice([3, 3, 3, 4, 4, 2, 5])
            sqft = int(rng.gauss({2: 1150, 3: 1520, 4: 1980, 5: 2450}[beds], 190))
            sqft = max(780, min(3900, sqft))
            sold_ppsf = ppsf * rng.uniform(0.86, 1.18)
            sold_age = rng.randint(5, 420)
            sold_date = today - dt.timedelta(days=sold_age)
            building = ""
            if ptype in {"CONDO", "TOWNHOUSE"}:
                building = rng.choice(list(BUILDINGS))
                sqft = max(900, min(2200, int(rng.gauss(1450, 180))))
            comps.append(
                {
                    "listing_id": f"CMP{comp_id:04d}",
                    "address": address(hood),
                    "subdivision": f"{hood.split()[0]} {rng.choice(['Heights','Village','Park','Estates','Grove'])}",
                    "building": building,
                    "latitude": round(lat + rng.uniform(-0.011, 0.011), 6),
                    "longitude": round(lon + rng.uniform(-0.011, 0.011), 6),
                    "property_type": ptype,
                    "bedrooms": beds,
                    "bathrooms": rng.choice([2, 2, 2.5, 3]),
                    "sqft": sqft,
                    "sold_price": int(round(sqft * sold_ppsf, -3)),
                    "sold_date": sold_date.isoformat(),
                }
            )
            comp_id += 1

    # ---- active listings: ~110 -------------------------------------------
    for i in range(115):
        hood, (lat, lon, ppsf, yr) = rng.choice(hoods)
        ptype = _pick(rng, PROP_MIX)
        beds = _pick(rng, [(1, 3), (2, 13), (3, 46), (4, 30), (5, 8)])
        sqft_mean = {1: 780, 2: 1080, 3: 1540, 4: 2010, 5: 2540}[beds]
        sqft = int(rng.gauss(sqft_mean, 210))
        if ptype in {"CONDO", "TOWNHOUSE"}:
            sqft = max(820, min(2400, int(rng.gauss(1420, 190))))
        sqft = max(620, min(4600, sqft))

        tier = _pick(rng, [("hot", 34), ("warm", 26), ("neutral", 27), ("turnkey", 13)])
        if tier == "turnkey":
            remarks = rng.choice(TURNKEY)
            ptype = "SFR" if ptype in {"MANUFACTURED", "MULTI"} else ptype
        else:
            remarks = rng.choice({"hot": HOT, "warm": WARM, "neutral": NEUTRAL}[tier])

        year_built = yr + rng.randint(-18, 30)
        if rng.random() < 0.06:
            year_built = rng.randint(1925, 1949)
        if rng.random() < 0.04:
            year_built = rng.randint(2005, 2024)

        arv_ppsf = ppsf * rng.uniform(0.90, 1.14)
        est_value = sqft * arv_ppsf
        # Distressed sellers list below ARV; turnkey lists at or above.
        # A distressed seller lists below ARV; a turnkey owner lists at or above.
        # The spread bands are deliberately wide enough that real wholesale maths
        # (70% ARV − repairs − fee) still produces losers: not every cheap house is
        # a deal, and the pipeline must say so.
        ratio = {
            "hot": rng.uniform(0.36, 0.58),
            "warm": rng.uniform(0.46, 0.66),
            "neutral": rng.uniform(0.66, 0.86),
            "turnkey": rng.uniform(0.95, 1.12),
        }[tier]
        list_price = int(round(est_value * ratio, -3))

        original_price = list_price
        if rng.random() < 0.42:
            original_price = int(round(list_price * rng.uniform(1.03, 1.18), -3))

        dom = (
            rng.randint(70, 210) if tier == "hot"
            else rng.randint(30, 130) if tier == "warm"
            else rng.randint(2, 95)
        )
        list_date = today - dt.timedelta(days=dom)

        agent_name = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
        brokerage = rng.choice(BROKERAGES)
        domain = brokerage.split()[0].lower() + "realty.com"
        no_contact = rng.random() < 0.08

        building = ""
        if ptype in {"CONDO", "TOWNHOUSE"}:
            building = rng.choice(list(BUILDINGS))

        row = {
            "listing_id": f"ATL{100000 + i}",
            "address": address(hood),
            "city": hood if hood in {
                "East Point", "College Park", "Hapeville", "Forest Park", "Riverdale",
                "Decatur", "Clarkston", "Stone Mountain", "Tucker", "Brookhaven",
                "Chamblee", "Doraville", "Norcross", "Mableton", "Fairburn", "Union City",
                "Redan", "Snellville", "Sandy Springs", "Atlanta",
            } else "Atlanta",
            "zip": rng.choice(["30310", "30311", "30315", "30316", "30317", "30318",
                               "30344", "30349", "30032", "30083", "30297", "30274",
                               "30060", "30126", "30213", "30038", "30078", "30331"]),
            "subdivision": f"{hood.split()[0]} {rng.choice(['Heights','Village','Park','Estates','Grove','Manor'])}",
            "building": building,
            "latitude": round(lat + rng.uniform(-0.010, 0.010), 6),
            "longitude": round(lon + rng.uniform(-0.010, 0.010), 6),
            "property_type": ptype,
            "bedrooms": beds,
            "bathrooms": rng.choice([1, 1.5, 2, 2, 2.5, 3, 3.5]),
            "sqft": sqft,
            "year_built": year_built,
            "list_price": list_price,
            "original_price": original_price if original_price != list_price else "",
            "list_date": list_date.isoformat(),
            "days_on_market": dom,
            "standard_status": "Active",
            "remarks": remarks,
            "distress_hints": "" if tier == "turnkey" else (
                "price_reduced" if original_price != list_price else ""
            ),
            "listing_agent_name": "" if no_contact else agent_name,
            "listing_agent_phone": "" if no_contact else _phone(rng),
            "listing_agent_email": "" if no_contact else _email(rng, agent_name, domain),
            "seller_name": "",
            "seller_phone": "",
            "seller_email": "",
        }
        listings.append(row)

    # A handful of FSBO records where the seller is the contact.
    for i in range(6):
        row = dict(listings[i * 7])
        row["listing_id"] = f"FSBO{2000 + i}"
        row["listing_agent_name"] = ""
        row["listing_agent_phone"] = ""
        row["listing_agent_email"] = ""
        owner = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
        row["seller_name"] = owner
        row["seller_phone"] = _phone(rng)
        row["seller_email"] = _email(rng, owner, "gmail.com")
        row["remarks"] = row["remarks"] + " For sale by owner."
        listings.append(row)

    return listings, comps


def _write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def _write_reso_fixture(path: Path, rows: list[dict]) -> None:
    """Same data shaped like a RESO OData response, to prove the adapter maps it."""
    value = []
    for row in rows:
        value.append(
            {
                "ListingKey": row["listing_id"],
                "UnparsedAddress": row["address"],
                "City": row["city"],
                "PostalCode": row["zip"],
                "Latitude": row["latitude"],
                "Longitude": row["longitude"],
                "PropertySubType": row["property_type"],
                "BedroomsTotal": row["bedrooms"],
                "BathroomsTotalInteger": int(float(row["bathrooms"])),
                "LivingArea": row["sqft"],
                "YearBuilt": row["year_built"],
                "ListPrice": row["list_price"],
                "OriginalListPrice": row["original_price"] or row["list_price"],
                "ListingContractDate": row["list_date"],
                "DaysOnMarket": row["days_on_market"],
                "StandardStatus": row["standard_status"],
                "PublicRemarks": row["remarks"],
                "SubdivisionName": row["subdivision"],
                "BuildingName": row["building"],
                "ListAgentFullName": row["listing_agent_name"],
                "ListAgentDirectPhone": row["listing_agent_phone"],
                "ListAgentEmail": row["listing_agent_email"],
                "OwnerName": row["seller_name"],
                "OwnerPhone": row["seller_phone"],
                "OwnerEmail": row["seller_email"],
            }
        )
    path.write_text(
        json.dumps({"@odata.context": "fixture", "value": value}, indent=1),
        encoding="utf-8",
    )


def write_seed(data_dir: Path) -> None:
    listings, comps = generate()
    _write_csv(data_dir / "listings.sample.csv", listings)
    _write_csv(data_dir / "comps.sample.csv", comps)
    _write_reso_fixture(data_dir / "reso_property.sample.json", listings)

    sample_dnc = data_dir / "dnc.sample.csv"
    sample_dnc.write_text(
        "phone,email,reason\n"
        "(404) 555-0100,,\"prior opt-out\"\n"
        ",dnc.example@gmail.com,\"federal DNC\"\n",
        encoding="utf-8",
    )
    consent = data_dir / "consent.sample.csv"
    consent.write_text(
        "phone_or_email,status,date,note\n"
        "(470) 555-0101,opt_in,2026-11-02,\"called us after a mailer\"\n"
        "(678) 555-0102,opt_out,2026-10-14,\"asked not to be contacted\"\n",
        encoding="utf-8",
    )
