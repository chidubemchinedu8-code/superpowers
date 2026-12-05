"""RESO Web API (OData) adapter.

Works against any MLS/RESO-compliant endpoint you are licensed to read. Nothing
here guesses credentials or bypasses authentication: you supply base URL and
either a bearer token or an `Ocp-Apim-Subscription-Key`/`Authorization` header.

Environment:
    RESO_BASE_URL      e.g. https://api.mlsgrid.com/v2/Property
    RESO_TOKEN         bearer token (optional if RESO_API_KEY is set)
    RESO_API_KEY       sent as `Authorization: Bearer` by default
    RESO_AUTH_HEADER   override header name, e.g. `Ocp-Apim-Subscription-Key`
    RESO_FILTER        OData $filter, e.g. "StandardStatus eq 'Active'"
    RESO_TOP           page size (default 200)

Fixture mode: `--fixture path.json` reads an already-saved OData payload so the
whole pipeline can be exercised offline and in tests.
"""

from __future__ import annotations

import json
import os
import urllib.parse
import urllib.request
from typing import Iterator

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

DEFAULT_FILTER = "StandardStatus eq 'Active'"


def _field(rec: dict, *names: str):
    for n in names:
        if n in rec and rec[n] not in (None, ""):
            return rec[n]
    return None


def _contact(rec: dict, prefix: str, *, seller: bool = False) -> Contact:
    if seller:
        return Contact(
            name=str(_field(rec, "OwnerName", "SellerName") or ""),
            phone=normalize_phone(_field(rec, "OwnerPhone", "SellerPhone")),
            email=clean_email(_field(rec, "OwnerEmail", "SellerEmail")),
        )
    return Contact(
        name=str(_field(rec, "ListAgentFullName", "ListAgentName") or ""),
        phone=normalize_phone(
            _field(rec, "ListAgentDirectPhone", "ListAgentMobilePhone", "ListAgentPhone")
        ),
        email=clean_email(_field(rec, "ListAgentEmail")),
    )


def coerce_record(rec: dict, source: str = "reso") -> Listing:
    """Map one RESO Property record to a Listing."""
    address = _field(rec, "UnparsedAddress") or " ".join(
        str(v)
        for v in (
            _field(rec, "StreetNumber"),
            _field(rec, "StreetDirPrefix"),
            _field(rec, "StreetName"),
            _field(rec, "StreetSuffix"),
        )
        if v
    )
    listing = Listing(
        source=source,
        source_id=str(_field(rec, "ListingKey", "ListingId", "ListingNumber") or ""),
        address=str(address or ""),
        city=str(_field(rec, "City") or ""),
        zip=str(_field(rec, "PostalCode") or ""),
        lat=normalize_coord(_field(rec, "Latitude")),
        lon=normalize_coord(_field(rec, "Longitude"), longitude=True),
        property_type=normalize_type(
            str(_field(rec, "PropertySubType", "PropertyType") or "")
        ),
        beds=parse_int(_field(rec, "BedroomsTotal")),
        baths=parse_float(_field(rec, "BathroomsTotalInteger", "BathroomsTotalDecimal")),
        sqft=parse_int(_field(rec, "LivingArea", "AboveGradeFinishedArea")),
        lot_sqft=parse_int(_field(rec, "LotSizeSquareFeet")),
        year_built=parse_int(_field(rec, "YearBuilt")),
        list_price=parse_money(_field(rec, "ListPrice", "CurrentPrice")),
        original_price=parse_money(_field(rec, "OriginalListPrice")),
        list_date=parse_date(_field(rec, "ListingContractDate", "OnMarketDate")),
        dom=parse_int(_field(rec, "DaysOnMarket", "CumulativeDaysOnMarket")),
        status=str(_field(rec, "StandardStatus", "MlsStatus") or "Active").lower(),
        remarks=str(_field(rec, "PublicRemarks", "PrivateRemarks") or ""),
        subdivision=str(_field(rec, "SubdivisionName") or ""),
        hoa=parse_money(_field(rec, "AssociationFee")),
        listing_agent=_contact(rec, "ListAgent"),
        seller=_contact(rec, "", seller=True),
        flags={},
    )
    building = _field(rec, "BuildingName", "ComplexName")
    if building:
        listing.flags["building"] = str(building)
    return listing


def iter_pages(
    base_url: str,
    headers: dict[str, str],
    odata_filter: str = DEFAULT_FILTER,
    page_size: int = 200,
    max_pages: int = 50,
) -> Iterator[dict]:
    """Yield OData payloads, following @odata.nextLink."""
    params = {"$filter": odata_filter, "$top": str(page_size)}
    url = base_url + ("&" if "?" in base_url else "?") + urllib.parse.urlencode(params)
    for _ in range(max_pages):
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=60) as resp:  # noqa: S310 (fixed host from env)
            payload = json.loads(resp.read().decode("utf-8"))
        yield payload
        url = payload.get("@odata.nextLink") or ""
        if not url:
            return


def fetch_listings(
    base_url: str | None = None,
    token: str | None = None,
    odata_filter: str | None = None,
    page_size: int | None = None,
) -> list[Listing]:
    base_url = base_url or os.environ.get("RESO_BASE_URL", "")
    if not base_url:
        raise RuntimeError("RESO_BASE_URL not set. Provide --fixture instead for offline runs.")
    token = token or os.environ.get("RESO_TOKEN") or os.environ.get("RESO_API_KEY", "")
    header_name = os.environ.get("RESO_AUTH_HEADER", "Authorization")
    headers = {"Accept": "application/json"}
    if token:
        headers[header_name] = token if header_name != "Authorization" else f"Bearer {token}"

    out: list[Listing] = []
    for payload in iter_pages(
        base_url,
        headers,
        odata_filter or os.environ.get("RESO_FILTER", DEFAULT_FILTER),
        page_size or int(os.environ.get("RESO_TOP", "200")),
    ):
        for rec in payload.get("value", []):
            out.append(coerce_record(rec))
    return out


def load_fixture(path: str) -> list[Listing]:
    with open(path, encoding="utf-8") as fh:
        payload = json.load(fh)
    records = payload.get("value", payload) if isinstance(payload, dict) else payload
    return [coerce_record(rec) for rec in records]
