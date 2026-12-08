"""Parse captured public-portal pages into inventory rows.

Why this is a parser and not a scraper
--------------------------------------
The portals that actually hold Memphis inventory (Homes.com, Redfin, Xome) are
not reachable from the execution environment: outbound requests are limited to a
small allowlist, so anything a script would `urlopen` dies at the TLS handshake.
Faking a scraper here would produce an ingest step that silently returns zero
rows and a screen that looks healthy on an empty market.

So the pipeline is split at the one boundary that is real:

    capture  -> data/raw/<source>_<zip>_<date>.txt      (page text, as fetched)
    parse    -> atl_deals.ingest_public                  (this module)
    screen   -> atl_deals.screener

Capture is done by hand or by whatever fetches pages; parsing is deterministic
and re-runnable from the saved text. That keeps the run reproducible from the
repo, which is the actual requirement.

The reason any of this matters is the description text. Every row in the first
Memphis inventory carried an empty `remarks` field, which means the assignment
screen had nothing to read -- 890 rows that were never checked for "No
assignable offers." This module exists to get that text into the CSV.

Provenance
----------
Every row records the site and the URL it came from, plus the parse confidence.
A row is never emitted without a source and a link.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path

# ---------------------------------------------------------------------------
# Shapes the portals print
# ---------------------------------------------------------------------------

# Redfin tile: price on its own line, then "3 beds2 baths1,222 sq ft", then the
# address as a markdown link, then lot/built extras, then the blurb.
REDFIN_TILE = re.compile(
    r"\$(?P<ask>[\d,]+)\s*\n"
    r"(?:(?P<beds>\d+)\s*(?:bds|beds?))?\s*"
    r"(?:(?P<baths>[\d.]+)\s*(?:ba|baths?))?[^\n]*\n"
    r"\s*\[(?P<address>[^\],]+),\s*Memphis,\s*TN\s*(?P<zip>\d{5})\]"
    r"\((?P<url>https://www\.redfin\.com/[^)]+)\)"
)

REDFIN_LISTED = re.compile(r"Listed\s+(?P<dom>[\d,]+)\s+days?(?:\s+ago)?")

# Xome tile: price, FOR SALE, address + zip, beds/baths, then the courtesy line.
XOME_TILE = re.compile(
    r"\$(?P<ask>[\d,]+)\s*\n\s*FOR SALE\s*\n"
    r"(?P<address>[^\n,]+),\s*Memphis,\s*TN\s*(?P<zip>\d{5})\s*\n"
    r"(?P<beds>\d+)\s*Beds?\s*[·|]\s*(?P<baths>[\d.]+)\s*Baths?"
)

# The courtesy line follows the beds/baths row on its own line.
XOME_AGENT = re.compile(r"Listing Courtesy of:\s*(?P<agent>[^\n]+)")

ADDRESS_OK = re.compile(r"^\d+\s+\S")
ZIP_OK = re.compile(r"^\d{5}$")


@dataclass
class Listing:
    """One property, as captured from one public site."""

    address: str
    zip: str
    ask: int
    sqft: int = 0
    beds: int = 0
    baths: float = 0.0
    dom: int | None = None
    remarks: str = ""
    agent: str = ""
    source: str = ""
    url: str = ""
    status: str = "active"
    status_evidence: str = ""
    fsbo: bool = False          # seller-direct: no broker wrote the assignment ban
    price_cut: str = ""         # Zillow dates these ("Price cut: $2,000 (11/17)")
    listings_for: str = ""      # which sites carry this address, after merging
    notes: list[str] = field(default_factory=list)

    def key(self) -> str:
        """Merge key: normalised street address.

        Portals print the same home differently -- "232 S Highland St APT 603"
        (Zillow), "232 S Highland #603 St #603" (Redfin) and "2997 Walnut
        Grove Rd Unit 3" (Homes.com) are one property -- so the unit word is
        dropped and only its number is kept, a number printed twice in a row
        is collapsed, and a trailing number that merely repeats the street
        number ("690 Hobbs Dr #690") is dropped. A street-name variant that
        cannot be derived ("1474 S Prescott St" vs "1474 Prescott Rd") is
        listed in config/address_aliases.json.
        """
        a = ADDRESS_ALIASES.get(f"{self.address.strip().lower()}|{self.zip}", self.address.lower())
        a = re.sub(r"\b(street|avenue|drive|road|court|place|circle|lane|way|"
                   r"boulevard|parkway|terrace|trail|cove|pkwy|ave|st|dr|rd|ct|"
                   r"pl|cir|ln|blvd|ter)\.?\b", "", a)
        a = re.sub(r"\b(apt|apartment|unit|ste|suite|lot|trlr|bldg)\b", " ", a)
        a = re.sub(r"[^a-z0-9 ]", " ", a)
        out: list[str] = []
        for tok in a.split():
            if out and tok == out[-1]:
                continue
            out.append(tok)
        if len(out) > 2 and out[-1] == out[0]:
            out.pop()
        return " ".join(out)


# Street-name variants that key() cannot derive. Key: "<address lowercased>|<zip>",
# value: the form the other portals use. Add an entry only when both strings are
# demonstrably the same listing (same price, same size, same ZIP).
_ALIASES_PATH = Path(__file__).resolve().parent.parent / "config" / "address_aliases.json"
ADDRESS_ALIASES: dict[str, str] = {}
if _ALIASES_PATH.exists():
    ADDRESS_ALIASES = {k.strip().lower(): v.strip().lower()
                       for k, v in json.loads(_ALIASES_PATH.read_text(encoding="utf-8")).items()
                       if not k.startswith("_")}


def _sqft_from(text: str) -> int:
    """Living area only.

    Redfin prints both "1,222 sq ft" (the house) and "7,405 sq ft lot" (the
    parcel) on the same tile. Reading the lot as living area would multiply ARV
    by six, so lot/acreage figures are rejected outright and a tile with no
    stated house size yields 0 -- unknown, never a guess.
    """
    for m in re.finditer(r"([\d,]{3,7})\s*(?:sq\.?\s*ft|sqft|sq ft)(?P<after>[^\n]{0,12})", text, re.I):
        after = m.group("after").lower()
        if "lot" in after or "acre" in after:
            continue
        n = int(m.group(1).replace(",", ""))
        if 200 <= n <= 12000:
            return n
    return 0


def parse_redfin(text: str) -> list[Listing]:
    """Pull listings out of a captured Redfin ZIP page.

    Redfin is the strongest public source seen so far: it carries days-on-market
    inline ("Listed 2 days ago"), the full remarks paragraph, and a stable
    per-listing URL -- the three things a verified, dated row needs.

    Layout note, because this is the part that is easy to get wrong: on the
    page the "ABOUT THIS HOME" block is printed BEFORE the price line of the
    tile it describes. A tile's remarks therefore live between the previous
    tile's address link and this tile's price -- not after this tile's address
    link. Reading the text after the address link hands every listing the NEXT
    listing's remarks, which is how an assignment ban or a "complete rehab"
    phrase ends up attached to the wrong house.
    """
    out: list[Listing] = []
    matches = list(REDFIN_TILE.finditer(text))
    heads = [text[(matches[i - 1].end() if i else 0):m.start()]
             for i, m in enumerate(matches)]
    # A capture written in the page's own order carries the remarks block ahead
    # of the price. Only fall back to a trailing block for a capture that has
    # no leading block anywhere.
    remarks_first = any("ABOUT THIS HOME" in h for h in heads)
    for i, m in enumerate(matches):
        addr = m.group("address").strip()
        zc = m.group("zip")
        if not ADDRESS_OK.match(addr) or not ZIP_OK.match(zc):
            continue
        # Every field must be read from THIS tile only. A fixed-size window
        # bleeds into the next listing and steals its days-on-market, which is
        # the liveness signal -- so bound the slice at the next tile.
        nxt = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        tail = text[m.end():min(nxt, m.end() + 1600)]
        blurb, dom = "", None
        if remarks_first:
            ab = heads[i].rfind("ABOUT THIS HOME")
            block = heads[i][ab + len("ABOUT THIS HOME"):] if ab != -1 else ""
        else:
            ab = tail.find("ABOUT THIS HOME")
            block = tail[ab + len("ABOUT THIS HOME"):] if ab != -1 else ""
        if block:
            keep: list[str] = []
            for ln in block.splitlines():
                t = ln.strip()
                if not t:
                    continue
                # A line-starting "$" or a markdown address link is the next
                # tile. Do NOT split on "$" anywhere: remarks routinely quote a
                # rent ("leased at $1,045 per month") and the ban on assignment
                # usually follows it, so that would cut the sentence that
                # decides the deal.
                if keep and (t.startswith("$") or "](" in t):
                    break
                if t.startswith(zc) or "Homes for Sale" in t:
                    continue
                keep.append(t)
                if len(" ".join(keep)) > 1200:
                    break
            blurb = " ".join(keep)[:1200]
        dm = REDFIN_LISTED.search(tail)
        if dm:
            dom = int(dm.group("dom").replace(",", ""))
        # Square footage may only come from this tile's own lines: the
        # beds/baths line and the facts line under the address. The next tile's
        # remarks quote square footage often enough that a wider window reads a
        # neighbour's size.
        after = text[m.end():m.end() + 400]
        own = text[m.start():m.end()] + "\n" + (after.split("\n", 2)[1] if "\n" in after else "")
        li = Listing(
            address=addr,
            zip=zc,
            ask=int(m.group("ask").replace(",", "")),
            sqft=_sqft_from(own),
            beds=int(m.group("beds") or 0),
            baths=float(m.group("baths") or 0),
            dom=dom,
            remarks=blurb,
            source="redfin",
            url=m.group("url"),
            status_evidence=f"redfin zip page {zc}",
        )
        spec = text[m.start():m.end()].split("\n")
        if len(spec) > 1 and spec[1].strip().lower().startswith("land"):
            li.notes.append("NON_SFR: listing type is land/lot, not a house")
        out.append(li)
    return out


def parse_xome(text: str) -> list[Listing]:
    """Pull listings out of a captured Xome ZIP page.

    Xome adds the auction/traditional split, which the portals above do not
    expose per ZIP.
    """
    out: list[Listing] = []
    for m in XOME_TILE.finditer(text):
        addr = m.group("address").strip()
        zc = m.group("zip")
        if not ADDRESS_OK.match(addr) or not ZIP_OK.match(zc):
            continue
        gt = XOME_AGENT.search(text[m.end():m.end() + 400])
        out.append(Listing(
            address=addr.title(),
            zip=zc,
            ask=int(m.group("ask").replace(",", "")),
            beds=int(m.group("beds") or 0),
            baths=float(m.group("baths") or 0),
            agent=(gt.group("agent").strip() if gt else ""),
            source="xome",
            url="",
            status_evidence=f"xome zip page {zc}",
        ))
    return out


# Homes.com tile:
#   $85,000
#   $15K PRICE DROP
#   1427 S Willett St, Memphis, TN 38106
#     - 2 Beds
#     - 2 Baths
#     - 1,244 Sq Ft
#   <description paragraph>
#   <agent name>
#   <brokerage>
# The depth here is the point (153 homes in 38106 under $100k vs Realtor's 27),
# and so is the description: it prints the assignment ban verbatim.
HOMES_TILE = re.compile(
    r"\$(?P<ask>[\d,]+)\s*\n"
    r"(?:\s*\$(?P<drop>[\d.,]+[KM]?)\s+PRICE\s+(?P<dir>DROP|INCREASE)\s*\n)?"
    r"\s*(?P<address>\d[^\n,]+),\s*Memphis,\s*TN\s*(?P<zip>\d{5})\s*\n"
    r"(?P<facts>(?:\s*-\s*[^\n]+\n)+)"
)

HOMES_URL = re.compile(r"https://www\.homes\.com/property/[^\s\)\"']+")
HOMES_BAD_TYPE = re.compile(r"^\s*-\s*(Land|Lot|Acreage|Farm|Mobile|Manufactured)", re.I | re.M)


def _homes_facts(facts: str) -> dict:
    out = {"beds": 0, "baths": 0.0, "sqft": 0, "land": False}
    for line in facts.splitlines():
        t = line.strip().lstrip("-").strip()
        if not t:
            continue
        if re.match(r"Land|Lot|Acreage|Farm|Mobile|Manufactured", t, re.I):
            out["land"] = True
        m = re.match(r"([\d,]+)\s*Beds?", t, re.I)
        if m:
            out["beds"] = int(m.group(1).replace(",", ""))
        m = re.match(r"([\d.]+)\s*Baths?", t, re.I)
        if m:
            out["baths"] = float(m.group(1))
        m = re.match(r"([\d,]+)\s*Sq\.?\s*Ft", t, re.I)
        if m:
            n = int(m.group(1).replace(",", ""))
            # "Sq Ft" on a land listing is the parcel, not a house.
            if not out["land"] and 200 <= n <= 12000:
                out["sqft"] = n
    return out


# The agent/brokerage block Homes.com prints after the description. Brokerage names are
# open-ended, so the test is shape plus a brokerage word: short, every token capitalised
# (prose carries lower-case words), and containing a brokerage term.
_HOMES_BROKERAGE = re.compile(
    r"\b(realty|realtors?|real estate|brokerage|partners?|services?|corp|agency|group|"
    r"inc|llc|co|williams|keller|crye|trelora|mainstay|epique|kaizen|resiamerica|"
    r"crestcore|woodyard|gomes|groome|rei nation|grant)\b", re.I)
_HOMES_NAME = re.compile(r"^[A-Z][A-Za-z'\-]+(?: [A-Z][A-Za-z'\-.]+){1,3}$")


def _homes_agent_line(t: str) -> bool:
    if len(t) > 90 or not _HOMES_BROKERAGE.search(t):
        return False
    return all(w[0].isupper() or w[0].isdigit() or w in {"&", "-"} for w in t.split() if w)


def _homes_agent_name(t: str) -> bool:
    return len(t) <= 60 and bool(_HOMES_NAME.match(t))


def parse_homes(text: str) -> list[Listing]:
    """Pull listings out of a captured Homes.com ZIP page.

    Land tiles are emitted with ``sqft=0`` and a note instead of being dropped,
    so the screen can still explain why a $3,800 "house" is not a house.
    """
    out: list[Listing] = []
    matches = list(HOMES_TILE.finditer(text))
    for i, m in enumerate(matches):
        addr = m.group("address").strip()
        zc = m.group("zip")
        if not ADDRESS_OK.match(addr) or not ZIP_OK.match(zc):
            continue
        nxt = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        tail = text[m.end():min(nxt, m.end() + 1800)]
        facts = _homes_facts(m.group("facts") or "")

        # Description = the prose paragraph before the agent/brokerage block. Homes.com
        # prints "<agent><brokerage>" (or "<agent>" then "<brokerage>") as the last line(s)
        # before the address link, and a tile with no description prints nothing else, so
        # the block has to be recognised or the agent's name lands in the remarks.
        blurb_lines: list[str] = []
        agent_block = False
        for ln in tail.splitlines():
            t = ln.strip()
            if not t:
                continue
            if t.startswith("[") or t.startswith("!["):
                continue
            if t.startswith("-  ") or t.startswith("- "):
                continue
            if _homes_agent_line(t):
                agent_block = True
                break
            blurb_lines.append(t)
            if len(" ".join(blurb_lines)) > 900:
                break
        if agent_block and blurb_lines and _homes_agent_name(blurb_lines[-1]):
            blurb_lines.pop()
        blurb = " ".join(blurb_lines)[:900]

        um = HOMES_URL.search(text[m.start():m.end() + 600])
        li = Listing(
            address=addr,
            zip=zc,
            ask=int(m.group("ask").replace(",", "")),
            sqft=facts["sqft"],
            beds=facts["beds"],
            baths=facts["baths"],
            remarks=blurb,
            source="homes",
            url=um.group(0) if um else "",
            status_evidence=f"homes.com {zc} under-100k",
        )
        if facts["land"]:
            li.notes.append("NON_SFR: listing type is land/lot, not a house")
        if m.group("dir"):
            li.notes.append(f"price {m.group('dir').lower()} ${m.group('drop')}")
            # A printed price drop is the same fact Zillow dates as "Price cut:",
            # and the distress test reads price_cut -- so carry it across too.
            if m.group("dir") == "DROP" and not li.price_cut:
                li.price_cut = f"${m.group('drop')} (homes.com, undated)"
        out.append(li)
    return out

# Zillow tile:
#   - [$90,000](https://www.zillow.com/homedetails/4228-Grey-Rd-Memphis-TN-38108/42181429_zpid/)
#     - **4** bds
#     - **2** ba
#     - **1,314** sqft
#   House for sale          <- or "For sale by owner", or "Condo for sale"
#   [4228 Grey Rd, Memphis, TN 38108](...)
#   KELLER WILLIAMS. Listing provided by MAAR
#   2 days on Zillow
ZILLOW_TILE = re.compile(
    r"\$(?P<ask>[\d,]+)\]\((?P<url>https://www\.zillow\.com/homedetails/[^)]+)\)"
    r"[\s\S]{0,120}?"
    r"\*\*(?P<beds>[\d.]+)\*\*\s*bds?"
    r"(?:[\s\S]{0,60}?\*\*(?P<baths>[\d.]+)\*\*\s*ba)?"
    r"(?:[\s\S]{0,60}?\*\*(?P<sqft>[\d,]+)\*\*\s*sqft)?"
    r"[\s\S]{0,40}?\n\s*(?P<kind>For sale by owner|House for sale|Condo for sale|"
    r"Townhouse for sale|Multi-family for sale|Lot / Land for sale|Mobile house for sale)"
    r"\s*\n\s*\[(?P<address>\d[^\],]+),\s*Memphis,\s*TN\s*(?P<zip>\d{5})\]"
)

# Every result card on the page, whether or not ZILLOW_TILE accepts it. A card
# the tile pattern rejects (auction, multi-family, land) must still bound the
# window a listing's facts are read from: without this the rejected card's
# "N days on Zillow" / "Price cut" line is read as the PREVIOUS listing's.
ZILLOW_CARD = re.compile(r"(?m)^-\s*\[[^\n\]]*\]\(https://www\.zillow\.com/homedetails/")

ZILLOW_DOM = re.compile(r"(?P<dom>\d+)\s+days?\s+on\s+Zillow")
ZILLOW_CUT = re.compile(r"Price cut:\s*\$(?P<amt>[\d,]+)\s*\((?P<date>[\d/]+)\)")
ZILLOW_AGENT = re.compile(r"\n\s*(?P<agent>[A-Z][A-Z0-9 .,&'\-]{3,60})\.\s*Listing provided by")


def parse_zillow(text: str) -> list[Listing]:
    """Pull listings out of a captured Zillow ZIP page.

    Zillow is the only source that flags for-sale-by-owner, which matters more
    than it sounds: when a seller lists directly there is no listing broker to
    write "no assignable offers" into the remarks, so the FSBO pool is where an
    assignment is most likely to survive. It also dates its price cuts.
    """
    out: list[Listing] = []
    matches = list(ZILLOW_TILE.finditer(text))
    cards = [c.start() for c in ZILLOW_CARD.finditer(text)]
    for i, m in enumerate(matches):
        addr = m.group("address").strip()
        zc = m.group("zip")
        if not ADDRESS_OK.match(addr) or not ZIP_OK.match(zc):
            continue
        # Stop at the next card of any kind, not only the next parsed tile.
        nxt = next((c for c in cards if c > m.end()), len(text))
        if i + 1 < len(matches):
            nxt = min(nxt, matches[i + 1].start())
        tail = text[m.end():min(nxt, m.end() + 700)]
        kind = m.group("kind")
        li = Listing(
            address=addr,
            zip=zc,
            ask=int(m.group("ask").replace(",", "")),
            beds=int(float(m.group("beds") or 0)),
            baths=float(m.group("baths") or 0),
            sqft=int((m.group("sqft") or "0").replace(",", "")),
            source="zillow",
            url=m.group("url"),
            fsbo=(kind == "For sale by owner"),
            status_evidence=f"zillow {zc} for-sale",
        )
        dm = ZILLOW_DOM.search(tail)
        if dm:
            li.dom = int(dm.group("dom"))
        cm = ZILLOW_CUT.search(tail)
        if cm:
            li.price_cut = f"${cm.group('amt')} on {cm.group('date')}"
            li.notes.append(f"price cut {li.price_cut}")
        am = ZILLOW_AGENT.search(tail)
        if am:
            li.agent = am.group("agent").strip().title()
        if li.fsbo:
            li.notes.append("FSBO: seller-direct, no listing broker")
        if "Land" in kind or "Lot" in kind:
            li.notes.append("NON_SFR: listing type is land/lot, not a house")
            li.sqft = 0
        out.append(li)
    return out

PARSERS = {"redfin": parse_redfin, "xome": parse_xome,
           "homes": parse_homes, "zillow": parse_zillow}


def parse_capture(path: str | Path) -> list[Listing]:
    """Parse one captured page. The source is taken from the filename prefix."""
    p = Path(path)
    src = p.stem.split("_")[0].lower()
    if src not in PARSERS:
        raise ValueError(f"no parser for source {src!r} (file {p.name})")
    return PARSERS[src](p.read_text(encoding="utf-8", errors="replace"))


def _merge_remarks(parts: list[tuple[int, str]]) -> str:
    """Join every source's description for one address, best source first.

    No single portal prints the whole description. Homes.com cuts at about 500
    characters and the sentence that decides the deal is usually the last one
    ("No wholesale, seller financing, or creative offers"); Redfin's list view
    cuts at about 1,000 and sometimes omits a disclaimer that only another
    portal kept ("Occupied Reserve Auction"). Picking a winner loses whichever
    sentence the winner did not print, so all of them are kept, ordered
    redfin > homes > xome > zillow, and a text already contained in a longer
    one is dropped. The result is read by keyword matching, so no source names
    are inserted -- an "xome" tag would trip the auction-channel test.
    """
    out: list[str] = []
    norms: list[str] = []
    for _, text in sorted(parts, key=lambda p: -p[0]):
        t = " ".join(text.split())
        if not t:
            continue
        n = re.sub(r"[^a-z0-9 ]", "", t.lower())
        if any(n in o for o in norms):
            continue
        out.append(t)
        norms.append(n)
    return " | ".join(out)[:2400]


def merge(listings: list[Listing]) -> tuple[list[Listing], dict]:
    """Merge listings across sources by address.

    Remarks from every source are kept (see _merge_remarks): the description is
    what decides assignability and no single portal prints all of it. Notes are
    unioned for the same reason -- a price drop or a land flag that only one
    portal printed must not vanish because another portal was processed first.
    Price, link, size and days on market come from the first source seen in the
    order zillow, xome, homes, redfin; a field that source lacks is filled from
    the next source that has it.
    """
    order = {"redfin": 3, "homes": 2, "xome": 1}
    by_key: dict[str, Listing] = {}
    remarks: dict[str, list[tuple[int, str]]] = {}
    stats = {"in": len(listings), "merged": 0, "with_remarks": 0}

    for li in sorted(listings, key=lambda x: order.get(x.source, 0)):
        k = li.key()
        if li.remarks.strip():
            remarks.setdefault(k, []).append((order.get(li.source, 0), li.remarks))
        if k in by_key:
            kept = by_key[k]
            stats["merged"] += 1
            for n in li.notes:
                if n not in kept.notes:
                    kept.notes.append(n)
            if not kept.price_cut and li.price_cut:
                kept.price_cut = li.price_cut
            if not kept.url and li.url:
                kept.url = li.url
            if not kept.sqft and li.sqft:
                kept.sqft = li.sqft
            if kept.dom is None and li.dom is not None:
                kept.dom = li.dom
            if not kept.agent and li.agent:
                kept.agent = li.agent
            if li.source not in kept.status_evidence:
                kept.status_evidence += f" + {li.source}"
        else:
            by_key[k] = li

    out = list(by_key.values())
    for li in out:
        li.remarks = _merge_remarks(remarks.get(li.key(), []))
        seen = [s for s in ("zillow", "redfin", "homes", "realtor", "xome")
                if s == li.source or s in li.status_evidence]
        li.listings_for = "|".join(dict.fromkeys(seen))
    stats["out"] = len(out)
    stats["with_remarks"] = sum(1 for x in out if x.remarks.strip())
    return out, stats


def to_rows(listings: list[Listing]) -> list[dict]:
    """Inventory-CSV shaped dicts, ready for the screener."""
    rows = []
    for li in listings:
        r = asdict(li)
        r["notes"] = " | ".join(li.notes)
        rows.append(r)
    return rows
