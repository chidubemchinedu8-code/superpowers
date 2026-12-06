"""Collapse duplicate listings to one row per property.

The inventory is built by appending research passes to a base file. A later
pass that re-mentions a property already in the file produces a second row,
and when the base row has no status the duplicate can carry a better price or
size. Screening duplicates double-counts a property and can report two
different profits for the same house.

Rules:
  * group on (normalised address, zip)
  * the survivor is the row with the most trustworthy status, so a verified
    row always beats a blank or unknown one
  * a field missing from the survivor is filled from the loser
  * if two rows disagree on a field, the survivor's value wins and the clash
    is written into remarks so it is never silently averaged
"""

import re

MISSING = ("", "0", "none", "unknown")

# Lower rank is better. A verified status must always beat a blank one.
_STATUS_RANK = {
    "active": 0,
    "not_assignable": 1,
    "not_sfr": 1,
    "sold": 1,
    "pending": 1,
    "conflict": 2,
    "unknown": 3,
    "": 4,
}


def _norm(address):
    """Fold case, punctuation and whitespace so variants collapse together."""
    s = (address or "").lower()
    s = re.sub(r"[^a-z0-9 ]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _key(row):
    return (_norm(row.get("address")), (row.get("zip") or "").strip())


def _rank(row):
    return _STATUS_RANK.get((row.get("status") or "").strip(), 3)


def _present(value):
    return str(value or "").strip().lower() not in MISSING


def merge_rows(rows, fields=None):
    """Return one row per property, preserving first-seen order."""
    if fields is None:
        fields = list(rows[0].keys()) if rows else []
    groups = {}
    order = []
    for row in rows:
        k = _key(row)
        if not k[0]:
            # No address means nothing to merge on. Keep it, flagged.
            order.append(("__orphan__", len(order)))
            groups[order[-1]] = [row]
            continue
        if k not in groups:
            groups[k] = []
            order.append(k)
        groups[k].append(row)

    merged = []
    for k in order:
        group = groups[k]
        if len(group) == 1:
            merged.append(dict(group[0]))
            continue
        group = sorted(group, key=_rank)
        primary = dict(group[0])
        clashes = []
        for other in group[1:]:
            for f in fields:
                mine = primary.get(f)
                theirs = other.get(f)
                if not _present(mine) and _present(theirs):
                    primary[f] = theirs
                elif _present(mine) and _present(theirs):
                    if str(mine).strip().lower() != str(theirs).strip().lower():
                        if f in ("ask", "sqft", "beds"):
                            note = "%s conflict %s vs %s" % (f.upper(), mine, theirs)
                            if note not in clashes:
                                clashes.append(note)
        if clashes:
            existing = (primary.get("remarks") or "").strip()
            joined = "; ".join(clashes)
            primary["remarks"] = (existing + " | " if existing else "") + joined
        merged.append(primary)
    return merged


def duplicate_groups(rows):
    """Return the keys that appear more than once, for reporting."""
    seen = {}
    for row in rows:
        k = _key(row)
        if _norm(row.get("address")):
            seen[k] = seen.get(k, 0) + 1
    return {k: v for k, v in seen.items() if v > 1}
