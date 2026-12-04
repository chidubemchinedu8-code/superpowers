"""Calibration harness: score the engine against deals that actually happened.

Every model drifts. The only defence is a fixed set of deals whose real asking
price and real contract price you know, scored the same way every run. If the
engine's anchor would have missed a deal you actually won, that is a finding,
not a rounding error.

Run:
    python3 -m atl_deals calibrate
    python3 -m unittest tests.test_calibration
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PATH = ROOT / "data" / "calibration" / "deals_actual.csv"


@dataclass
class CalibrationDeal:
    deal_id: str
    market: str
    address: str
    asking: int
    contracted: int
    arv: int
    comp_count: int
    comp_standard: str
    closed: str = "UNKNOWN"
    assignment_fee: int | None = None
    notes: str = ""

    @property
    def discount_to_asking(self) -> float:
        """How far below asking the deal actually closed."""
        return (self.asking - self.contracted) / self.asking if self.asking else 0.0

    @property
    def close_pct_of_asking(self) -> float:
        return self.contracted / self.asking if self.asking else 0.0


@dataclass
class CalibrationResult:
    deal: CalibrationDeal
    mao: int
    open_offer: int
    closed_below_mao: bool
    open_below_close: bool
    headroom: int
    note: str = ""

    @property
    def open_to_close_lift(self) -> float:
        """How much negotiating room the anchor left before reaching the real price."""
        if not self.open_offer:
            return 0.0
        return (self.deal.contracted - self.open_offer) / self.open_offer


@dataclass
class LossRecord:
    deal_id: str
    market: str
    arv: int
    asking: int
    contract: int
    assignment: int
    repairs: int
    buyer_spread_actual: int
    lost_reason: str
    lost_stage: str
    seller_would_accept: str
    buyer_could_pay: str
    assignment_terms_confirmed: str
    emd_secured: str


def load_losses(path: Path | None = None) -> list[LossRecord]:
    """Load deals that died. These are the most informative records we have."""
    path = path or (ROOT / "data" / "calibration" / "losses.csv")
    if not path.exists():
        return []
    out: list[LossRecord] = []
    with open(path, encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            out.append(
                LossRecord(
                    deal_id=row["deal_id"].strip(),
                    market=row["market"].strip(),
                    arv=_int(row.get("arv_at_analysis")) or 0,
                    asking=_int(row.get("asking_price")) or 0,
                    contract=_int(row.get("contract_price")) or 0,
                    assignment=_int(row.get("intended_assignment")) or 0,
                    repairs=_int(row.get("repairs_estimate")) or 0,
                    buyer_spread_actual=_int(row.get("buyer_spread_actual")) or 0,
                    lost_reason=(row.get("lost_reason") or "").strip(),
                    lost_stage=(row.get("lost_stage") or "").strip(),
                    seller_would_accept=(row.get("seller_would_accept") or "").strip(),
                    buyer_could_pay=(row.get("buyer_could_pay") or "").strip(),
                    assignment_terms_confirmed=(row.get("assignment_terms_confirmed") or "").strip(),
                    emd_secured=(row.get("emd_secured") or "").strip(),
                )
            )
    return out


def failure_summary(losses: list[LossRecord]) -> dict:
    """Where do deals actually die? Answer with counts, not opinions."""
    n = len(losses)
    if not n:
        return {"deals": 0}
    return {
        "deals": n,
        "died_on_exit": sum(1 for x in losses if x.lost_stage == "exit"),
        "sellers_would_accept": sum(1 for x in losses if x.seller_would_accept == "YES"),
        "buyers_could_pay": sum(1 for x in losses if x.buyer_could_pay == "YES"),
        "with_negative_buyer_spread": sum(1 for x in losses if x.buyer_spread_actual < 0),
        "without_assignment_terms": sum(
            1 for x in losses if x.assignment_terms_confirmed != "YES"
        ),
        "without_emd": sum(1 for x in losses if x.emd_secured != "YES"),
    }


def deal_quality(asking: int, contract: int) -> dict:
    """Was the seller's discount real, or just below list?

    A wholesaler's margin is the gap between what the end buyer will pay and what
    the seller accepted. That gap exists because the seller took a real
    discount to market. Buying 4% under list creates no gap for anyone.
    """
    pct = contract / asking if asking else 0.0
    if pct <= 0.75:
        band, note = "deep", "real discount; room to price a fee"
    elif pct <= 0.85:
        band, note = "workable", "moderate discount"
    elif pct <= 0.92:
        band, note = "thin", "small discount; fee has to come out of the buyer's margin"
    else:
        band, note = "none", "essentially at list; not a wholesale deal"
    return {
        "pct_of_asking": pct,
        "discount": asking - contract,
        "band": band,
        "note": note,
    }


def _int(value: str | None) -> int | None:
    if value is None:
        return None
    cleaned = value.strip().replace(",", "").replace("$", "")
    if not cleaned:
        return None
    return int(float(cleaned))


def load_deals(path: Path | None = None) -> list[CalibrationDeal]:
    path = path or DEFAULT_PATH
    deals: list[CalibrationDeal] = []
    with open(path, encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            arv = _int(row.get("arv_at_analysis"))
            if not arv:
                continue  # cannot calibrate an ARV we never had
            deals.append(
                CalibrationDeal(
                    deal_id=row["deal_id"].strip(),
                    market=row["market"].strip(),
                    address=row["address"].strip(),
                    asking=_int(row.get("asking_price")) or 0,
                    contracted=_int(row.get("contracted_price")) or 0,
                    arv=arv,
                    comp_count=_int(row.get("comp_count_used")) or 0,
                    comp_standard=(row.get("comp_standard") or "").strip(),
                    closed=(row.get("closed") or "UNKNOWN").strip(),
                    assignment_fee=_int(row.get("assignment_fee")),
                    notes=(row.get("notes") or "").strip(),
                )
            )
    return deals


def score(
    deal: CalibrationDeal,
    arv_factor: float = 0.70,
    fee: int = 10_000,
    open_pct: float = 0.65,
    with_actual_repairs: int = 0,
) -> CalibrationResult:
    """Score one historical deal under the current engine rules.

    `with_actual_repairs` lets you replay the deal with the repair number you
    actually spent, once you know it. Default 0 = the engine's screening view,
    which deliberately carries no repair assumption.
    """
    mao = int(round(deal.arv * arv_factor - with_actual_repairs - fee, -2))
    open_offer = int(round(deal.asking * open_pct, -2))
    headroom = mao - deal.contracted

    note = ""
    if deal.comp_count and deal.comp_count < 3:
        note = "underwritable? NO: fewer than 3 comps"
    elif deal.contracted > mao:
        note = "OVERPAID vs this model"
    elif open_offer >= deal.contracted:
        note = "anchor already at/above the price you closed at (no room left)"
    else:
        note = f"anchor left {((deal.contracted - open_offer) / open_offer):.0%} to negotiate"

    return CalibrationResult(
        deal=deal,
        mao=mao,
        open_offer=open_offer,
        closed_below_mao=deal.contracted <= mao,
        open_below_close=open_offer < deal.contracted,
        headroom=headroom,
        note=note,
    )


def run(
    path: Path | None = None,
    arv_factor: float = 0.70,
    fee: int = 10_000,
    open_pct: float = 0.65,
) -> list[CalibrationResult]:
    return [
        score(d, arv_factor=arv_factor, fee=fee, open_pct=open_pct)
        for d in load_deals(path)
    ]


def summary(results: list[CalibrationResult]) -> dict:
    n = len(results)
    if not n:
        return {"deals": 0}
    return {
        "deals": n,
        "closed_below_mao": sum(1 for r in results if r.closed_below_mao),
        "anchor_below_close": sum(1 for r in results if r.open_below_close),
        "avg_lift_needed": sum(r.open_to_close_lift for r in results) / n,
        "avg_close_pct_of_asking": sum(r.deal.close_pct_of_asking for r in results) / n,
    }


def format_table(results: list[CalibrationResult]) -> str:
    lines = [
        f"{'deal':10} {'ask':>9} {'closed':>9} {'close/ask':>10} "
        f"{'MAO':>9} {'open65':>9} {'lift':>7} {'verdict':>9}",
        "-" * 84,
    ]
    for r in results:
        verdict = "OK" if r.closed_below_mao else "OVERPAID"
        lines.append(
            f"{r.deal.deal_id:10} {r.deal.asking:>9,} {r.deal.contracted:>9,} "
            f"{r.deal.close_pct_of_asking:>9.1%} {r.mao:>9,} {r.open_offer:>9,} "
            f"{r.open_to_close_lift:>6.0%} {verdict:>9}"
        )
    s = summary(results)
    lines += [
        "-" * 84,
        f"{s['deals']} deals | {s['closed_below_mao']} closed at/below MAO | "
        f"anchor below real close in {s['anchor_below_close']}/{s['deals']} | "
        f"avg lift needed {s['avg_lift_needed']:.0%} | "
        f"avg close {s['avg_close_pct_of_asking']:.0%} of asking",
    ]
    for r in results:
        if r.deal.comp_count < 3:
            lines.append(f"  ! {r.deal.deal_id}: {r.note}")
    return "\n".join(lines)
