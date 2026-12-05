"""CSV ingestion with header aliasing.

Handles three real-world shapes without configuration:

1. RESO/MLS flat exports  (StandardStatus, ListPrice, BedroomsTotal, ...)
2. Common CSV exports from portals/CRMs  (Address, Price, Beds, ...)
3. Our own sample seed file

Metadata columns carried through from the sample seed (`distress_hints`,
`seller_*`, `subdivision`, `building`) are optional everywhere.
"""

from __future__ import annotations

import csv
import io
from typing import Iterable, Iterator

from .core import (
    Contact,
    Listing,
    clean_email,
    normalize_coord,
    normalize_phone,
    normalize_type,
    parse_date,
    parse_float,
    parse_int,
    parse_money,
)

# canonical field -> accepted headers (lowercased, punctuation stripped)
ALIASES: dict[str, tuple[str, ...]] = {
    "source_id": ("listingid", "listing id", "mlsnumber", "mls number", "mls", "id", "sourceid", "listingkey"),
    "address": ("address", "unparsedaddress", "fulladdress", "streetaddress", "propertyaddress", "addressline1"),
    "city": ("city", "town", "municipality"),
    "zip": ("zip", "zipcode", "postalcode", "postcode"),
    "lat": ("latitude", "lat"),
    "lon": ("longitude", "lon", "lng"),
    "property_type": ("propertytype", "type", "propertysubtype", "hometype", "style"),
    "beds": ("bedrooms", "beds", "bedroomstotal", "br", "beds_total"),
    "baths": ("bathrooms", "baths", "bathroomstotalinteger", "bathroomstotal", "ba", "baths_total"),
    "sqft": (
        "livingarea", "sqft", "squarefeet", "sqfootage", "buildingarea",
        "abovegradefinishedarea", "gla",
    ),
    "lot_sqft": ("lotsizesquarefeet", "lotsizeacres", "lotsize", "lotsquarefeet"),
    "year_built": ("yearbuilt", "yrbuilt", "year"),
    "list_price": ("listprice", "price", "askingprice", "currentprice"),
    "original_price": ("originalprice", "originallistprice", "original_list_price"),
    "list_date": ("listingcontractdate", "listdate", "onmarketdate", "date_listed"),
    "dom": ("daysonmarket", "dom", "cumulativedaysonmarket"),
    "status": ("standardstatus", "status", "mlsstatus", "listingstatus"),
    "remarks": ("publicremarks", "remarks", "description", "comments", "agentremarks"),
    "subdivision": ("subdivisionname", "subdivision", "neighborhood", "community"),
    "building": ("buildingname", "complex", "complexname", "building"),
    "hoa": ("hoafee", "associationfee", "hoa", "hoa_monthly"),
    # RESO names things ListAgent*, older exports say ListingAgent*.
    "agent_name": (
        "listingagentfullname", "listagentfullname", "listingagent", "listagent",
        "agentname", "agent",
    ),
    "agent_phone": (
        "listingagentdirectphone", "listagentdirectphone", "listingagentmobilephone",
        "listagentmobilephone", "listingagentphone", "listagentphone", "agentphone",
    ),
    "agent_email": ("listingagentemail", "listagentemail", "agentemail"),
    "seller_name": ("sellername", "ownername", "owner"),
    "seller_phone": ("sellerphone", "ownerphone"),
    "seller_email": ("selleremail", "owneremail"),
    "distress_hints": ("distresshints", "hints", "flags", "signals"),
}


def _norm_header(h: str) -> str:
    """`Days On Market`, `days_on_market`, and `DaysOnMarket` are the same column."""
    return "".join(ch for ch in h.strip().lower() if ch.isalnum())


def _build_map(fieldnames: Iterable[str]) -> dict[str, str]:
    """Map canonical field -> actual source header."""
    present = {_norm_header(h): h for h in fieldnames if h}
    mapping: dict[str, str] = {}
    for canon, aliases in ALIASES.items():
        for alias in aliases:
            key = _norm_header(alias)
            if key in present:
                mapping[canon] = present[key]
                break
    return mapping


