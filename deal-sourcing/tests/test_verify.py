"""Multi-source verification.

The case that motivated this module: 2139 Lyon Ave was marked GONE after a
Realtor.com-only sweep, while Zillow showed it for sale by owner at $22,000.
Realtor does not carry FSBO listings, so its silence proved nothing.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from atl_deals import verify  # noqa: E402


class VerdictTest(unittest.TestCase):
    def test_a_hit_confirms_with_a_url_and_a_date(self):
        c = verify.Check(address="2139 Lyon Ave", source="zillow", seen=True,
                         url="https://www.zillow.com/homedetails/x_zpid/",
                         ask=22000, dom=31, fsbo=True)
        v = verify.verdict([c])
        self.assertEqual(v["verdict"], verify.CONFIRMED)
        self.assertTrue(v["url"].startswith("https://"))
        self.assertTrue(v["date"])

    def test_absence_from_non_fsbo_sources_is_not_gone(self):
        # This is the 2139 Lyon bug, exactly.
        checks = [
            verify.Check("2139 Lyon Ave", "realtor", False),
            verify.Check("2139 Lyon Ave", "redfin", False),
            verify.Check("2139 Lyon Ave", "homes", False),
        ]
        v = verify.verdict(checks)
        self.assertEqual(v["verdict"], verify.UNVERIFIED)
        self.assertIn("for-sale-by-owner", v["reason"])

    def test_absence_including_an_fsbo_capable_source_is_gone(self):
        checks = [
            verify.Check("1 Dead End", "realtor", False),
            verify.Check("1 Dead End", "zillow", False),
        ]
        self.assertEqual(verify.verdict(checks)["verdict"], verify.GONE)

    def test_no_checks_is_unverified(self):
        self.assertEqual(verify.verdict([])["verdict"], verify.UNVERIFIED)

    def test_a_gone_deal_never_carries_a_url(self):
        v = verify.verdict([verify.Check("1 Dead End", "zillow", False)])
        self.assertEqual(v["url"], "")

    def test_hit_beats_misses_regardless_of_order(self):
        checks = [
            verify.Check("1550 Oakwood St", "realtor", False),
            verify.Check("1550 Oakwood St", "homes", True,
                         url="https://www.homes.com/property/x/", ask=49900),
        ]
        v = verify.verdict(checks)
        self.assertEqual(v["verdict"], verify.CONFIRMED)
        self.assertIn("homes", v["sources"])

    def test_correction_is_flagged_when_a_gone_row_is_found_alive(self):
        old = "NOT_FOUND_GONE"
        new = verify.verdict([verify.Check("2139 Lyon Ave", "zillow", True,
                                          url="https://z/", dom=31)])
        note = verify.recheck_verdict(old, new)
        self.assertIn("wrongly marked GONE", note)


class CoverageTest(unittest.TestCase):
    def test_only_zillow_and_fsbo_sites_can_clear_an_fsbo(self):
        self.assertTrue(verify.COVERAGE["zillow"]["fsbo"])
        self.assertFalse(verify.COVERAGE["realtor"]["fsbo"])
        self.assertFalse(verify.COVERAGE["homes"]["fsbo"])


if __name__ == "__main__":
    unittest.main()


class PartialCoverageTest(unittest.TestCase):
    """A miss only counts when the search was actually exhausted.

    Second instance of the same class of error: 2481 Peres Ave (verified live at
    87 DOM) was about to be declared "no longer for sale" because it did not
    appear in the first chunk of a 75-result Zillow page.
    """

    def test_miss_on_a_partial_page_is_not_evidence(self):
        c = verify.Check("2481 Peres Ave", "zillow", seen=False, complete=False)
        v = verify.verdict([c])
        self.assertEqual(v["verdict"], verify.UNVERIFIED)
        self.assertIn("partial page", v["reason"])

    def test_miss_on_an_exhausted_search_can_be_gone(self):
        c = verify.Check("1 Dead End", "zillow", seen=False, complete=True)
        self.assertEqual(verify.verdict([c])["verdict"], verify.GONE)

    def test_a_partial_miss_never_overrides_a_confirmed_hit(self):
        checks = [
            verify.Check("2481 Peres Ave", "realtor", seen=True,
                         url="https://www.realtor.com/x", dom=87),
            verify.Check("2481 Peres Ave", "zillow", seen=False, complete=False),
        ]
        self.assertEqual(verify.verdict(checks)["verdict"], verify.CONFIRMED)
