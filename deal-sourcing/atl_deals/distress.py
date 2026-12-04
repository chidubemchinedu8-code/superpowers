"""Distress scoring: how likely is this seller to take a wholesale number?

Score is intentionally transparent. Every point is traceable to a phrase in the
remarks, a price cut, days on market, or an occupancy signal. The score ranks
deals; it never decides buy-box eligibility on its own.
"""

from __future__ import annotations

import re

from .core import Listing

# Weighted phrases. Order matters only for readability.
PHRASE_WEIGHTS: list[tuple[str, int]] = [
    ("probate", 30),
    ("estate sale", 28),
    ("estate", 14),
    ("as-is", 18),
    ("as is", 18),
    ("investor special", 22),
    ("cash only", 20),
    ("fixer", 16),
    ("needs tlc", 18),
    ("needs work", 14),
    ("handyman special", 20),
    ("bring your contractor", 18),
    ("shell", 22),
    ("gutted", 24),
    ("fire damage", 30),
    ("water damage", 18),
    ("foundation", 20),
    ("motivated", 24),
    ("must sell", 22),
    ("priced to sell", 18),
    ("below market", 14),
    ("distressed", 20),
    ("vacant", 12),
    ("tenant occupied", 14),
    ("no showings", 10),
    ("cash offer", 16),
    ("rehab", 12),
    ("short sale", 26),
    ("pre-foreclosure", 28),
    ("foreclosure", 26),
    ("relocat", 12),
    ("back on market", 14),
    ("price reduced", 12),
    ("new price", 8),
    ("auction", 18),
    ("dated", 10),
    ("original condition", 12),
    ("sweat equity", 14),
    ("add value", 8),
    ("opportunity", 6),
]

NEGATIVE_PHRASES = [
    "new construction",
    "brand new",
    "fully renovated",
    "turnkey",
    "like new",
    "model home",
    "builder",
    "luxury",
]


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").lower())


def score_listing(listing: Listing) -> tuple[int, list[str]]:
    text = _norm(listing.remarks)
    hits: list[str] = []
    score = 0

    for phrase, weight in PHRASE_WEIGHTS:
        if phrase in text:
            score += weight
            hits.append(f'remarks:"{phrase}" +{weight}')

    # Source-supplied hints (sample seed / CRM tags)
    for hint in listing.flags.get("distress_hints", []) or []:
        h = _norm(hint)
        for phrase, weight in PHRASE_WEIGHTS:
            if phrase in h:
                score += weight
                hits.append(f"tag:{hint} +{weight}")
                break
        else:
            score += 6
            hits.append(f"tag:{hint} +6")

    if listing.has_price_cut:
        pct = listing.price_cut_pct
        pts = 10 if pct >= 0.10 else 7 if pct >= 0.05 else 4
        score += pts
        hits.append(f"price cut {pct:.1%} +{pts}")

    dom = listing.dom_calc
    if dom >= 120:
        score += 22
        hits.append(f"DOM {dom} +22")
    elif dom >= 90:
        score += 16
        hits.append(f"DOM {dom} +16")
    elif dom >= 60:
        score += 10
        hits.append(f"DOM {dom} +10")
    elif dom >= 30:
        score += 4
        hits.append(f"DOM {dom} +4")

    if listing.status in {"expired", "withdrawn", "back on market", "back_on_market"}:
        score += 18
        hits.append(f"status:{listing.status} +18")

    for phrase in NEGATIVE_PHRASES:
        if phrase in text:
            score -= 12
            hits.append(f'remarks:"{phrase}" -12')
            break

    if listing.year_built and listing.year_built < 1970:
        score += 5
        hits.append("pre-1970 build +5")

    return max(0, min(100, score)), hits


def distress_band(score: int) -> str:
    if score >= 60:
        return "HOT"
    if score >= 35:
        return "WARM"
    if score >= 15:
        return "COOL"
    return "COLD"
