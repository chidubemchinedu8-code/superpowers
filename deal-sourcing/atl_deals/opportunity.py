"""Rank listings by opportunity, not by a single pass/fail gate.

The old screen asked one question: does this clear MAO at the asking price?
That is the wrong question for a sourcer. A house priced $6,000 above the
ceiling is not a rejection -- it is a negotiation target, and the number that
matters is how much discount is required.

So this module computes, for every listing:

    haircut  = (ask - ceiling) / ask        how far below ask you must buy
    profit   = ceiling - ask                what is there at the current ask

and sorts into a callable order:

    TAKE     profit > min_profit            buy at or near ask, deal is there
    NEGOTIATE haircut <= max_haircut       needs a real discount, worth the call
    WATCH    haircut <= watch_haircut      needs a discount bigger than likely
    PASS     everything else               unreachable, kept for the ledger

Nothing is dropped. A rejected house with a reason is an asset: it stops the
same address being re-screened next week.

Two exit modes, because they are different businesses:

    assignment      you never take title. You need MAO_assign = 0.70 x ARV -
                    fee, and the buyer pays that plus your fee.
    double_close    you take title. You fund rehab and two closings, and
                    0.70 x ARV is yours less costs.

REHAB IS NOT MODELLED HERE, ON PURPOSE. The operator runs their own rehab
numbers. What this module computes instead is the BUDGET the deal can absorb:

    rehab_budget = 0.70 x ARV_low - fee - ask

A deal is TAKE when the operator's real rehab number fits inside the budget.
The tool never guesses the spend, so it never predicts a profit it cannot
stand behind - it states the room available and lets the operator fill it.

A double close genuinely unlocks inventory whose remarks ban assignments --
the ban cannot reach a second closing once you are the vested buyer. That is
why `assignment_blocked` does not exclude a row from double-close sourcing.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .condition import ConditionModel
from .funding import funding_cost

# A double close is funded by transactional funding: a short term loan that
# carries settlement A so settlement A and B close back to back. The cost is
# NOT flat. See atl_deals/funding.py for the line items. This constant is kept
# only for the assignment path, which never takes title and so has no funding.
CLOSING_COST_DOUBLE_CLOSE = 0
CLOSING_COST_ASSIGNMENT = 0

BAND_TAKE = "TAKE"
BAND_THIN = "THIN"
BAND_NEGOTIATE = "NEGOTIATE"
BAND_WATCH = "WATCH"
BAND_PASS = "PASS"
BAND_VERIFY = "VERIFY"   # too good to be true: data error or title problem
BAND_DEAD = "DEAD"       # not buyable: sold, pending, or already a rental

# Listing status. A listing is only callable if it is still for sale.
# Everything else is kept in the output but can never be TAKE.
STATUS_ACTIVE = "active"
STATUS_PENDING = "pending"
STATUS_SOLD = "sold"
STATUS_RENTAL = "rental"      # sold and now leased out; nobody to call
STATUS_OFF_MARKET = "off_market"
STATUS_UNKNOWN = "unknown"    # never verified - not callable at face value
STATUS_CONFLICT = "conflict"  # a sold record AND a live listing: trust neither
STATUS_NOT_SFR = "not_sfr"    # condo or vacant land: the single-family ARV model cannot price it
STATUS_NOT_ASSIGNABLE = "not_assignable"  # listing bans assignment of contract: cannot wholesale it

STATUS_LABEL = {
    STATUS_ACTIVE: "For sale",
    STATUS_PENDING: "Under contract",
    STATUS_SOLD: "Sold",
    STATUS_RENTAL: "Sold, now a rental",
    STATUS_OFF_MARKET: "Off market",
    STATUS_UNKNOWN: "Unverified",
    STATUS_CONFLICT: "Conflicting records",
    STATUS_NOT_SFR: "Not single-family (condo/land)",
    STATUS_NOT_ASSIGNABLE: "Listing bans assignment",
}

# Statuses that mean there is no seller to negotiate with today.
# Conservative default: if a sold record exists at all, a row is not callable
# until a human clears it. Half the "live" rows in this market turned out to
# have sold records, so the safe reading of a conflict is "assume gone".
NOT_BUYABLE = {
    STATUS_PENDING, STATUS_SOLD, STATUS_RENTAL, STATUS_OFF_MARKET, STATUS_CONFLICT,
    STATUS_NOT_SFR, STATUS_NOT_ASSIGNABLE,
}


@dataclass
class Opportunity:
    address: str
    ask: int
    cond: ConditionModel

    # Outcomes, both exits priced so the sheet can show either.
    ceiling_assign: int = 0
    ceiling_double_close: int = 0
    profit_assign: int = 0
    profit_double_close: int = 0
    haircut_assign: float = 0.0
    haircut_double_close: float = 0.0

    band: str = BAND_PASS
    status: str = STATUS_UNKNOWN
    # Ceiling on rehab spend, not an estimate of it. See module docstring.
    rehab_budget: int = 0
    status_evidence: str = ""
    exit_mode: str = "double_close"
    discount_needed: int = 0
    reasons: list[str] = field(default_factory=list)

    @property
    def best_profit(self) -> int:
        return max(self.profit_assign, self.profit_double_close)

    @property
    def profit_per_sqft(self) -> float:
        if not self.cond.sqft:
            return 0.0
        return self.best_profit / self.cond.sqft

    def explain(self) -> str:
        bits = [
            f"{self.address}: ask ${self.ask:,}, ceiling ${self.ceiling_double_close:,}"
            f" ({self.cond.tier}, ARV ${self.cond.arv_low:,}-${self.cond.arv_high:,},"
         f" rehab budget ${self.rehab_budget:,})"
        ]
        if self.band == BAND_TAKE:
            bits.append(f"deal is here now, profit ${self.profit_double_close:,}")
        elif self.band == BAND_NEGOTIATE:
            bits.append(f"needs ${self.discount_needed:,} off ask to work")
        elif self.band == BAND_VERIFY:
            bits.append("price is too far below ARV to trust - verify the property")
        elif self.band == BAND_THIN:
            bits.append(
                f"clears at the ask but only ${self.best_profit:,} - below the profit bar"
            )
        elif self.band == BAND_WATCH:
            bits.append(f"needs ${self.discount_needed:,} off, unlikely but watch")
        return "; ".join(bits)


def _ceiling(arv_low: int, arv_high: int, factor: float, fee: int, closing: int) -> int:
    """Ceiling from the LOW arv on purpose: never offer off the optimistic end.

    No rehab term. This is the most you can pay and still leave the fee, before
    a single dollar of work. The rehab budget is this ceiling minus the ask.
    """
    del arv_high
    return int(round(arv_low * factor - fee - closing))


def _ceiling_funded(arv_low: int, factor: float, fee: int,
                    terms=None) -> int:
    """Ceiling for a double close, net of real transactional funding cost.

    The funding cost depends on the purchase price, which is the ceiling we
    are solving for, so this iterates to a fixed point. It converges in a few
    passes because the funding fee is a small share of the price.
    """
    from .funding import MODELLED
    terms = terms or MODELLED
    resale = int(round(arv_low * factor))
    guess = int(round(resale - fee))
    if guess <= 0:
        return guess
    for _ in range(8):
        cost = funding_cost(guess, resale, terms)["total"]
        nxt = int(round(resale - fee - cost))
        if nxt == guess:
            break
        guess = nxt
    return guess


def evaluate(
    address: str,
    ask: int,
    cond: ConditionModel,
    *,
    factor: float = 0.70,
    fee: int = 10_000,
    min_profit: int = 12_000,
    max_haircut: float = 0.25,
    watch_haircut: float = 0.40,
    max_profit: int = 75_000,
    min_budget: int = 25_000,
    status: str = STATUS_UNKNOWN,
    status_evidence: str = "",
) -> Opportunity:
    """Score one listing. Thresholds are config-driven, not hard-coded.

    Grading is on REHAB BUDGET, not on profit. Profit without a rehab number
    is a number with the biggest cost missing, so this module refuses to rank
    on it. The budget is what the house can absorb before the deal stops
    paying; whether that is enough for the actual work is the operator's call.
    """
    opp = Opportunity(
        address=address, ask=ask, cond=cond,
        status=status, status_evidence=status_evidence,
    )
    if ask <= 0:
        opp.reasons.append("no asking price")
        return opp

    # STATUS GATE - runs before any profit math and outranks it.
    # A house that already sold cannot be wholesaled no matter how good the
    # spread looks. This is the check that was missing: 1106 Parkland Rd sold
    # 12/1/2025 for $70,000 and was sitting in the list at $79,000 as if live.
    # A dead row is kept in the output so the operator can see it was checked,
    # but it can never be TAKE, THIN or NEGOTIATE.
    if status in NOT_BUYABLE:
        opp.band = BAND_DEAD
        opp.discount_needed = 0
        opp.reasons.append(
            f"{STATUS_LABEL.get(status, status)}"
            + (f" - {status_evidence}" if status_evidence else "")
            + " - no seller to negotiate with"
        )
        return opp

    # UNVERIFIED GATE. An unverified row has never had its status confirmed, so
    # it must never sit in the callable list. It is not DEAD either - nobody has
    # checked yet. It caps at VERIFY: the numbers stay visible so the operator
    # can see whether a confirmation call is worth making, but it cannot be a
    # TAKE until someone proves the listing is live.
    unverified = status == STATUS_UNKNOWN

    opp.ceiling_assign = _ceiling(
        cond.arv_low, cond.arv_high, factor, fee, CLOSING_COST_ASSIGNMENT
    )
    opp.ceiling_double_close = _ceiling_funded(cond.arv_low, factor, fee)

    # What rehab can cost before this deal stops paying. Negative means the ask
    # is too high even for a turnkey house.
    opp.rehab_budget = int(round(cond.arv_low * factor - fee - ask))

    # Assignment: the buyer pays MAO and you take `fee` on top, so the fee is
    # already netted out of the ceiling above.
    #
    # These two are the spread with NO rehab subtracted. They are kept because
    # the funding cost differs between the exits and the operator may want to
    # compare, but they are NOT profit and nothing grades on them. Read
    # rehab_budget instead - that is the same money, stated as a budget.
    opp.profit_assign = opp.ceiling_assign - ask
    opp.profit_double_close = opp.ceiling_double_close - ask

    opp.haircut_assign = (ask - opp.ceiling_assign) / ask
    opp.haircut_double_close = (ask - opp.ceiling_double_close) / ask

    # Sanity gate. A house offered far under its modelled ARV is a data error,
    # a title problem, or a gutted interior the remarks never mention. Those are
    # worth a call but must never be the top of a call list pretending to be a
    # clean deal. Locked to VERIFY so the operator looks before a rep calls.
    # Sized in dollars, not as a % of ARV. Real Memphis deals legitimately sit
    # at 21-30% of ARV (993 Alaska is $27k on a $130,500 ARV), so a ratio floor
    # flags the best rows. What is not real is a dollar profit so large that the
    # inputs must be wrong.
    if opp.rehab_budget > max_profit:
        opp.band = BAND_VERIFY
        opp.reasons.append(
            f"a ${opp.rehab_budget:,} rehab budget on a ${ask:,} ask is too much room"
            f" - verify the ARV before calling"
        )
        opp.discount_needed = 0
        return opp

    if unverified:
        opp.band = BAND_VERIFY
        opp.reasons.append(
            "status never verified - confirm the listing is still live before calling"
        )
        opp.discount_needed = 0
        return opp

    # Grade on the rehab budget. A deal is only worth working if the work fits
    # inside what the spread can absorb.
    #
    #   budget >= min_budget   worth working at this ask
    #   0 <= budget < min      clears, but the room is too thin to be worth the
    #                          cash and time - and no phone call fixes that
    #   budget < 0             you need the price down before the work is even
    #                          fundable; the discount is named
    if opp.rehab_budget >= min_budget:
        opp.band = BAND_TAKE
        opp.exit_mode = (
            "double_close" if opp.ceiling_double_close < opp.ceiling_assign
            else "assignment"
        )
        opp.discount_needed = 0
    elif opp.rehab_budget >= 0:
        opp.band = BAND_THIN
        opp.exit_mode = "double_close"
        opp.discount_needed = 0
        opp.reasons.append(
            f"only ${opp.rehab_budget:,} of room at the ask - under the ${min_budget:,} bar"
        )
    else:
        opp.discount_needed = abs(opp.rehab_budget)
        need = opp.discount_needed / ask if ask else 1.0
        if need <= max_haircut:
            opp.band = BAND_NEGOTIATE
        elif need <= watch_haircut:
            opp.band = BAND_WATCH
        else:
            opp.band = BAND_PASS
    return opp


def rank(opps: list[Opportunity]) -> list[Opportunity]:
    """Callable order: best live deal first, then least discount needed.

    Sorting intent is that a rep works top-down and stops when the list stops
    paying. TAKE first, then NEGOTIATE by smallest haircut (cheapest argument
    to win), then WATCH, then everything else.
    """
    order = {
        BAND_TAKE: 0,
        BAND_THIN: 1,
        BAND_NEGOTIATE: 2,
        BAND_VERIFY: 3,
        BAND_WATCH: 4,
        BAND_PASS: 5,
        BAND_DEAD: 99,
    }

    def key(o: Opportunity):
        return (
            order.get(o.band, 9),
            o.discount_needed
            if o.band in (BAND_NEGOTIATE, BAND_WATCH)
            else -o.best_profit,
        )

    return sorted(opps, key=key)
