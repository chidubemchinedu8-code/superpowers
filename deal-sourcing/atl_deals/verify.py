"""Liveness and assignability verification across multiple public sources.

The failure this module exists to prevent
-----------------------------------------
A single-source sweep declared 19 Memphis TAKEs "GONE". One of them,
2139 Lyon Ave, was in that list while the inventory's own note read
"Live FSBO on Zillow at $22,000... Confirmed." It had been swept on Realtor.com,
which does not carry for-sale-by-owner listings. Absence from one site was
treated as absence from the market.

So verification is a claim about *coverage*, and it has to record what was
covered. A row is:

  CONFIRMED      seen buyable on N>=1 source, with a URL and a date
  GONE           absent from every source that is able to list it
  UNVERIFIED     no source checked that could carry it -- the honest default

The middle case is the one that burned me: "absent from Realtor" is not "absent
from the market" unless every channel that would publish a house like this has
been checked, including the FSBO channel, which only Zillow publishes.
"""

from __future__ import annotations

import datetime as _dt
from dataclasses import asdict, dataclass, field

# Channels that publish a Memphis SFR, and whether each one can carry an FSBO.
# A source that never carries FSBOs cannot clear an FSBO listing by absence.
COVERAGE = {
    "zillow": {"fsbo": True, "label": "Zillow"},
    "redfin": {"fsbo": False, "label": "Redfin"},
    "homes": {"fsbo": False, "label": "Homes.com"},
    "realtor": {"fsbo": False, "label": "Realtor.com"},
    "xome": {"fsbo": False, "label": "Xome"},
    "foreclosure_com": {"fsbo": False, "label": "Foreclosure.com"},
    "fsbo_com": {"fsbo": True, "label": "FSBO.com"},
}

CONFIRMED = "CONFIRMED"
GONE = "GONE"
UNVERIFIED = "UNVERIFIED"


@dataclass
class Check:
    """One source's verdict on one address."""

    address: str
    source: str
    seen: bool
    url: str = ""
    ask: int | None = None
    dom: int | None = None
    fsbo: bool = False
    complete: bool = True       # was the search exhausted, or just the first page?
    checked: str = field(default_factory=lambda: _dt.date.today().isoformat())

    def can_carry_fsbo(self) -> bool:
        return COVERAGE.get(self.source, {}).get("fsbo", False)


def verdict(checks: list[Check]) -> dict:
    """Combine per-source checks into one honest verdict for an address.

    GONE requires that every source checked is *capable* of listing this
    property. If the only sources checked were Realtor/Redfin/Homes and the
    property may be seller-direct, the answer is UNVERIFIED, not GONE -- the
    FSBO channel was never looked at.
    """
    if not checks:
        return {"verdict": UNVERIFIED, "reason": "no source checked",
                "url": "", "date": "", "sources": []}

    hits = [c for c in checks if c.seen]
    if hits:
        # Prefer the richest hit: one with a URL, then one with DOM.
        best = sorted(hits, key=lambda c: (bool(c.url), c.dom is not None))[-1]
        return {
            "verdict": CONFIRMED,
            "reason": f"seen buyable on {COVERAGE.get(best.source, {}).get('label', best.source)}",
            "url": best.url,
            "date": best.checked,
            "sources": sorted({c.source for c in hits}),
        }

    # A miss only counts if the search was exhausted. Absence from the first
    # page of a 75-result ZIP proves nothing, and treating it as proof is how a
    # live listing gets declared dead -- twice, in this project's history.
    real_misses = [c for c in checks if not c.seen and c.complete]
    if not real_misses:
        return {
            "verdict": UNVERIFIED,
            "reason": "not seen, but no source search was exhausted — absence from a partial page is not evidence",
            "url": "",
            "date": max(c.checked for c in checks),
            "sources": sorted({c.source for c in checks}),
        }

    seen_fsbo_capable = any(c.can_carry_fsbo() for c in real_misses)
    if not seen_fsbo_capable:
        return {
            "verdict": UNVERIFIED,
            "reason": ("absent from "
                       + ", ".join(sorted(COVERAGE.get(c.source, {}).get("label", c.source)
                                          for c in checks))
                       + " — none of these carry for-sale-by-owner, so a "
                         "seller-direct listing cannot be ruled out"),
            "url": "",
            "date": max(c.checked for c in checks),
            "sources": sorted({c.source for c in checks}),
        }

    return {
        "verdict": GONE,
        "reason": ("absent from every exhausted search, including an FSBO-capable one ("
                   + ", ".join(sorted({c.source for c in real_misses if c.can_carry_fsbo()}))
                   + ")"),
        "url": "",
        "date": max(c.checked for c in real_misses),
        "sources": sorted({c.source for c in real_misses}),
    }


def recheck_verdict(old: str, new: dict) -> str:
    """Flag corrections loudly when a previous sweep's answer changes."""
    if old.upper() in ("NOT_FOUND_GONE", "GONE") and new["verdict"] == CONFIRMED:
        return "CORRECTED: was wrongly marked GONE (single-source sweep)"
    if old.upper() == "CONFIRMED_FOR_SALE" and new["verdict"] == GONE:
        return "CORRECTED: no longer for sale"
    return ""


def to_row(address: str, checks: list[Check]) -> dict:
    v = verdict(checks)
    return {
        "address": address,
        "verdict": v["verdict"],
        "verdict_reason": v["reason"],
        "verified_url": v["url"],
        "verified_date": v["date"],
        "sources_checked": "|".join(c.source for c in checks),
        "checks": " | ".join(
            f"{c.source}:{'HIT' if c.seen else 'miss'}"
            + (f" ${c.ask:,}" if c.ask else "")
            + (f" {c.dom}d" if c.dom is not None else "")
            + (" FSBO" if c.fsbo else "")
            for c in checks
        ),
    }
