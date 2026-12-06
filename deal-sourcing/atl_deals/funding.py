"""Transactional funding model for a double close.

A double close is two settlements: A to B (you buy from the seller) and
B to C (your end buyer buys from you). Transactional funding is a short
term loan that supplies the money for settlement A so settlement A and
settlement B can happen back to back, usually the same day.

WHAT THIS REPLACES
The old model charged a flat $4,500 for a double close. That is wrong in
both directions. A $10,000 house does not cost $4,500 to close twice, and
a $120,000 house costs more than $4,500. This module prices the actual
line items plus the actual funding cost.

COSTS, BY LINE ITEM
  funding fee      transactional lender charges 1% to 2% of the funded
                   amount, with a minimum. This is the big one and the one
                   the flat fee ignored.
  title, leg A     owner's title policy on the buy. Short hold, so this is
                   the cheap leg.
  title, leg B     owner's plus lender's policy on the resale.
  transfer tax     TN charges $0.37 per $100 of consideration, both legs.
  recording        two deeds, roughly $25 each.
  settlement fees  two closings at roughly $350 each.
  wire and courier two outbound wires.

WHAT IT DOES NOT INCLUDE
Rehab, holding costs, insurance, taxes, utilities, or the end buyer's
closing costs. Those belong to the deal, not to the funding.

HONEST LIMIT
These are market-standard ranges, not quotes. A real lender quotes on the
specific file. Every number here is a parameter so it can be replaced with
a real quote without touching the maths.
"""

from __future__ import annotations

from dataclasses import dataclass

# TN transfer tax: $0.37 per $100 of consideration, rounded up per $100.
TN_TRANSFER_TAX_PER_100 = 0.37


def transfer_tax(consideration: int) -> int:
    """Tennessee transfer tax on one leg of a sale."""
    if consideration <= 0:
        return 0
    hundreds = (consideration + 99) // 100
    return int(round(hundreds * TN_TRANSFER_TAX_PER_100))


def title_policy(price: int, *, owner_and_lender: bool) -> int:
    """Rough title premium. Bucketed, because real rate cards are bucketed.

    Leg A is an owner's policy only on a short-hold buy.
    Leg B carries owner's plus a lender's policy, so it costs more.
    """
    if price <= 0:
        return 0
    if price < 50_000:
        base = 550
    elif price < 100_000:
        base = 850
    elif price < 200_000:
        base = 1_300
    elif price < 350_000:
        base = 1_900
    else:
        base = 2_600
    return int(base * 1.55) if owner_and_lender else base


@dataclass(frozen=True)
class FundingTerms:
    """Everything a transactional lender and two closings actually charge."""

    rate: float = 0.015          # funding fee as a share of the funded amount
    minimum_fee: int = 1_200     # lenders have a floor; this is the common one
    settlement_fee: int = 350    # per closing
    recording_fee: int = 25      # per deed recorded
    wire_fee: int = 35           # per outbound wire
    _quoted: bool = False        # False means these are modelled, not quoted

    @property
    def quoted(self) -> bool:
        return self._quoted


MODELLED = FundingTerms()


def funding_cost(purchase_price: int, resale_price: int,
                 terms: FundingTerms = MODELLED) -> dict:
    """Itemised cost of funding and settling one double close.

    purchase_price is what you pay the seller at settlement A.
    resale_price    is what your end buyer pays you at settlement B.
    """
    if purchase_price <= 0:
        return {"total": 0, "funding_fee": 0, "title": 0, "transfer_tax": 0,
                "settlement": 0, "recording": 0, "wire": 0, "quoted": terms.quoted}

    funding_fee = max(int(round(purchase_price * terms.rate)), terms.minimum_fee)
    title = title_policy(purchase_price, owner_and_lender=False) + \
            title_policy(resale_price, owner_and_lender=True)
    tax = transfer_tax(purchase_price) + transfer_tax(resale_price)
    settlement = terms.settlement_fee * 2
    recording = terms.recording_fee * 2
    wire = terms.wire_fee * 2

    total = funding_fee + title + tax + settlement + recording + wire
    return {
        "total": total,
        "funding_fee": funding_fee,
        "title": title,
        "transfer_tax": tax,
        "settlement": settlement,
        "recording": recording,
        "wire": wire,
        "quoted": terms.quoted,
    }
