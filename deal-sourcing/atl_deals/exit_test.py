"""End-buyer spread test — the gate that decides whether a deal can be sold.

A wholesale deal has two customers. The seller must accept a discount, and the
end buyer must still make money after repairs. The acquisition buy box only
tests the first. This module tests the second, because deals die there.

Worked example — the Columbus deal that died:

    ARV                       $219,100
    buyer ceiling (70%)       $153,370   <- what a flipper will pay, all-in
    assignment price           $115,000
    repairs                     $30,000
    buyer closing (3% ARV)       $6,573
    buyer all-in              $151,573
    BUYER SPREAD                $1,797   <- "there's no discount for the buyer"

The deal was not lost on ARV or on the seller. It was lost because the buyer
had $1,797 of incentive to take on $30,000 of work. The seller's price was
fine. The buyer's price never existed.

Every number here is either supplied by the operator or derived by code.
Nothing is guessed.
"""

from __future__ import annotations

from dataclasses import dataclass

DEFAULTS = {
    "buyer_arv_factor": 0.70,
    "buyer_closing_pct": 0.03,
    "min_buyer_spread": 15_000,
    "min_assignment_fee": 5_000,
}


@dataclass
class ExitTest:
    """Can an end buyer be found at a price that still pays you?"""

    buyer_ceiling: int
    buyer_all_in: int
    buyer_spread: int
    max_assignment: int
    max_fee_at_contract: int
    min_buyer_spread: int
    min_assignment_fee: int
    repairs: int
    workable: bool
    reason: str

    @property
    def verdict(self) -> str:
        return "workable" if self.workable else "no buyer spread"


def test_exit(
    arv: int,
    contract_price: int,
    repairs: int,
    cfg: dict | None = None,
    assignment_price: int | None = None,
    fee: int = 10_000,
) -> ExitTest:
    """Test the end-buyer side of an assignment.

    `assignment_price` is what you intend to sell at. If omitted it is
    `contract_price + fee`, i.e. your standard fee.

    `repairs` is the operator's number. It is required: with no repair figure
    the buyer's all-in cost is unknown and this test cannot run. Callers must
    treat that as "unpriced", never as "passes".
    """
    ex = {**DEFAULTS, **(cfg or {}).get("exit", {})}
    factor = float(ex["buyer_arv_factor"])
    close_pct = float(ex["buyer_closing_pct"])
    min_spread = int(ex["min_buyer_spread"])
    min_fee = int(ex["min_assignment_fee"])

    aim = assignment_price if assignment_price is not None else contract_price + fee

    ceiling = int(round(arv * factor, -2))
    closing = int(round(arv * close_pct, -2))
    all_in = aim + repairs + closing
    spread = ceiling - all_in

    # The most you can sell for without the buyer walking away.
    max_assignment = ceiling - repairs - closing
    # The most fee your contract price can carry once the buyer is satisfied.
    max_fee = max_assignment - contract_price

    reasons = []
    if spread < min_spread:
        reasons.append(
            f"buyer gets ${spread:,} on ${repairs:,} of repairs "
            f"(needs ${min_spread:,})"
        )
    if max_fee < min_fee:
        reasons.append(
            f"contract ${contract_price:,} leaves at most ${max_fee:,} fee "
            f"(needs ${min_fee:,})"
        )

    return ExitTest(
        buyer_ceiling=ceiling,
        buyer_all_in=all_in,
        buyer_spread=spread,
        max_assignment=max_assignment,
        max_fee_at_contract=max_fee,
        min_buyer_spread=min_spread,
        min_assignment_fee=min_fee,
        repairs=repairs,
        workable=not reasons,
        reason="; ".join(reasons) if reasons else "buyer has room and you keep your fee",
    )


def max_contract_for(
    arv: int, repairs: int, cfg: dict | None = None, fee: int = 10_000
) -> int:
    """Highest contract price that still clears the buyer test with your fee.

    This is the number to bring to the seller once you know the repairs.
    """
    ex = {**DEFAULTS, **(cfg or {}).get("exit", {})}
    ceiling = int(round(arv * float(ex["buyer_arv_factor"]), -2))
    closing = int(round(arv * float(ex["buyer_closing_pct"]), -2))
    return ceiling - repairs - closing - fee