def _row_value(row: dict[str, str], mapping: dict[str, str], canon: str) -> str:
    header = mapping.get(canon)
    if not header:
        return ""
    return (row.get(header) or "").strip()


def read_listings(text: str, source: str = "csv") -> list[Listing]:
    reader = csv.DictReader(io.StringIO(text))
    mapping = _build_map(reader.fieldnames or [])
    if "address" not in mapping or "list_price" not in mapping:
        raise ValueError(
            "Could not find address/price columns. Headers seen: "
            + ", ".join(reader.fieldnames or [])
        )
    out: list[Listing] = []
    for i, row in enumerate(reader):
        v = lambda f: _row_value(row, mapping, f)  # noqa: E731
        sid = v("source_id") or f"row{i + 1}"
        listing = Listing(
            source=source,
            source_id=sid,
            address=v("address"),
            city=v("city"),
            zip=v("zip"),
            lat=normalize_coord(v("lat")),
            lon=normalize_coord(v("lon"), longitude=True),
            property_type=normalize_type(v("property_type")),
            beds=parse_int(v("beds")),
            baths=parse_float(v("baths")),
            sqft=parse_int(v("sqft")),
            lot_sqft=parse_int(v("lot_sqft")),
            year_built=parse_int(v("year_built")),
            list_price=parse_money(v("list_price")),
            original_price=parse_money(v("original_price")) or None,
            list_date=parse_date(v("list_date")),
            dom=parse_int(v("dom")),
            status=(v("status") or "Active").lower(),
            remarks=v("remarks"),
            subdivision=v("subdivision"),
            hoa=parse_money(v("hoa")),
            listing_agent=Contact(
                name=v("agent_name"),
                phone=normalize_phone(v("agent_phone")),
                email=clean_email(v("agent_email")),
            ),
            seller=Contact(
                name=v("seller_name"),
                phone=normalize_phone(v("seller_phone")),
                email=clean_email(v("seller_email")),
            ),
            flags={},
        )
        hints = v("distress_hints")
        if hints:
            listing.flags["distress_hints"] = [
                h.strip() for h in hints.replace("|", ",").split(",") if h.strip()
            ]
        if v("building"):
            listing.flags["building"] = v("building")
        out.append(listing)
    return out


def read_comps(text: str) -> list:
    """Sold comparables. Accepts `sold_price`/`close_price`/`soldprice` headers."""
    from .core import SoldComp

    reader = csv.DictReader(io.StringIO(text))
    headers = {_norm_header(h): h for h in (reader.fieldnames or [])}
    price_aliases = ["soldprice", "closeprice", "sold_price", "saleprice", "close_price"]
    date_aliases = ["solddate", "closedate", "sold_date", "close_date"]
    price_h = next((headers[a] for a in price_aliases if a in headers), None)
    date_h = next((headers[a] for a in date_aliases if a in headers), None)
    if not (price_h and date_h):
        raise ValueError("Comps CSV needs sold price and sold date columns")
    get = lambda row, *names: next(  # noqa: E731
        ((row.get(headers[n]) or "").strip() for n in names if n in headers), ""
    )
    out = []
    for i, row in enumerate(reader):
        out.append(
            SoldComp(
                source_id=get(row, "listingid", "id") or f"comp{i + 1}",
                address=get(row, "address", "unparsedaddress"),
                lat=normalize_coord(get(row, "latitude", "lat")),
                lon=normalize_coord(get(row, "longitude", "lon", "lng"), longitude=True),
                sold_price=parse_money(row.get(price_h)) or 0,
                sold_date=parse_date(row.get(date_h)),
                sqft=parse_int(get(row, "livingarea", "sqft", "squarefeet")),
                beds=parse_int(get(row, "bedrooms", "beds", "bedroomstotal")),
                baths=parse_float(get(row, "bathrooms", "baths", "bathroomstotal")),
                property_type=normalize_type(get(row, "propertytype", "type")),
                subdivision=get(row, "subdivisionname", "subdivision", "neighborhood"),
                building=get(row, "buildingname", "complex", "building"),
            )
        )
    return out
