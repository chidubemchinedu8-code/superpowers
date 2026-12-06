"""Calibration guard: the engine must keep matching the deals that actually closed.

These tests are the answer to "make it consistently repeatable". They fail the
moment the pricing model drifts away from the operator's real behavior.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from atl_deals import calibration  # noqa: E402


class CalibrationHarnessTests(unittest.TestCase):
    def setUp(self):
        self.results = calibration.run()

    def test_real_deals_load(self):
        self.assertGreaterEqual(len(self.results), 3)

    def test_every_real_deal_closed_at_or_below_mao(self):
        """The operator's actual purchase prices must clear the model's ceiling.

        If this fails, either the ARV factor is too tight or a recorded deal was
        genuinely overpaid. Both need a human answer, not a silent pass.
        """
        for r in self.results:
            self.assertTrue(
                r.closed_below_mao,
                f"{r.deal.deal_id} closed at {r.deal.contracted:,} "
                f"above MAO {r.mao:,}",
            )

    def test_65pct_anchor_never_opens_above_the_real_close(self):
        """The opening offer must leave room to negotiate up to the real price.

        An anchor at or above the price actually paid means the 'lowball' is not
        a lowball and there is nothing left to negotiate with.
        """
        for r in self.results:
            self.assertTrue(
                r.open_below_close,
                f"{r.deal.deal_id}: open {r.open_offer:,} >= closed "
                f"{r.deal.contracted:,} - anchor leaves no room",
            )

    def test_anchor_is_near_65pct_of_asking(self):
        for r in self.results:
            self.assertAlmostEqual(
                r.open_offer / r.deal.asking, 0.65, delta=0.01, msg=r.deal.deal_id
            )

    def test_deals_closed_well_below_asking(self):
        """Sanity: these are discount purchases, not retail buys."""
        for r in self.results:
            self.assertLess(r.deal.close_pct_of_asking, 0.95, r.deal.deal_id)

    def test_lift_needed_is_negotiable(self):
        """A 65% anchor must be reachable - average lift under 50%."""
        s = calibration.summary(self.results)
        self.assertLess(s["avg_lift_needed"], 0.50)


class AnchorDriftTests(unittest.TestCase):
    """Guard the specific bug this repo already had: anchor = MAO x 85%."""

    def test_mao_times_85_would_have_overshot(self):
        """Documents why `MAO x 85%` was replaced.

        On these real deals that formula opens at or above the asking price, so
        it cannot produce a lowball. It must never come back unexamined.
        """
        overshot = []
        for d in calibration.load_deals():
            mao = round(d.arv * 0.70 - 10_000, -2)
            old_anchor = mao * 0.85
            if old_anchor >= d.asking:
                overshot.append(d.deal_id)
        self.assertTrue(
            overshot,
            "MAO x 85% no longer exceeds asking on any deal - "
            "re-check whether the old formula should be reconsidered",
        )


if __name__ == "__main__":
    unittest.main()
