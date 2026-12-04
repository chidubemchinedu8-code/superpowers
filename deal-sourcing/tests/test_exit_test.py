"""Exit-side tests: a deal with no buyer spread is not a deal.

These encode the two real losses. If someone loosens the threshold to make a
listing "pass", these tests break — which is the point.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from atl_deals import calibration  # noqa: E402
from atl_deals.exit_test import max_contract_for, test_exit  # noqa: E402


class ColumbusLossTests(unittest.TestCase):
    """The Hudson St deal: seller accepted, buyer had no discount."""

    def setUp(self):
        # ARV 219,100 | contract 110,000 | sold at 115,000 | repairs 30,000
        self.r = test_exit(
            arv=219_100, contract_price=110_000, repairs=30_000, assignment_price=115_000
        )

    def test_buyer_spread_is_thin_not_good(self):
        # Figures round to the nearest $100 by design; the point is the magnitude.
        self.assertAlmostEqual(self.r.buyer_spread, 1_800, delta=200)
        self.assertFalse(self.r.workable)

    def test_it_fails_on_the_buyer_test_only(self):
        """The seller said yes. The buyer said no. Acquisition was never the problem."""
        self.assertGreater(self.r.buyer_ceiling, 110_000)  # contract was cheap enough
        self.assertLess(self.r.buyer_spread, self.r.min_buyer_spread)

    def test_raising_your_fee_makes_it_worse(self):
        worse = test_exit(
            arv=219_100, contract_price=110_000, repairs=30_000, assignment_price=121_000
        )
        self.assertLess(worse.buyer_spread, self.r.buyer_spread)


class ClevelandLossTests(unittest.TestCase):
    """The Cleveland deal: good house, solid interiors, roof shingles only."""

    def setUp(self):
        self.r = test_exit(
            arv=157_000, contract_price=85_000, repairs=16_000, assignment_price=95_000
        )

    def test_negative_buyer_spread(self):
        self.assertLess(self.r.buyer_spread, 0)
        self.assertFalse(self.r.workable)

    def test_max_contract_is_far_below_what_was_paid(self):
        """The deal was only workable around $74k, not $85k."""
        ceiling_price = max_contract_for(157_000, 16_000)
        self.assertLess(ceiling_price, 85_000)
        self.assertGreater(ceiling_price, 70_000)

    def test_thin_fee_does_not_save_it(self):
        """Taking a $5.8k fee instead of $10k still leaves the buyer short."""
        thin = test_exit(
            arv=157_000, contract_price=85_000, repairs=16_000, assignment_price=90_800
        )
        self.assertFalse(thin.workable)


class WorkableDealTests(unittest.TestCase):
    def test_parkwood_at_45k_is_workable(self):
        r = test_exit(arv=99_600, contract_price=35_750, repairs=5_000, assignment_price=45_000)
        self.assertTrue(r.workable, r.reason)

    def test_unknown_repairs_should_not_pass(self):
        """With repairs at zero the test is optimistic — callers must know that."""
        r = test_exit(arv=157_000, contract_price=85_000, repairs=0, assignment_price=95_000)
        # Even with zero repairs this one is marginal, proving repairs drive it.
        self.assertLess(r.buyer_spread, 20_000)


class LossLogTests(unittest.TestCase):
    """The failure log must keep recording that deals die on the exit side."""

    def test_losses_are_recorded(self):
        losses = calibration.load_losses()
        self.assertGreaterEqual(len(losses), 2)

    def test_most_losses_are_exit_side(self):
        s = calibration.failure_summary(calibration.load_losses())
        self.assertGreaterEqual(s["died_on_exit"], 1)
        self.assertLessEqual(s["buyers_could_pay"], s["deals"] - 1)

    def test_assignment_terms_were_not_locked_before_sourcing(self):
        """The recurring process gap: terms confirmed too late to protect the deal."""
        s = calibration.failure_summary(calibration.load_losses())
        self.assertGreater(s["without_assignment_terms"], 0)


if __name__ == "__main__":
    unittest.main()
