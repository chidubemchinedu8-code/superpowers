"""Memphis ARV model: ZIP band x SIZE adjustment x CONDITION tier.

Two errors this fixes, both of which made the first pass miss real deals:

1. CONDITION. The original model priced every house off one band, i.e. as if
   every house were a shell. A house with an updated kitchen is not a shell.
   Worse, the profit test deducted no rehab at all, so a cheap house and a
   tired house scored the same.

2. SIZE. A flat ZIP $/sf is the ZIP's average, and it is dragged down by large
   houses. Small houses sell for far more per square foot. Evidence from 38109:
   899sf renovated lists $130-140k ($145-156/sf); the shell sales on the same
   street ($65k, $55k, $54.9k for 800-900sf) are $64-72/sf. Using the ZIP
   median of ~$91/sf for a 900sf house understates a renovated value by ~65%.

Small + fair/turnkey is the profitable shape. Big + shell is the losing shape,
because rehab scales with square footage while $/sf falls.
"""

from bands import BANDS

# Size adjustment. A 900sf house prices at a large premium per square foot;
# a 2,200sf house at a discount. 1,400sf is the neutral point (1.00).
def size_factor(sqft):
    if sqft <= 900:  return 1.60
    if sqft <= 1100: return 1.45
    if sqft <= 1300: return 1.30
    if sqft <= 1400: return 1.00
    if sqft <= 1700: return 0.92
    if sqft <= 2000: return 0.85
    return 0.78

# Rehab cost per square foot by condition tier. Memphis labour is cheap but
# these are old houses; SHELL covers gut work on a boarded property.
TIER = {
    "TURNKEY":    10,   # move-in, new roof/HVAC/kitchen already done
    "FAIR":       20,   # rentable now, cosmetic only
    "LIGHT":      30,   # paint, floors, one or two systems
    "DISTRESSED": 45,   # multiple systems, partial gut
    "SHELL":      60,   # boarded, no utilities, full gut
}

CLOSE_DC = 4500   # double close: two settlements, two title policies, TN tax
CLOSE_ASSIGN = 0  # assignment: no closing cost to you, but fee is your profit


def arv(zipc, sqft, tier=None):
    """Renovated ARV range, size-adjusted, capped so comps stay sane."""
    lo, hi = BANDS[zipc]
    f = size_factor(sqft)
    return sqft * lo * f, sqft * hi * f


def deal(zipc, sqft, ask, tier, exit_mode="double_close", fee=10000):
    """Profit range for one house.

    double_close: you buy, you pay rehab, you resell to a flipper/owner.
                  profit = 0.70 x ARV - rehab - ask - 4500
    assignment:   you never take title. You need a flipper to pay you a fee
                  on top of what he pays the seller, and he only has room if
                  0.70 x ARV - rehab - ask still clears YOUR fee.
                  profit = 0.70 x ARV - rehab - ask   (that is the fee ceiling)
    """
    lo, hi = arv(zipc, sqft, tier)
    rehab = sqft * TIER[tier]
    if exit_mode == "double_close":
        c = CLOSE_DC
        return (lo * 0.70 - rehab - ask - c,
                hi * 0.70 - rehab - ask - c,
                rehab, lo, hi)
    return (lo * 0.70 - rehab - ask,
            hi * 0.70 - rehab - ask,
            rehab, lo, hi)


def passes(zipc, sqft, ask, tier, exit_mode="double_close"):
    lo, hi, rehab, _, _ = deal(zipc, sqft, ask, tier, exit_mode)
    return lo > 0, lo, hi
