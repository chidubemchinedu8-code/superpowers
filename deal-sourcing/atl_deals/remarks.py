"""Screen MLS remarks for terms that kill a deal before underwriting.

The most expensive sentence in a listing is "No assignments." A wholesaler who
signs that contract has bought a house, not a spread. It is cheaper to read for
it than to discover it at closing.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Below this, the description carries no usable signal either way.
MIN_REMARKS_CHARS = 40
KEYWORDS = ROOT / "config" / "keywords.json"


def _load() -> dict:
    return json.loads(KEYWORDS.read_text(encoding="utf-8"))


def _hits(text: str, terms: list[str]) -> list[str]:
    """Matched terms, longest-first, without sub-matches of a longer match.

    "no creative finance offers" and "no creative finance" both match the same
    sentence; reporting both double-counts one restriction.
    """
    found = [t for t in terms if t in text]
    found.sort(key=len, reverse=True)
    out: list[str] = []
    for t in found:
        if not any(t in kept for kept in out):
            out.append(t)
    return out


def assignment_blocked(remarks: str, keywords: dict | None = None) -> tuple[bool, list[str]]:
    """Return (blocked, matched_terms) for assignment-prohibiting language.

    Hard fails only: phrases that prohibit transferring the contract. Financing
    and crowd restrictions live in ``restrictions()`` -- they hurt, but a cash
    buyer can still close, so they must not masquerade as unassignable.
    """
    kw = keywords or _load()
    block = kw.get("assignment_blockers", {})
    text = (remarks or "").lower()
    hits = _hits(text, block.get("terms", []))
    return bool(hits), hits


def restrictions(remarks: str, keywords: dict | None = None) -> list[str]:
    """Severe-but-not-fatal terms: financing bans and buyer-class restrictions.

    "Cash only" does not make a contract unassignable, but it kills the exit a
    wholesaler was counting on. Report it next to the hard fails, never instead.
    """
    kw = keywords or _load()
    block = kw.get("assignment_blockers", {})
    text = (remarks or "").lower()
    out: list[str] = []
    for key in ("financing_restrictions", "crowd_restrictions"):
        out.extend(_hits(text, block.get(key, {}).get("terms", [])))
    return out


def screen_remarks(remarks: str, keywords: dict | None = None) -> dict:
    """One call, everything a listing's remarks can tell you about assignability.

    Returns a dict with ``assignable`` (False only on a hard fail), the matched
    hard-fail terms, the softer restrictions, and the raw text length so a blank
    description can never be mistaken for a clean one.
    """
    blocked, hard = assignment_blocked(remarks, keywords)
    chars = len((remarks or "").strip())
    # No description is not a clean description. A listing the portals publish
    # without remarks has NOT been shown to permit assignment, so say unknown
    # (None) rather than True -- otherwise a missing field passes as a go-ahead.
    assignable = None if chars < MIN_REMARKS_CHARS else not blocked
    return {
        "assignable": assignable,
        "blockers": hard,
        "restrictions": restrictions(remarks, keywords),
        "warnings": companion_warnings(remarks, keywords),
        "remarks_chars": chars,
    }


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
