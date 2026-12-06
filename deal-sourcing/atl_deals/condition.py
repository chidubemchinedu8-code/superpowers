"""Condition and size model: what a house is worth, and what the work costs.

Two corrections that this module exists to make:

1. CONDITION. The underwriting stage deliberately does not model repairs --
   the operator inspects and sets them. That is right for one property and
   impossible for a thousand. Screener needs a *first-pass* repair estimate so
   that a cheap shell and a cheap tidy house stop scoring the same. The
   operator's inspection still overrides it; `SHEET` flags every row built on
   a modelled figure.

2. SIZE. A ZIP's median $/sqft is an average, and it is dragged down by large
   houses. Small houses sell at a large premium per square foot. Measured in
   Memphis 38109, all 800-916 sqft:

       sold as shells      $54,900-65,000   ($64-72/sf)
       remodeled asks     $130,000-140,000  ($145-156/sf)

   The same 899 sqft house both ways. A flat band of $91/sf understated the
   renovated value by about 65%, which is why the first Memphis pass ranked
   shells above tidy houses and missed the actual deals.

This is a screening model, not an appraisal. It exists to rank thousands of
listings into a callable order, and every output carries the tier it assumed.
"""

from __future__ import annotations

from dataclasses import dataclass

# Condition tiers and the cost to bring the house to retail condition, $/sqft.
# Memphis labour is cheap; these are not national averages.
TIER_REHAB_PSF = {
    "TURNKEY": 5,       # retail-ready now; only carrying and cosmetic
    "FAIR": 20,         # rentable today, cosmetic plus maybe one system
    "LIGHT": 30,        # paint, floors, kitchen, one or two systems
    "DISTRESSED": 45,   # several systems, partial gut, likely vacant
    "SHELL": 60,        # boarded, no utilities, full gut
}

# Order matters: used for sorting and for upgrading, never downgrading.
TIER_ORDER = ["SHELL", "DISTRESSED", "LIGHT", "FAIR", "TURNKEY"]

# Size adjustment applied to the ZIP band. A 900 sqft house prices at a large
# premium per sqft; a 2,200 sqft house at a discount. 1,400 sqft is neutral.
_SIZE_STEPS = [
    (900, 1.60),
    (1100, 1.45),
    (1300, 1.30),
    (1400, 1.00),
    (1700, 0.92),
    (2000, 0.85),
]
_LARGE_FACTOR = 0.78


def size_factor(sqft: int | None) -> float:
    """Multiplier on the ZIP $/sqft band for this house's size."""
    if not sqft or sqft <= 0:
        return 1.0
    for ceiling, factor in _SIZE_STEPS:
        if sqft <= ceiling:
            return factor
    return _LARGE_FACTOR


def rehab_cost(sqft: int | None, tier: str) -> int:
    """Modelled cost to bring the house to retail condition."""
    if not sqft or sqft <= 0:
        return 0
    return int(round(sqft * TIER_REHAB_PSF.get(tier, TIER_REHAB_PSF["LIGHT"])))


def adjusted_arv(band: tuple[float, float], sqft: int | None) -> tuple[int, int]:
    """ZIP band x size adjustment, as a dollar range."""
    lo, hi = band
    f = size_factor(sqft)
    if not sqft:
        return 0, 0
    return int(round(sqft * lo * f)), int(round(sqft * hi * f))


# ---------------------------------------------------------------------------
# Condition inference from listing remarks
# ---------------------------------------------------------------------------

# Checked strongest-signal first. A listing that says "new roof, new HVAC,
# move-in ready" should not be dragged down to SHELL by the word "as is",
# which appears on half of all Memphis inventory regardless of condition.
_TIER_CUES: list[tuple[str, tuple[str, ...]]] = [
    ("TURNKEY", (
        "move in ready", "move-in ready", "fully remodeled", "completely remodeled",
        "fully renovated", "completely renovated", "new roof", "new hvac",
        "brand new roof", "brand new hvac", "brand new windows",
        "brand new electrical", "brand new plumbing",
        "turnkey", "turn key", "recently remodeled",
    )),
    ("DISTRESSED", (
        "gutted", "gut ", "boarded", "uninhabitable", "fire damage",
        "water damage", "foundation issue", "structural", "no utilities",
        "condemned", "full rehab", "complete rehab", "full gut", "shell",
    )),
    ("FAIR", (
        "well maintained", "good condition", "great condition", "excellent condition",
        "updated kitchen", "newer roof", "newer hvac", "new flooring",
        "fresh paint", "remodeled", "renovated", "tenant occupied",
        "rented", "income producing", "cosmetic",
    )),
    ("LIGHT", (
        "fixer", "needs tlc", "needs work", "handyman", "investor special",
        "as is", "as-is", "sweat equity", "bring your contractor",
        "needs updating", "dated", "original condition", "value add",
        "project", "diy",
    )),
]


# Listing language is about the ad, not the house. "Brand new listing" and
# "new on market" once inferred TURNKEY and cut a rehab estimate by 83 percent,
# which manufactured a TAKE. Strip these before reading condition cues.
_LISTING_PHRASES = (
    "brand new listing", "new listing", "newly listed", "just listed",
    "back on market", "back on the market", "days on market", "new on zillow",
    "listed today", "listed yesterday", "price dropped", "price drop",
    "price reduced", "price cut",
)


def _strip_listing_noise(text: str) -> str:
    for phrase in _LISTING_PHRASES:
        text = text.replace(phrase, " ")
    return text


def infer_tier(remarks: str | None, default: str = "LIGHT") -> tuple[str, str]:
    """Guess the condition tier from remarks.

    Returns (tier, reason). Deliberately returns the *cue* that decided it so a
    human can override with evidence rather than argue with a score.
    """
    text = _strip_listing_noise((remarks or "").lower())
    if not text.strip():
        return default, "no remarks; assumed LIGHT"
    for tier, cues in _TIER_CUES:
        for cue in cues:
            if cue in text:
                return tier, f'remarks say "{cue}"'
    return default, "no condition language; assumed LIGHT"


def tier_index(tier: str) -> int:
    try:
        return TIER_ORDER.index(tier)
    except ValueError:
        return TIER_ORDER.index("LIGHT")


@dataclass(frozen=True)
class ConditionModel:
    """One property, modelled. Every field is what the sheet shows."""

    sqft: int | None
    tier: str
    tier_reason: str
    arv_low: int
    arv_high: int
    rehab: int

    @property
    def arv(self) -> int:
        """Conservative single ARV: the low end of the size-adjusted band."""
        return self.arv_low


def model(
    band: tuple[float, float],
    sqft: int | None,
    remarks: str | None = None,
    tier: str | None = None,
) -> ConditionModel:
    """Build the condition model for one property.

    Pass `tier` when a human has established condition; otherwise it is
    inferred from remarks and the reason records that it was inferred.
    """
    if tier is None:
        tier, reason = infer_tier(remarks)
    else:
        reason = "set by operator"

    arv_low, arv_high = adjusted_arv(band, sqft)
    return ConditionModel(
        sqft=sqft,
        tier=tier,
        tier_reason=reason,
        arv_low=arv_low,
        arv_high=arv_high,
        rehab=rehab_cost(sqft, tier),
    )
