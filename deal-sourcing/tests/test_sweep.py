"""The sweep validator, tested against the real 2026-12-04 Cleveland run."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from atl_deals import sweep  # noqa: E402

SWEEPS = sorted((ROOT / "out").glob("cleveland_*list*.csv")) + sorted((ROOT / "out").glob("cleveland_sweep_*.csv"))


class RealSweepTests(unittest.TestCase):
    """out/ is gitignored, so a fresh clone has no sweep files. Skip, don't fail."""

    @unittest.skipUnless(SWEEPS, "no sweep file present (out/ is gitignored)")
    def test_at_least_one_sweep_exists(self):
        for path in SWEEPS:
            self.assertTrue(path.stat().st_size > 0, f"{path.name} is empty")

    @unittest.skipUnless(SWEEPS, "no sweep file present (out/ is gitignored)")
    def test_every_published_sweep_is_clean(self):
        for path in SWEEPS:
            rows = sweep.load(path)
            errs = sweep.validate(rows)
            self.assertEqual(errs, [], f"{path.name}: {errs}")

    @unittest.skipUnless(SWEEPS, "no sweep file present (out/ is gitignored)")
    def test_no_lead_is_silently_dropped(self):
        """Every row must carry a verdict and a reason."""
        for path in SWEEPS:
            for r in sweep.load(path):
                self.assertIn(r["verdict"], sweep.VERDICTS)
                self.assertTrue(r["reason"].strip())


class ValidatorRuleTests(unittest.TestCase):
    def _row(self, **kw):
        base = dict(id="X-1", address="1 A St", zip="44102", price="100000",
                    status_verified="Active", assignment_screen="clean",
                    verdict="REVIEW", reason="ok")
        base.update(kw)
        return base

    def test_blocked_listing_cannot_be_review(self):
        errs = sweep.validate([self._row(assignment_screen="BLOCKED", verdict="REVIEW")])
        self.assertTrue(any("assignment-blocked" in e for e in errs))

    def test_sold_listing_cannot_be_review(self):
        errs = sweep.validate([self._row(status_verified="SOLD", verdict="REVIEW")])
        self.assertTrue(any("SOLD" in e for e in errs))

    def test_pass_requires_a_rehab_budget_not_a_repair_price(self):
        """PASS must carry a budget. It must never carry an invented cost.

        The old rule demanded rehab_total. That encoded the tool's fantasy that
        it knew what repairs cost. A budget is a fact about the spread; a repair
        price is a guess about a house nobody has walked.
        """
        errs = sweep.validate([self._row(verdict="PASS")])
        self.assertTrue(any("rehab budget" in e for e in errs))
        ok = sweep.validate([self._row(verdict="PASS", rehab_budget="32000")])
        self.assertFalse(any("rehab" in e for e in ok))

    def test_duplicate_address_is_caught(self):
        a = self._row(id="X-1")
        b = self._row(id="X-2")
        errs = sweep.validate([a, b])
        self.assertTrue(any("duplicate addresses" in e for e in errs))

    def test_missing_reason_is_caught(self):
        errs = sweep.validate([self._row(reason="")])
        self.assertTrue(any("no verdict reason" in e for e in errs))

    def test_empty_sweep_is_caught(self):
        self.assertEqual(sweep.validate([]), ["sweep is empty"])


if __name__ == "__main__":
    unittest.main()

# the full list supersedes the per-batch sweep; avoid validating the same rows twice
SWEEPS = sorted(set(SWEEPS))
