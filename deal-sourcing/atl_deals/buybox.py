"""Buy-box rules and underwriting.

`evaluate` returns one RuleResult per criterion so the Sheet can show exactly why
a property passed, needs review, or failed. Nothing is dropped silently.
"""

from __future__ import annotations

from typing import Sequence

from .core import CompResult, Listing, RuleResult, Underwriting

REPAIR_BY_AGE_NOTES = {
    "heavy": "heavy: roof/HVAC/kitchen/baths + systems",
    "moderate": "moderate: kitchen, baths, flooring, paint, some systems",
    "light": "light: paint, flooring, cosmetics",
}


def _condition(listing: Listing, distress_score: int) -> str:
    remarks = (listing.remarks or "").lower()
    heavy_markers = (
        "gutted", "shell", "fire damage", "foundation", "water damage",
        "handyman special", "needs tlc", "needs work", "investor special",
        "cash only", "as-is", "as is", "fixer", "rehab",
    )
    light_markers = ("original condition", "dated", "cosmetic", "sweat equity")
    if any(m in remarks for m in heavy_markers):
        return "heavy"
    if any(m in remarks for m in light_markers):
        return "light"
    if distress_score >= 35:
        return "moderate"
    if listing.year_built and listing.year_built < 1980:
        return "moderate"
    return "light"


def underwrite(
    listing: Listing, arv: int, distress_score: int, cfg: dict
) -> Underwriting:
    uw = cfg.get("underwriting", {})
    sqft = listing.sqft or 0
    condition = _condition(listing, distress_score)
    psf = float(uw.get("repair_psf", {}).get(condition, 35))
    repairs = int(round(sqft * psf, -2)) if sqft else 0
    fee = int(uw.get("wholesale_fee", 10_000))
    factor = float(uw.get("arv_factor", 0.70))
    max_offer = int(round(arv * factor - repairs - fee, -2))
    list_price = listing.list_price or 0
    spread = max_offer - list_price
    spread_pct = spread / list_price if list_price else 0.0
    min_pct = float(uw.get("min_spread_pct", 0.08))

    if spread_pct >= 0.15:
        grade = "A"
    elif spread_pct >= min_pct:
        grade = "B"
    elif spread_pct >= 0:
        grade = "C"
    else:
        grade = "D"

    notes = [
        f"condition: {condition} ({REPAIR_BY_AGE_NOTES[condition]})",
        f"repairs: {sqft:,} sqft × ${psf:,.0f}/sqft = ${repairs:,.0f}",
        f"MAO: {factor:.0%} × ${arv:,.0f} ARV − ${repairs:,.0f} repairs − ${fee:,.0f} fee",
    ]
    if not sqft:
        notes.append("sqft missing: repairs assumed $0, treat MAO as optimistic")

    return Underwriting(
        repairs=repairs,
        repair_psf=psf,
        condition=condition,
        max_offer=max_offer,
        spread=spread,
        spread_pct=spread_pct,
        grade=grade,
        notes=notes,
    )


