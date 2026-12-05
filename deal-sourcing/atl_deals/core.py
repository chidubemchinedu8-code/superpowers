"""Core domain objects for the deal sourcing pipeline.

Everything downstream (distress, comps, buy box, underwriting, sheet export)
reads these dataclasses, so normalization happens exactly once, here.
"""

from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, field
from typing import Any

ISO = "%Y-%m-%d"

# Canonical property types. Sources are noisy: "Single Family Residence",
# "SFR", "Residential", "Condo/Townhome", "Mobile Home"...
_TYPE_ALIASES = {
    "sfr": "SFR",
    "single family": "SFR",
    "single family residence": "SFR",
    "residential": "SFR",
    "detached": "SFR",
    "house": "SFR",
    "condo": "CONDO",
    "condominium": "CONDO",
    "townhouse": "TOWNHOUSE",
    "townhome": "TOWNHOUSE",
    "town house": "TOWNHOUSE",
    "row house": "TOWNHOUSE",
    "multi": "MULTI",
    "multi family": "MULTI",
    "multifamily": "MULTI",
    "duplex": "MULTI",
    "triplex": "MULTI",
    "fourplex": "MULTI",
    "manufactured": "MANUFACTURED",
    "mobile": "MOBILE",
    "mobile home": "MOBILE",
    "manufactured home": "MANUFACTURED",
    "modular": "MODULAR",
    "land": "LAND",
    "lot": "LAND",
}


def normalize_type(raw: str | None) -> str:
    if not raw:
        return "UNKNOWN"
    key = re.sub(r"[^a-z ]", "", raw.strip().lower())
    key = re.sub(r"\s+", " ", key)
    if key in _TYPE_ALIASES:
        return _TYPE_ALIASES[key]
    for alias, canon in _TYPE_ALIASES.items():
        if alias in key:
            return canon
    return "OTHER"


def normalize_phone(raw: str | None) -> str:
    if not raw:
        return ""
    digits = re.sub(r"\D", "", raw)
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]
    if len(digits) != 10:
        return ""
    return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"


def clean_email(raw: str | None) -> str:
    if not raw:
        return ""
    m = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", raw)
    return m.group(0).lower() if m else ""


def parse_date(raw: Any) -> dt.date | None:
    if raw in (None, ""):
        return None
    if isinstance(raw, dt.datetime):
        return raw.date()
    if isinstance(raw, dt.date):
        return raw
    text = str(raw).strip()
    for fmt in (ISO, "%m/%d/%Y", "%m/%d/%y", "%Y/%m/%d", "%Y-%m-%dT%H:%M:%S"):
        try:
            return dt.datetime.strptime(text[: len(fmt) + 2], fmt).date()
        except ValueError:
            continue
    return None


def parse_money(raw: Any) -> int | None:
    if raw in (None, ""):
        return None
    if isinstance(raw, (int, float)):
        return int(raw)
    digits = re.sub(r"[^\d.]", "", str(raw))
    if not digits:
        return None
    try:
        return int(float(digits))
    except ValueError:
        return None


def parse_int(raw: Any) -> int | None:
    if raw in (None, ""):
        return None
    if isinstance(raw, bool):
        return None
    if isinstance(raw, (int, float)):
        return int(raw)
    m = re.search(r"\d+", str(raw))
    return int(m.group(0)) if m else None


def normalize_coord(raw: Any, *, longitude: bool = False) -> float | None:
    """Coordinates must keep their sign.

    `parse_float` strips anything that is not a digit or dot, which silently
    turns -84.3880 into +84.3880 and puts every Atlanta comp in the wrong
    hemisphere. Latitudes in the US are positive; longitudes are negative, so a
    positive longitude is a sign that got lost on the way out of the feed.
    """
    if raw in (None, ""):
        return None
    value = parse_float(str(raw).strip())
    if value is None:
        return None
    if longitude and value > 0:
        value = -value
    return value


