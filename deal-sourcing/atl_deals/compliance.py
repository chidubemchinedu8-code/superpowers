"""Contact compliance gate.

Two lists gate outreach, both plain CSV you maintain:

- `data/dnc.csv`     - phone/email that must never be dialed/mailed (federal +
                       state DNC, prior opt-outs, your own do-not-contact list)
- `data/consent.csv` - optional ledger: `phone_or_email,status,date,note` where
                       status is `opt_in`, `opt_out`, or `existing_relationship`

The pipeline never fabricates consent. A listing with no ledger entry is still
"contactable" from a data standpoint but is labeled `cold` in the Sheet so you
know to scrub it against your calling platform before dialing.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

from .core import Contact, Listing

DNC_STATUSES = {"opt_out", "dnc", "do_not_contact"}


def _norm(value: str) -> str:
    return "".join(ch for ch in (value or "").lower() if ch.isalnum() or ch == "@" or ch == ".")


@dataclass
class ComplianceCheck:
    reachable: bool
    blocked: bool
    block_reason: str
    consent: str  # opt_in | existing_relationship | cold
    channel: str  # phone | email | none


def load_dnc(path: Path | None) -> set[str]:
    if not path or not path.exists():
        return set()
    keys: set[str] = set()
    with path.open(newline="", encoding="utf-8") as fh:
        for row in csv.reader(fh):
            for cell in row:
                n = _norm(cell)
                if n and n not in {"phone", "email"}:
                    keys.add(n)
    return keys


def load_consent(path: Path | None) -> dict[str, str]:
    if not path or not path.exists():
        return {}
    ledger: dict[str, str] = {}
    with path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            key = _norm(row.get("phone_or_email", ""))
            status = (row.get("status") or "").strip().lower()
            if key and status:
                ledger[key] = status
    return ledger


def check(
    listing: Listing, dnc: set[str], consent: dict[str, str]
) -> ComplianceCheck:
    contact: Contact = listing.best_contact()
    if not contact.reachable:
        return ComplianceCheck(False, False, "no contact in feed", "none", "none")

    channel = "phone" if contact.phone else "email"
    key = _norm(contact.phone or contact.email)

    if key in dnc:
        return ComplianceCheck(True, True, "on DNC list", "none", channel)

    status = consent.get(key, "")
    if status in DNC_STATUSES:
        return ComplianceCheck(True, True, f"consent ledger: {status}", "none", channel)
    if status:
        return ComplianceCheck(True, False, "", status, channel)
    return ComplianceCheck(True, False, "", "cold", channel)
