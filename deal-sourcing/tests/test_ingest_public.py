"""Parser tests for captured public-portal pages.

Each case is a trap that was live in the first working version of the parser:

  * splitting the description on "$" cut the sentence that bans assignment,
    because the rent ("leased at $1,045") came before it -- a blocked deal
    reported as assignable;
  * a fixed read window stole the *next* tile's "Listed 2 days", inventing
    days-on-market for a listing that stated none;
  * "7,405 sq ft lot" was read as living area, which multiplies ARV by six.

These are the failures that produce a confident, wrong worklist, so they are
pinned here rather than left to review.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from atl_deals import ingest_public as ip  # noqa: E402
from atl_deals.remarks import screen_remarks  # noqa: E402

TILE = """$49,900
3 beds1 bath—sq ft
[{addr}, Memphis, TN 38108](https://www.redfin.com/TN/Memphis/x/home/{lid})
{extra}

ABOUT THIS HOME

38108, TN Homes for Sale

{blurb}
"""


def page(*tiles: str) -> str:
    return "\n".join(tiles)


def tile(addr: str, blurb: str, extra: str = "", lid: str = "1") -> str:
    return TILE.format(addr=addr, blurb=blurb, extra=extra, lid=lid)


class RedfinParseTest(unittest.TestCase):
    def test_splits_rent_does_not_truncate_the_assignment_ban(self):
        text = page(tile(
            "2372 Hubbard Ave",
            "Currently rented at $1,045 per month. Tenant occupied. "
            "No wholesalers, contract assignments, or seller financing.",
        ))
        li = ip.parse_redfin(text)[0]
        # The ban sits AFTER the dollar amount; it must survive.
        self.assertIn("no wholesalers", li.remarks.lower())
        self.assertFalse(screen_remarks(li.remarks)["assignable"])

    def test_dom_is_read_from_own_tile_only(self):
        text = page(
            tile("1550 Oakwood St", "Nice brick ranch, needs some TLC throughout.", lid="1"),
            tile("1444 Springdale St", "Medium rehab opportunity for an investor.",
                 extra="Built 1927 • Listed 2 days", lid="2"),
        )
        a, b = ip.parse_redfin(text)
        self.assertIsNone(a.dom, "first tile states no DOM and must not borrow one")
        self.assertEqual(b.dom, 2)

    def test_lot_size_is_not_living_area(self):
        text = page(tile("1550 Oakwood St", "Brick ranch, fenced yard, priced to sell.",
                         extra="7,405 sq ft lot • 2 parking spots • Built 1920"))
        self.assertEqual(ip.parse_redfin(text)[0].sqft, 0)

    def test_living_area_beats_lot_when_both_present(self):
        text = page("""$75,000
3 beds2 baths1,222 sq ft
[753 Lipford St, Memphis, TN 38108](https://www.redfin.com/TN/Memphis/x/home/9)
4,791 sq ft lot • Built 1955

ABOUT THIS HOME

38108, TN Homes for Sale

Solid rental, tenant in place, no assignable offers.
""")
        li = ip.parse_redfin(text)[0]
        self.assertEqual(li.sqft, 1222)
        self.assertFalse(screen_remarks(li.remarks)["assignable"])

    def test_never_emits_a_row_without_a_link(self):
        text = page(tile("1550 Oakwood St", "Brick ranch, great investment potential."))
        self.assertTrue(all(li.url.startswith("https://") for li in ip.parse_redfin(text)))

    def test_blank_description_stays_unknown(self):
        text = page(tile("1550 Oakwood St", ""))
        li = ip.parse_redfin(text)[0]
        self.assertIsNone(screen_remarks(li.remarks)["assignable"])


class MergeTest(unittest.TestCase):
    def test_blocker_survives_merge_from_lower_precedence_source(self):
        rich = ip.Listing(address="2372 Hubbard Ave", zip="38108", ask=87500,
                          source="redfin", remarks="")
        annotated = ip.Listing(address="2372 Hubbard Ave", zip="38108", ask=87500,
                               source="homes", remarks="No assignable offers. No seller financing here.")
        merged, _ = ip.merge([rich, annotated])
        self.assertEqual(len(merged), 1)
        self.assertFalse(screen_remarks(merged[0].remarks)["assignable"])

    def test_merge_keys_ignore_street_suffix(self):
        a = ip.Listing(address="1550 Oakwood St", zip="38108", ask=1, source="redfin")
        b = ip.Listing(address="1550 Oakwood Street", zip="38108", ask=1, source="xome")
        self.assertEqual(a.key(), b.key())

    def test_merge_counts_are_reported(self):
        a = ip.Listing(address="1 A St", zip="38108", ask=1, source="redfin")
        b = ip.Listing(address="1 A St", zip="38108", ask=1, source="xome")
        _, stats = ip.merge([a, b])
        self.assertEqual(stats["in"], 2)
        self.assertEqual(stats["out"], 1)


class XomeParseTest(unittest.TestCase):
    def test_reads_the_tile_shape_xome_prints(self):
        text = """$49,900
FOR SALE
1550 OAKWOOD, Memphis, TN 38108
3Beds · 1Baths
Listing Courtesy of: Juan Brooks - Process Realty Services 901-729-6645
"""
        got = ip.parse_xome(text)
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0].ask, 49900)
        self.assertEqual(got[0].address, "1550 Oakwood")
        self.assertIn("Juan Brooks", got[0].agent)


if __name__ == "__main__":
    unittest.main()


class HomesComParseTest(unittest.TestCase):
    """Homes.com is the deepest public source and prints the ban verbatim."""

    PAIR = """$85,000

$15K PRICE DROP

1427 S Willett St, Memphis, TN 38106

  - 2 Beds
  - 2 Baths
  - 1,244 Sq Ft

Fully renovated 2 bedroom home in the South Parkway-Willett subdivision.

Jason Miller

eXp Realty, LLC

$88,500

831 Alice Ave, Memphis, TN 38106

  - 2 Beds
  - 1 Bath
  - 792 Sq Ft

Awesome investment property! Tenant occupied month to month at $1175/month. Seller has another property and will sell as a package. NO seller financing, no creative financing, no wholesalers.
"""

    def test_parses_facts_and_price_drop(self):
        li = ip.parse_homes(self.PAIR)[0]
        self.assertEqual(li.ask, 85000)
        self.assertEqual(li.sqft, 1244)
        self.assertEqual(li.beds, 2)
        self.assertTrue(any("drop" in n for n in li.notes))

    def test_ban_after_a_quoted_rent_is_caught(self):
        li = ip.parse_homes(self.PAIR)[1]
        # The rent comes first; the ban comes last. Both must survive.
        self.assertIn("1175", li.remarks)
        self.assertFalse(screen_remarks(li.remarks)["assignable"])

    def test_land_tile_is_flagged_and_gets_no_living_area(self):
        text = """$6,000

356 Cambridge Ave, Memphis, TN 38106

  - Land
  - 4,356 Sq Ft

Lot ready to be developed. Just drive by.
"""
        li = ip.parse_homes(text)[0]
        self.assertEqual(li.sqft, 0, "parcel size must never become living area")
        self.assertTrue(any("NON_SFR" in n for n in li.notes))

    def test_empty_page_yields_nothing_rather_than_junk(self):
        self.assertEqual(ip.parse_homes("No homes matched your search."), [])


class ParserDispatchTest(unittest.TestCase):
    def test_unknown_prefix_is_an_error_not_a_silent_zero(self):
        with self.assertRaises(ValueError):
            ip.parse_capture("data/raw/movoto_38108_2026-12-04.txt")


class ZillowParseTest(unittest.TestCase):
    """Zillow is the only source that flags for-sale-by-owner.

    That flag is not cosmetic: with no listing broker there is no broker-written
    "no assignable offers" in the remarks, so the FSBO pool is where an
    assignment is most likely to survive. It is also the channel that Realtor
    and Homes.com cannot see at all.
    """

    LIVE = """- [$22,000](https://www.zillow.com/homedetails/2139-Lyon-Ave-Memphis-TN-38108/42157412_zpid/)



  - **2** bds
  - **1** ba
  - **817** sqft

For sale by owner
[2139 Lyon Ave, Memphis, TN 38108](https://www.zillow.com/homedetails/2139-Lyon-Ave-Memphis-TN-38108/42157412_zpid/)

More

31 days on Zillow
"""

    def test_reads_fsbo_flag_dom_and_link(self):
        li = ip.parse_zillow(self.LIVE)[0]
        self.assertTrue(li.fsbo)
        self.assertEqual(li.dom, 31)
        self.assertEqual(li.ask, 22000)
        self.assertEqual(li.sqft, 817)
        self.assertIn("2139", li.url)

    def test_fsbo_listing_is_not_assignable_to_be_assumed_blocked(self):
        # No remarks text at all: the screen must say unknown, not "clean".
        li = ip.parse_zillow(self.LIVE)[0]
        self.assertIsNone(screen_remarks(li.remarks)["assignable"])

    def test_price_cut_is_captured_with_its_date(self):
        text = """- [$58,000](https://www.zillow.com/homedetails/x_zpid/)



  - **2** bds
  - **1** ba
  - **912** sqft

House for sale
[1456 N Hollywood St, Memphis, TN 38108](https://www.zillow.com/homedetails/x_zpid/)

More

Price cut: $2,000 (11/17)
"""
        li = ip.parse_zillow(text)[0]
        self.assertEqual(li.price_cut, "$2,000 on 11/17")
        self.assertFalse(li.fsbo)

    def test_land_listing_is_flagged_and_gets_no_living_area(self):
        text = """- [$9,000](https://www.zillow.com/homedetails/y_zpid/)



  - **0** bds
  - **0** ba
  - **4,356** sqft

Lot / Land for sale
[120 Dover St, Memphis, TN 38108](https://www.zillow.com/homedetails/y_zpid/)
"""
        li = ip.parse_zillow(text)[0]
        self.assertEqual(li.sqft, 0)
        self.assertTrue(any("NON_SFR" in n for n in li.notes))


class MultiSourceMergeTest(unittest.TestCase):
    def test_listings_for_records_every_site_that_carried_it(self):
        a = ip.Listing(address="1550 Oakwood St", zip="38108", ask=49900, source="redfin")
        b = ip.Listing(address="1550 Oakwood St", zip="38108", ask=49900, source="zillow")
        merged, _ = ip.merge([a, b])
        self.assertEqual(merged[0].listings_for, "zillow|redfin")
