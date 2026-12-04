"""ARV from sold comparables.

Method: weighted median $/sqft of nearby sold comps, multiplied by subject sqft.
Weights favor comps that are close, recent, and similar in size. A median (not a
mean) keeps one gutted or renovated outlier from moving the ARV.

If the subject has no sqft, we fall back to the weighted median sold price,
flagged low confidence, so the deal still surfaces for a human to price.
"""

from __future__ import annotations

import datetime as dt
import math
import statistics
from typing import Sequence

from .core import CompResult, Listing, SoldComp

EARTH_RADIUS_MI = 3958.8

_COMPATIBLE = {
    "SFR": {"SFR"},
    "CONDO": {"CONDO"},
    "TOWNHOUSE": {"TOWNHOUSE", "CONDO"},
    "MULTI": {"MULTI", "SFR"},
}


def haversine_miles(
    lat1: float | None, lon1: float | None, lat2: float | None, lon2: float | None
) -> float | None:
    if None in (lat1, lon1, lat2, lon2):
        return None
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_RADIUS_MI * math.asin(math.sqrt(a))


def _weighted_median(values: Sequence[float], weights: Sequence[float]) -> float:
    pairs = sorted(zip(values, weights), key=lambda p: p[0])
    total = sum(w for _, w in pairs)
    if total <= 0:
        return statistics.median(values)
    running = 0.0
    for value, weight in pairs:
        running += weight
        if running >= total / 2:
            return value
    return pairs[-1][0]


def _recency_weight(days_old: int, window_days: int) -> float:
    if window_days <= 0:
        return 1.0
    return max(0.25, 1.0 - (days_old / window_days) * 0.75)


def _sqft_weight(subject_sqft: int, comp_sqft: int) -> float:
    diff = abs(subject_sqft - comp_sqft) / subject_sqft
    return max(0.4, 1.0 - diff * 1.5)


def select_comps(
    listing: Listing,
    comps: Sequence[SoldComp],
    cfg: dict,
    today: dt.date | None = None,
) -> list[tuple[SoldComp, float, float]]:
    """Return [(comp, weight, distance_miles)] for comps that qualify."""
    today = today or dt.date.today()
    window_days = int(cfg.get("months", 12) * 30.44)
    sqft_tol = float(cfg.get("sqft_tolerance", 0.20))
    beds_tol = int(cfg.get("beds_tolerance", 1))
    radius = float(cfg.get("radius_miles", 1.5))
    compatible = _COMPATIBLE.get(listing.property_type, {listing.property_type})

    building = (listing.flags.get("building") or "").strip().lower()
    is_complex = listing.property_type in {"CONDO", "TOWNHOUSE"}

    picked: list[tuple[SoldComp, float, float]] = []
    for comp in comps:
        if not comp.sold_price or comp.sold_price <= 0 or not comp.sold_date:
            continue
        age = (today - comp.sold_date).days
        if age < 0 or age > window_days:
            continue
        if comp.property_type not in compatible:
            continue

        # Condos/townhomes only count against comps in the same building/complex.
        if is_complex:
            comp_building = (comp.building or "").strip().lower()
            if building and comp_building:
                # Both name a building: only an exact match is a direct comp.
                if comp_building != building:
                    continue
            elif building or comp_building:
                # Only one side names a building: cannot prove it is the same one.
                continue
            elif not (
                listing.subdivision
                and comp.subdivision
                and listing.subdivision.strip().lower()
                == comp.subdivision.strip().lower()
            ):
                continue

        dist = haversine_miles(listing.lat, listing.lon, comp.lat, comp.lon)
        if dist is not None:
            if dist > radius:
                continue
        else:
            if not (
                listing.subdivision
                and comp.subdivision
                and listing.subdivision.strip().lower()
                == comp.subdivision.strip().lower()
            ):
                continue
            dist = radius * 0.75

        if listing.beds is not None and comp.beds is not None:
            if abs(listing.beds - comp.beds) > beds_tol:
                continue

        if listing.sqft and comp.sqft:
            if abs(comp.sqft - listing.sqft) / listing.sqft > sqft_tol:
                continue
            size_w = _sqft_weight(listing.sqft, comp.sqft)
        else:
            size_w = 0.6

        weight = (1.0 / (1.0 + dist)) * _recency_weight(age, window_days) * size_w
        picked.append((comp, weight, dist))

    return picked


