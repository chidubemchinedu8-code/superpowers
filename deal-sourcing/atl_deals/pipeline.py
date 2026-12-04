"""Pipeline orchestration: listings in, ranked deals out.

The stages are deliberately separable so each is unit-testable and so a bad
feed can be swapped without touching the underwriting logic.
"""

from __future__ import annotations

import datetime as dt
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

from . import buybox, compliance, comps as comps_mod, distress
from .core import Deal, Listing, SoldComp


@dataclass
class RunResult:
    deals: list[Deal]
    listings_seen: int
    comps_seen: int
    run_at: dt.datetime
    config_path: str
    duplicates: int = 0

    @property
    def passed(self) -> list[Deal]:
        return [d for d in self.deals if d.status == "pass"]

    @property
    def review(self) -> list[Deal]:
        return [d for d in self.deals if d.status == "review"]

    @property
    def failed(self) -> list[Deal]:
        return [d for d in self.deals if d.status == "fail"]

    @property
    def rejected(self) -> list[Deal]:
        return self.failed

    def counts(self) -> dict[str, int]:
        return {
            "listings": self.listings_seen,
            "comps": self.comps_seen,
            "pass": len(self.passed),
            "review": len(self.review),
            "fail": len(self.failed),
            "duplicates": self.duplicates,
        }


def dedupe(listings: Iterable[Listing]) -> list[Listing]:
    """Collapse the same house arriving twice (MLS + FSBO feed + portal export).

    The survivor is the copy with a reachable contact, since a duplicate you
    cannot call is worth less than the one you can.
    """
    best: dict[tuple[str, str], Listing] = {}
    for item in listings:
        addr = " ".join((item.address or "").lower().split())
        key = (addr, (item.city or "").lower())
        current = best.get(key)
        if current is None or (
            not current.best_contact().reachable and item.best_contact().reachable
        ):
            best[key] = item
    return list(best.values())


def _exit_rules(listing: Listing, uw, cfg: dict) -> list:
    """Buyer-side rules. Unpriced repairs are a REVIEW, never a silent pass."""
    from .core import RuleResult

    repairs = getattr(uw, "repairs", None) if uw is not None else None
    if uw is None:
        return [RuleResult("buyer spread", False, "no underwriting", severity="review")]
    if not repairs:
        return [
            RuleResult(
                "buyer spread",
                False,
                "repairs not yet priced by operator: end-buyer spread unknown",
                severity="review",
            )
        ]
    et = exit_test.test_exit(
        arv=uw.max_offer / float((cfg.get("underwriting", {}).get("arv_factor", 0.70))),
        contract_price=uw.asking,
        repairs=repairs,
        cfg=cfg,
    )
    ok = et.workable
    detail = (
        f"buyer all-in ${et.buyer_all_in:,} vs ${et.buyer_ceiling:,} ceiling "
        f"= ${et.buyer_spread:,} spread"
    )
    if not ok:
        detail += f" ({et.reason})"
    return [RuleResult("buyer spread", ok, detail, severity="fail")]


def load_config(path: str | Path) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


GRADE_BONUS = {"A": 20.0, "B": 10.0, "C": 0.0, "D": -15.0, "": 0.0}


def score_deal(deal: Deal) -> float:
    """Rank score.

    Deals tab ordering is quality-first: the underwritten grade leads, then
    distress (will this seller actually talk?), then how much we trust the ARV.
    A hot lead you cannot make money on does not outrank a B-grade deal.
    """
    uw = deal.underwriting
    spread_component = 0.0
    if uw:
        spread_component = max(-20.0, min(30.0, uw.spread_pct * 100))
    grade_component = GRADE_BONUS.get(uw.grade if uw else "", 0.0)
    distress_component = deal.distress_score * 0.30
    conf = {"high": 15.0, "medium": 8.0, "low": 0.0, "none": -10.0}[deal.comps.confidence]
    score = grade_component + spread_component + distress_component + conf
    if deal.status == "review":
        score -= 8.0
    return round(score, 1)


def run(
    listings: Iterable[Listing],
    sold_comps: Sequence[SoldComp],
    cfg: dict,
    config_path: str = "",
    dnc_path: Path | None = None,
    consent_path: Path | None = None,
    today: dt.date | None = None,
) -> RunResult:
    today = today or dt.date.today()
    dnc = compliance.load_dnc(dnc_path)
    consent = compliance.load_consent(consent_path)
    deals: list[Deal] = []
    seen = 0
    raw = list(listings)
    unique = dedupe(raw)
    duplicates = len(raw) - len(unique)

    for listing in unique:
        if (listing.status or "").lower() in {"closed", "sold", "pending", "coming soon"}:
            continue
        seen += 1
        d_score, d_hits = distress.score_listing(listing)
        comp_result = comps_mod.estimate_arv(
            listing,
            sold_comps,
            cfg.get("comps", {}),
            today=today,
            liquidity=cfg.get("liquidity", {}),
        )
        rules = buybox.evaluate(listing, comp_result, cfg)
        status = buybox.verdict(rules)
        uw = None
        if comp_result.arv:
            uw = buybox.underwrite(listing, comp_result.arv, d_score, cfg)
            # Meets the box but no spread at a 70% MAO: that is a "look closer",
            # not a deal you can take to a buyer. Grade D never lands in Deals.
            if status == "pass" and uw.grade == "D":
                status = "review"

        # --- end-buyer side ------------------------------------------------
        # A deal that clears our box but leaves a funded buyer no spread is not
        # a deal. Repairs are the operator's number; until they exist we cannot
        # clear this gate, so a pass can never survive on acquisition alone.
        exit_rules = _exit_rules(listing, uw, cfg)
        rules = rules + exit_rules
        if status == "pass" and any(not r.passed for r in exit_rules):
            status = "review"

        check = compliance.check(listing, dnc, consent)
        if check.blocked:
            from .core import RuleResult

            rules = rules + [
                RuleResult("compliance", False, f"blocked: {check.block_reason}")
            ]
            status = "fail"

        dead = Deal(
            listing=listing,
            distress_score=d_score,
            distress_hits=d_hits,
            comps=comp_result,
            rules=rules,
            underwriting=uw,
            status=status,
            score=0.0,
            reasons=buybox.failing_reasons(rules),
        )
        dead.score = score_deal(dead)
        dead.listing.flags["compliance"] = check
        deals.append(dead)

    deals.sort(key=lambda d: (d.status != "pass", -d.score))
    result = RunResult(deals, seen, len(sold_comps), dt.datetime.now(), config_path)
    result.duplicates = duplicates
    return result