def evaluate(listing: Listing, comps: CompResult, cfg: dict) -> list[RuleResult]:
    rules: list[RuleResult] = []
    arv = comps.arv
    beds = listing.beds
    ptype = listing.property_type
    allowed = set(cfg.get("allowed_types", ["SFR", "CONDO", "TOWNHOUSE"]))
    banned = set(cfg.get("banned_types", ["MANUFACTURED", "MODULAR", "MOBILE"]))

    # --- property type ---------------------------------------------------
    if ptype in banned:
        rules.append(RuleResult("property type", False, f"{ptype} is excluded outright"))
    elif ptype not in allowed:
        rules.append(
            RuleResult("property type", False, f"{ptype} not in allowed types {sorted(allowed)}")
        )
    else:
        rules.append(RuleResult("property type", True, f"{ptype} allowed"))

    # --- bedrooms -------------------------------------------------------
    min_beds = int(cfg.get("min_beds", 3))
    if beds is None:
        rules.append(RuleResult("bedrooms", False, "bed count missing", severity="review"))
        rules.append(RuleResult("2-bed overlay", True, "n/a (bed count unknown)"))
    elif beds <= 1:
        rules.append(RuleResult("bedrooms", False, f"{beds} bed: 1-bed never allowed"))
        rules.append(RuleResult("2-bed overlay", True, "n/a"))
    elif beds >= min_beds:
        rules.append(RuleResult("bedrooms", True, f"{beds} beds ≥ {min_beds}"))
        rules.append(RuleResult("2-bed overlay", True, "n/a"))
    else:  # exactly 2
        # A 2-bed is neither a pass nor a fail here: the overlay rules below
        # decide. Making this rule fail would mean no 2-bed could ever pass.
        rules.append(
            RuleResult("bedrooms", True, "2 beds: overlay criteria applied below")
        )
        min_arv = int(cfg.get("two_bed_min_arv", 85_000))
        min_sqft = int(cfg.get("two_bed_min_sqft", 900))
        min_comps = int(cfg.get("two_bed_min_comps_1mi", 3))

        if arv is None:
            rules.append(
                RuleResult("2-bed ARV floor", False, f"ARV unknown, needs ≥ ${min_arv:,}",
                           severity="review")
            )
        elif arv < min_arv:
            rules.append(
                RuleResult("2-bed ARV floor", False, f"ARV ${arv:,} < ${min_arv:,}")
            )
        else:
            rules.append(RuleResult("2-bed ARV floor", True, f"ARV ${arv:,} ≥ ${min_arv:,}"))

        sqft = listing.sqft or 0
        if sqft < min_sqft:
            rules.append(
                RuleResult("2-bed sqft floor", False, f"{sqft:,} sqft < {min_sqft:,}")
            )
        else:
            rules.append(
                RuleResult("2-bed sqft floor", True, f"{sqft:,} sqft ≥ {min_sqft:,}")
            )

        if comps.two_bed_comps_1mi >= min_comps:
            rules.append(
                RuleResult(
                    "2-bed comps within 1 mi",
                    True,
                    f"{comps.two_bed_comps_1mi} comps ≥ {min_comps}",
                )
            )
        else:
            rules.append(
                RuleResult(
                    "2-bed comps within 1 mi",
                    False,
                    f"{comps.two_bed_comps_1mi} comps < {min_comps}",
                )
            )

    # --- square footage --------------------------------------------------
    max_sqft = int(cfg.get("max_sqft", 4000))
    if listing.sqft is None:
        rules.append(RuleResult("max sqft", True, "sqft unknown, not excluded"))
    elif listing.sqft > max_sqft:
        rules.append(
            RuleResult("max sqft", False, f"{listing.sqft:,} sqft > {max_sqft:,}")
        )
    else:
        rules.append(RuleResult("max sqft", True, f"{listing.sqft:,} sqft ≤ {max_sqft:,}"))

    # --- ARV band --------------------------------------------------------
    min_arv_cfg = int(cfg.get("min_arv", 75_000))
    max_arv = int(cfg.get("max_arv", 500_000))
    if arv is None:
        rules.append(
            RuleResult("ARV band", False, "no ARV: no qualifying comps", severity="review")
        )
    elif arv < min_arv_cfg or arv > max_arv:
        rules.append(
            RuleResult(
                "ARV band",
                False,
                f"ARV ${arv:,} outside ${min_arv_cfg:,}–${max_arv:,}",
            )
        )
    else:
        rules.append(
            RuleResult("ARV band", True, f"ARV ${arv:,} within ${min_arv_cfg:,}–${max_arv:,}")
        )

    # --- year built ------------------------------------------------------
    min_year = int(cfg.get("min_year_built", 1950))
    if listing.year_built is None:
        rules.append(RuleResult("year built", False, "year built missing", severity="review"))
    elif listing.year_built < min_year:
        rules.append(
            RuleResult(
                "year built",
                False,
                f"built {listing.year_built} < {min_year}: case-by-case approval",
                severity="review",
            )
        )
    else:
        rules.append(
            RuleResult("year built", True, f"built {listing.year_built} ≥ {min_year}")
        )

    # --- condo/townhome direct comps ------------------------------------
    if ptype in set(cfg.get("complex_comps_types", ["CONDO", "TOWNHOUSE"])):
        building = (listing.flags.get("building") or "").strip()
        if not building:
            rules.append(
                RuleResult(
                    "in-complex comps",
                    False,
                    "building/complex name missing: cannot verify direct comps",
                    severity="review",
                )
            )
        elif comps.arv is None:
            rules.append(
                RuleResult(
                    "in-complex comps", False, "no direct comps inside complex",
                    severity="review",
                )
            )
        else:
            rules.append(
                RuleResult(
                    "in-complex comps",
                    True,
                    f"ARV from {len(comps.comps_used)} in-complex comps",
                )
            )

    # --- contactability --------------------------------------------------
    if cfg.get("require_contact", True):
        contact = listing.best_contact()
        if contact.reachable:
            rules.append(
                RuleResult("contactable", True, f"reachable: {contact.label()}")
            )
        else:
            rules.append(
                RuleResult(
                    "contactable",
                    False,
                    "no agent or seller phone/email in feed",
                    severity="review",
                )
            )

    # --- comp confidence -------------------------------------------------
    # An ARV from one sale is a guess wearing a number's clothes: that single
    # comp can be a gutted shell or a full gut renovation. Three is the floor
    # for a deal; two is a look; one is a phone call to the agent.
    if comps.confidence == "low":
        rules.append(
            RuleResult(
                "comp confidence",
                False,
                f"low confidence ({len(comps.comps_used)} comps)",
                severity="review",
            )
        )
    elif comps.confidence == "none":
        rules.append(
            RuleResult("comp confidence", False, "no comps", severity="review")
        )
    else:
        rules.append(
            RuleResult(
                "comp confidence",
                True,
                f"{comps.confidence} ({len(comps.comps_used)} comps)",
            )
        )

    return rules


def verdict(rules: Sequence[RuleResult]) -> str:
    fails = [r for r in rules if not r.passed and r.severity == "fail"]
    reviews = [r for r in rules if not r.passed and r.severity == "review"]
    if fails:
        return "fail"
    if reviews:
        return "review"
    return "pass"


def failing_reasons(rules: Sequence[RuleResult]) -> list[str]:
    return [f"{r.rule}: {r.detail}" for r in rules if not r.passed]