def estimate_arv(
    listing: Listing,
    comps: Sequence[SoldComp],
    cfg: dict,
    today: dt.date | None = None,
    liquidity: dict | None = None,
) -> CompResult:
    picked = select_comps(listing, comps, cfg, today=today)
    min_comps = int(cfg.get("min_comps", 3))
    high_conf = int(cfg.get("high_confidence_comps", 5))
    used = sorted(((c, d) for c, _, d in picked), key=lambda p: p[1])

    two_bed_1mi = sum(1 for c, d in used if c.beds == 2 and d <= 1.0)

    if not picked:
        return CompResult(
            None, [], "none", "no comps matched radius/type/recency", two_bed_1mi
        )

    # How deep is this neighbourhood? A thin market gets the 3-comp floor; a
    # liquid one is held to 5, because there you can and should do better.
    market_depth, sold_nearby = _market_depth(
        listing, comps, cfg, liquidity or {}, today=today
    )
    required = high_conf if market_depth == "liquid" else min_comps

    if listing.sqft and all(c.sqft for c, _, _ in picked):
        values = [c.sold_price / c.sqft for c, _, _ in picked]  # type: ignore[operator]
        weights = [w for _, w, _ in picked]
        ppsf = _weighted_median(values, weights)
        arv = int(round(ppsf * listing.sqft, -3))
        method = f"weighted median ${ppsf:,.0f}/sqft × {listing.sqft:,} sqft"
        if len(picked) >= 2:
            sd = statistics.pstdev(values)
            cv = sd / ppsf if ppsf else 1.0
        else:
            cv = 1.0
        if len(picked) >= high_conf and cv <= 0.15:
            confidence = "high"
        elif len(picked) >= required and cv <= 0.30:
            confidence = "medium"
        else:
            confidence = "low"
        method += (
            f"; {market_depth} market ({sold_nearby} sold comps in radius) "
            f"requires {required}"
        )
    else:
        prices = [c.sold_price for c, _, _ in picked]
        weights = [w for _, w, _ in picked]
        arv = int(round(_weighted_median(prices, weights), -3))
        method = f"weighted median sold price (subject sqft unknown, n={len(picked)})"
        confidence = "low"

    return CompResult(arv, used, confidence, method, two_bed_1mi)


def _market_depth(
    listing: Listing,
    comps: Sequence[SoldComp],
    cfg: dict,
    liquidity: dict,
    today: dt.date | None = None,
) -> tuple[str, int]:
    """Return ("liquid" | "thin", sold comps within the liquidity radius).

    Market-specific depth only. A market forced onto the liquid standard by
    config is honoured even when the local sample looks thin.
    """
    radius = float(liquidity.get("liquid_radius_miles", cfg.get("radius_miles", 1.0)))
    threshold = int(liquidity.get("liquid_min_sold_comps", 8))
    forced_liquid = {
        (m or "").strip().lower() for m in liquidity.get("liquid_markets", ())
    }
    forced_thin = {
        (m or "").strip().lower() for m in liquidity.get("thin_markets", ())
    }

    market = (listing.city or "").strip().lower()
    sold_nearby = _sold_within(listing, comps, cfg, radius, today)

    if market and market in forced_thin:
        return "thin", sold_nearby
    if market and market in forced_liquid:
        return "liquid", sold_nearby
    return ("liquid" if sold_nearby >= threshold else "thin"), sold_nearby


def _sold_within(
    listing: Listing,
    comps: Sequence[SoldComp],
    cfg: dict,
    radius: float,
    today: dt.date | None,
) -> int:
    """Count eligible sold comps inside `radius`, ignoring the price/sqft window.

    This measures market depth, not comp suitability: every qualifying sale near
    the subject tells you how much market evidence exists, even if a particular
    sale is too big or too small to price this house.
    """
    today = today or dt.date.today()
    window_days = int(cfg.get("months", 12) * 30.44)
    compatible = _COMPATIBLE.get(listing.property_type, {listing.property_type})
    n = 0
    for comp in comps:
        if not comp.sold_price or not comp.sold_date:
            continue
        age = (today - comp.sold_date).days
        if age < 0 or age > window_days:
            continue
        if comp.property_type not in compatible:
            continue
        if None in (listing.lat, listing.lon) or None in (comp.lat, comp.lon):
            continue
        if haversine_miles(listing.lat, listing.lon, comp.lat, comp.lon) <= radius:
            n += 1
    return n

