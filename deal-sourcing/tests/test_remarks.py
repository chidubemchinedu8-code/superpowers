"""Assignment-block screening.

Uses the real MLS 5224461 remarks that were found live on Cleveland 1929 W 57th.
The operator's sourcing directive did not screen for this; the deal was
assignable on paper until the remarks were read.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from atl_deals import remarks  # noqa: E402

CLE_5224461 = (
    "Location does the heavy lifting here. This 3 bedroom, 1 bath, 1,513 sq ft "
    "two-story with partial basement is a total gut renovation opportunity "
    "priced to reflect exactly that. The interior is stripped to the studs "
    "mostly throughout. Every system - electrical, plumbing, HVAC - should be "
    "considered unknown and budgeted accordingly. The seller makes no "
    "representations regarding condition of any mechanicals, roof, or "
    "structural components. Direct buyers only. No assignments. No wholesale "
    "contracts. Proof of funds required with all offers. Earnest money due "
    "within 24 hours of accepted offer. Cash or hard money financing. Sold "
    "strictly as-is."
)


class AssignmentBlockTests(unittest.TestCase):
    def test_real_listing_is_blocked(self):
        blocked, hits = remarks.assignment_blocked(CLE_5224461)
        self.assertTrue(blocked)
        self.assertIn("no assignments", hits)

    def test_block_terms_are_the_ones_that_matter(self):
        _, hits = remarks.assignment_blocked(CLE_5224461)
        self.assertTrue(
            {"no assignments", "no wholesale contracts", "direct buyers only"} <= set(hits)
        )

    def test_ordinary_distressed_listing_is_not_blocked(self):
        text = "Investor special. Needs TLC, cash only, sold as-is. Bring offers."
        blocked, hits = remarks.assignment_blocked(text)
        self.assertFalse(blocked, hits)

    def test_companion_warnings_flag_hard_terms(self):
        warns = remarks.companion_warnings(CLE_5224461)
        self.assertIn("earnest money due within 24 hours", warns)
        self.assertIn("proof of funds required", warns)

    def test_24h_emd_is_a_warning_not_a_blocker(self):
        """A 24-hour EMD is survivable; it just removes time to secure a buyer."""
        blocked, _ = remarks.assignment_blocked(CLE_5224461)
        warns = remarks.companion_warnings(CLE_5224461)
        self.assertTrue(blocked)  # blocked by assignments, not by EMD
        self.assertIn("earnest money due within 24 hours", warns)


class DistressTriggerTests(unittest.TestCase):
    def test_financing_disqualifiers_rank_first(self):
        text = "Cash only. Needs TLC. Motivated seller."
        triggers = remarks.distress_triggers(text)
        self.assertEqual(triggers[0], "cash only")

    def test_negative_terms_are_returned_last(self):
        text = "Needs TLC but fully renovated kitchen."
        triggers = remarks.distress_triggers(text)
        self.assertIn("fully renovated", triggers)

    def test_reo_is_disqualified(self):
        blocked, hits = remarks.disqualify("Bank owned REO, sold as-is.")
        self.assertTrue(blocked)
        self.assertIn("reo", hits)

    def test_clean_listing_is_not_disqualified(self):
        blocked, hits = remarks.disqualify("Estate sale, needs updating, priced to sell.")
        self.assertFalse(blocked, hits)


if __name__ == "__main__":
    unittest.main()


class RealListingTapGapTests(unittest.TestCase):
    """Phrasings found live on 2026-12-04 that the original bank missed.

    7611 Marble Ave was published on the send list as assignment-clean. Two
    syndications disagree: one omits the restriction entirely, the other carries
    'NO ASSIGNMENTS! NO SELLER FINANCING!!'. The screen caught the wording, but
    the other half of these forms would have slipped through, so pin them down.
    """

    def test_marble_remarks_are_blocked(self):
        blocked, _ = remarks.assignment_blocked(
            "Seller will review all reasonable offers!! "
            "NO ASSIGNMENTS! NO SELLER FINANCING!!"
        )
        self.assertTrue(blocked)

    def test_11410_union_end_buyer_phrasing_is_blocked(self):
        # 11410 Union Ave rejects "and/or assigns"; this is the same restriction
        # written from the other side.
        for text in (
            "Wholesaler contracts will only be accepted if signed by the end Buyer",
            "Contract must be signed by the end buyer at closing",
            "The assignee must be the end buyer",
        ):
            with self.subTest(text=text):
                blocked, _ = remarks.assignment_blocked(text)
                self.assertTrue(blocked, text)

    def test_no_negotiation_phrasing_is_blocked_or_flagged(self):
        # "No low ball offers" is the companion tell that a seller also bans
        # assignment (STANDARDS section 12). Marble carried both.
        blocked, _ = remarks.assignment_blocked(
            "No wholesalers. No Seller financing. No low ball offers."
        )
        self.assertTrue(blocked)

    def test_a_clean_remark_is_not_blocked(self):
        blocked, hits = remarks.assignment_blocked(
            "Investor special. Sold as-is, where-is. Bring your contractor. "
            "Cash or hard money only. Easy to show."
        )
        self.assertFalse(blocked, hits)


class PortalPhrasingTest(unittest.TestCase):
    """The exact strings the public portals print, verbatim.

    These are copied from live Homes.com and Redfin descriptions on Memphis
    38108 listings. "No assignable offers" is the single most common phrasing on
    Homes.com and it slipped through the original lexicon as assignable.
    """

    HARD = [
        "No seller financing. No assignable offers.",
        "No wholesalers, no creative financing.",
        "No wholesalers, contract assignments, or seller financing.",
        "No sellers financing, no wholesalers, no creative financing",
        "Tenant occupied - please do not disturb the tenant. No wholesalers, contract assign",
        "No assignable offers",
    ]

    def test_homes_com_phrasing_is_a_hard_fail(self):
        for text in self.HARD:
            with self.subTest(text=text):
                blocked, hits = remarks.assignment_blocked(text)
                self.assertTrue(blocked, f"{text!r} should block assignment")

    def test_financing_ban_alone_does_not_block_assignment(self):
        # A cash buyer can still close and assign: severe, not fatal.
        blocked, _ = remarks.assignment_blocked("No creative finance offers.")
        self.assertFalse(blocked)

    def test_financing_ban_is_reported_as_a_restriction(self):
        found = remarks.screen_remarks("No creative finance offers.")["restrictions"]
        self.assertTrue(found)

    def test_owner_occupant_only_is_a_restriction(self):
        r = remarks.screen_remarks("Owner occupants only. Nice brick ranch, move in ready.")
        self.assertIn("owner occupants only", r["restrictions"])

    def test_overlapping_terms_are_not_double_counted(self):
        r = remarks.screen_remarks("No creative finance offers. Solid brick ranch, needs work.")
        self.assertEqual(len(r["restrictions"]), 1, r["restrictions"])

    def test_blank_description_is_unknown_not_clean(self):
        # A missing description is not a permission slip.
        for blank in ("", "   ", "N/A"):
            with self.subTest(blank=blank):
                self.assertIsNone(remarks.screen_remarks(blank)["assignable"])

    def test_a_real_description_with_no_ban_is_assignable(self):
        r = remarks.screen_remarks(
            "Solid brick ranch, needs cosmetics throughout, priced to sell fast."
        )
        self.assertTrue(r["assignable"])
        self.assertEqual(r["blockers"], [])

    def test_rehab_language_does_not_imply_assignment_ban(self):
        r = remarks.screen_remarks("Requires a medium rehab. Bring your vision and your contractor.")
        self.assertTrue(r["assignable"])