def parse_float(raw: Any) -> float | None:
    if raw in (None, ""):
        return None
    if isinstance(raw, (int, float)):
        return float(raw)
    text = str(raw).replace(",", "")
    sign = -1.0 if text.strip().startswith("-") else 1.0
    m = re.search(r"\d+(\.\d+)?", text)
    return sign * float(m.group(0)) if m else None


@dataclass
class Contact:
    name: str = ""
    phone: str = ""
    email: str = ""

    @property
    def reachable(self) -> bool:
        return bool(self.phone or self.email)

    def label(self) -> str:
        bits = [b for b in (self.name, self.phone, self.email) if b]
        return " · ".join(bits)


@dataclass
class Listing:
    """A normalized on-market listing."""

    source: str
    source_id: str
    address: str
    city: str
    zip: str
    lat: float | None
    lon: float | None
    property_type: str
    beds: int | None
    baths: float | None
    sqft: int | None
    lot_sqft: int | None
    year_built: int | None
    list_price: int | None
    original_price: int | None
    list_date: dt.date | None
    dom: int | None
    status: str
    remarks: str
    subdivision: str
    hoa: int | None
    listing_agent: Contact = field(default_factory=Contact)
    seller: Contact = field(default_factory=Contact)
    flags: dict[str, Any] = field(default_factory=dict)

    @property
    def key(self) -> str:
        return f"{self.source}:{self.source_id}"

    @property
    def dom_calc(self) -> int:
        if self.dom is not None:
            return self.dom
        if self.list_date:
            return max(0, (dt.date.today() - self.list_date).days)
        return 0

    @property
    def has_price_cut(self) -> bool:
        return bool(
            self.original_price
            and self.list_price
            and self.list_price < self.original_price
        )

    @property
    def price_cut_pct(self) -> float:
        if not (self.original_price and self.list_price and self.original_price > 0):
            return 0.0
        return (self.original_price - self.list_price) / self.original_price

    def best_contact(self) -> Contact:
        """Sellers first for FSBO feeds, agent otherwise. Always the source's own data."""
        if self.seller.reachable and not self.listing_agent.reachable:
            return self.seller
        return self.listing_agent if self.listing_agent.reachable else self.seller


@dataclass
class SoldComp:
    source_id: str
    address: str
    lat: float | None
    lon: float | None
    sold_price: int
    sold_date: dt.date
    sqft: int | None
    beds: int | None
    baths: float | None
    property_type: str
    subdivision: str
    building: str = ""

    @property
    def ppsf(self) -> float | None:
        if self.sqft and self.sold_price:
            return self.sold_price / self.sqft
        return None


@dataclass
class CompResult:
    arv: int | None
    comps_used: list[tuple[SoldComp, float]]  # (comp, distance_miles)
    confidence: str  # high | medium | low | none
    method: str
    two_bed_comps_1mi: int

    @property
    def price_psf(self) -> float | None:
        if not self.arv or not self.comps_used:
            return None
        return None


@dataclass
class RuleResult:
    rule: str
    passed: bool
    detail: str
    severity: str = "fail"  # fail | review

    def __str__(self) -> str:
        mark = "PASS" if self.passed else self.severity.upper()
        return f"[{mark}] {self.rule}: {self.detail}"


@dataclass
class Underwriting:
    """Screening maths only. Repair cost is set by the operator, not modelled here."""

    max_offer: int
    asking: int
    open_offer: int
    offer_pct_of_asking: float
    spread: int
    spread_pct: float
    grade: str
    notes: list[str] = field(default_factory=list)


@dataclass
class Deal:
    listing: Listing
    distress_score: int
    distress_hits: list[str]
    comps: CompResult
    rules: list[RuleResult]
    underwriting: Underwriting | None
    status: str  # pass | review | fail
    score: float
    reasons: list[str]

    @property
    def arv(self) -> int | None:
        return self.comps.arv
