"""Screen MLS remarks for terms that kill a deal before underwriting.

The most expensive sentence in a listing is "No assignments." A wholesaler who
signs that contract has bought a house, not a spread. It is cheaper to read for
it than to discover it at closing.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KEYWORDS = ROOT / "config" / "keywords.json"


def _load() -> dict:
    return json.loads(KEYWORDS.read_text(encoding="utf-8"))


def assignment_blocked(remarks: str, keywords: dict | None = None) -> tuple[bool, list[str]]:
    """Return (blocked, matched_terms) for assignment-prohibiting language."""
    kw = keywords or _load()
    block = kw.get("assignment_blockers", {})
    text = (remarks or "").lower()
    hits = [t for t in block.get("terms", []) if t in text]
    return bool(hits), hits


def companion_warnings(remarks: str, keywords: dict | None = None) -> list[str]:
    """Terms that do not block assignment but remove negotiating leverage."""
    kw = keywords or _load()
    comp = kw.get("assignment_blockers", {}).get("companion_warnings", {})
    text = (remarks or "").lower()
    return [t for t in comp.get("terms", []) if t in text]


def distress_triggers(remarks: str, keywords: dict | None = None) -> list[str]:
    """All distress terms found, ordered by tier weight (highest first)."""
    kw = keywords or _load()
    text = (remarks or "").lower()
    found: list[tuple[int, str]] = []
    for key in ("tier2_financing", "tier1_condition", "tier3_motivated"):
        bucket = kw.get(key, {})
        w = int(bucket.get("weight", 1))
        for term in bucket.get("terms", []):
            if term in text:
                found.append((-w, term))
    neg = kw.get("negative", {})
    for term in neg.get("terms", []):
        if term in text:
            found.append((-(neg.get("weight", -3)), term))
    found.sort()
    seen, out = set(), []
    for _, t in found:
        if t not in seen:
            seen.add(t)
            out.append(t)
    return out


def disqualify(remarks: str, keywords: dict | None = None) -> tuple[bool, list[str]]:
    """Check the directive's hard disqualifiers, including REO/auction."""
    kw = keywords or _load()
    text = (remarks or "").lower()
    hits = [t for t in kw.get("disqualifiers", []) if t in text]
    return bool(hits), hits
