"""Tests for the deal sourcing pipeline. Run: python3 -m unittest discover tests"""

from __future__ import annotations

import datetime as dt
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from atl_deals import buybox, compliance, comps as comps_mod, distress, ingest, reso, sheet  # noqa: E402
from atl_deals.core import (  # noqa: E402
    Contact,
    Listing,
    SoldComp,
    normalize_coord,
    normalize_phone,
    normalize_type,
)
from atl_deals.pipeline import load_config, run, score_deal  # noqa: E402
from atl_deals.sample import generate  # noqa: E402

CFG = load_config(ROOT / "config" / "buybox.atlanta.json")
TODAY = dt.date(2026, 12, 4)


def listing(**kw) -> Listing:
    base = dict(
        source="test",
        source_id="T1",
        address="123 Test St",
        city="Atlanta",
        zip="30310",
        lat=33.75,
        lon=-84.39,
        property_type="SFR",
        beds=3,
        baths=2,
        sqft=1500,
        lot_sqft=7000,
        year_built=1965,
        list_price=150_000,
        original_price=160_000,
        list_date=TODAY - dt.timedelta(days=45),
        dom=45,
        status="active",
        remarks="Needs work, sold as-is.",
        subdivision="Test Park",
        hoa=None,
        listing_agent=Contact("Agent A", "(404) 555-0111", "agent@example.com"),
    )
    base.update(kw)
    return Listing(**base)


def comp(days_ago=60, ppsf=200, sqft=1500, beds=3, ptype="SFR", lat=33.7505, lon=-84.39, building=""):
    return SoldComp(
        source_id="C1",
        address="1 Comp St",
        lat=lat,
        lon=lon,
        sold_price=int(ppsf * sqft),
        sold_date=TODAY - dt.timedelta(days=days_ago),
        sqft=sqft,
        beds=beds,
        baths=2,
        property_type=ptype,
        subdivision="Test Park",
        building=building,
    )


class NormalizationTests(unittest.TestCase):
    def test_property_type_aliases(self):
        self.assertEqual(normalize_type("Single Family Residence"), "SFR")
        self.assertEqual(normalize_type("Townhome"), "TOWNHOUSE")
        self.assertEqual(normalize_type("MULTI"), "MULTI")
        self.assertEqual(normalize_type("Mobile Home"), "MOBILE")

    def test_west_longitude_keeps_its_sign(self):
        self.assertEqual(normalize_coord("-84.3880"), -84.3880)
        # A feed that hands back a positive longitude has lost the sign.
        self.assertEqual(normalize_coord("84.3880", longitude=True), -84.3880)
        self.assertEqual(normalize_coord("33.7490"), 33.7490)

    def test_reso_fixture_comps_resolve_to_real_distances(self):
        # A sign flip on longitude would silently produce zero comps everywhere.
        fixture = ROOT / "data" / "reso_property.sample.json"
        if not fixture.exists():
            self.skipTest("run `python -m atl_deals sample` first")
        listings = reso.load_fixture(str(fixture))
        comps = ingest.read_comps((ROOT / "data" / "comps.sample.csv").read_text())
        hits = 0
        for subject in listings[:20]:
            res = comps_mod.estimate_arv(subject, comps, CFG["comps"], today=TODAY)
            if res.arv:
                hits += 1
        self.assertGreater(hits, 5)

    def test_phone_is_normalized(self):
        self.assertEqual(normalize_phone("404.555.0199"), "(404) 555-0199")
        self.assertEqual(normalize_phone("+1 404 555 0199"), "(404) 555-0199")
        self.assertEqual(normalize_phone("555-0199"), "")


class DistressTests(unittest.TestCase):
    def test_probate_and_as_is_stack(self):
        score, hits = distress.score_listing(
            listing(remarks="Probate sale, sold as-is, needs TLC", dom=10)
        )
        self.assertGreaterEqual(score, 60)
        self.assertTrue(any("probate" in h for h in hits))

    def test_turnkey_listing_scores_low(self):
        score, _ = distress.score_listing(
            listing(remarks="Fully renovated turnkey, like new", dom=3,
                    original_price=150_000)
        )
        self.assertLess(score, 15)

    def test_price_cut_and_dom_add_points(self):
        # Same house, same age; only the price cut and stale DOM differ.
        base, _ = distress.score_listing(listing(remarks="", dom=10))
        cut, _ = distress.score_listing(listing(remarks="", dom=130, list_price=120_000))
        self.assertGreaterEqual(cut - base, 25)

    def test_pre_1970_alone_does_not_make_a_deal_hot(self):
        score, _ = distress.score_listing(listing(remarks="", dom=0))
        self.assertLess(score, 15)


class CompTests(unittest.TestCase):
    def test_arv_uses_weighted_median_ppsf(self):
        subject = listing(sqft=1500)
        sold = [comp(ppsf=200, sqft=1500), comp(ppsf=210, sqft=1450), comp(ppsf=190, sqft=1600)]
        res = comps_mod.estimate_arv(subject, sold, CFG["comps"], today=TODAY)
        self.assertIsNotNone(res.arv)
        self.assertAlmostEqual(res.arv / 1500, 200, delta=6)
        self.assertEqual(len(res.comps_used), 3)

    def test_old_and_far_comps_are_excluded(self):
        subject = listing(sqft=1500)
        stale = comp(days_ago=800)
        far = comp(lat=34.5, lon=-84.0)
        res = comps_mod.estimate_arv(subject, [stale, far], CFG["comps"], today=TODAY)
        self.assertIsNone(res.arv)
        self.assertEqual(res.confidence, "none")

    def test_sqft_outlier_excluded(self):
        subject = listing(sqft=1500)
        big = comp(sqft=3000)
        res = comps_mod.estimate_arv(subject, [big], CFG["comps"], today=TODAY)
        self.assertIsNone(res.arv)

    def test_condo_requires_same_building(self):
        condo = listing(
            property_type="CONDO",
            sqft=1400,
            flags={"building": "Park Place Condominiums"},
        )
        in_building = comp(ptype="CONDO", sqft=1400, building="Park Place Condominiums")
        other_building = comp(
            ptype="CONDO", sqft=1400, building="Riverbend Villas", lat=33.7510
        )
        res = comps_mod.estimate_arv(
            condo, [in_building, other_building], CFG["comps"], today=TODAY
        )
        self.assertEqual(len(res.comps_used), 1)
        self.assertEqual(res.comps_used[0][0].building, "Park Place Condominiums")

    def test_confidence_scales_with_comp_count(self):
        subject = listing(sqft=1500)
        five = [comp(ppsf=200 + i, sqft=1500) for i in range(5)]
        res = comps_mod.estimate_arv(subject, five, CFG["comps"], today=TODAY)
        self.assertEqual(res.confidence, "high")


class BuyBoxTests(unittest.TestCase):
    def rules(self, subject, comps_used, cfg=CFG):
        res = comps_mod.estimate_arv(subject, comps_used, cfg["comps"], today=TODAY)
        return res, buybox.evaluate(subject, res, cfg)

    def test_three_bed_sfr_passes_when_arv_in_band(self):
        sold = [comp(ppsf=200, sqft=1500) for _ in range(5)]
        res, rules = self.rules(listing(), sold)
        self.assertEqual(buybox.verdict(rules), "pass", [str(r) for r in rules])

    def test_one_bed_never_allowed(self):
        subject = listing(beds=1, sqft=800)
        sold = [comp(ppsf=200, sqft=800, beds=1) for _ in range(5)]
        res, rules = self.rules(subject, sold)
        self.assertEqual(buybox.verdict(rules), "fail")
        self.assertTrue(any(r.rule == "bedrooms" and not r.passed for r in rules))

    def test_two_bed_comps_plus_good_arv_and_sqft_passes(self):
        subject = listing(beds=2, sqft=950)
        solid = [comp(ppsf=150, sqft=950, beds=2, lat=33.7502) for _ in range(3)]
        res, rules = self.rules(subject, solid)
        self.assertEqual(buybox.verdict(rules), "pass", [str(r) for r in rules])
        two_bed = {r.rule: r for r in rules}
        self.assertTrue(two_bed["2-bed ARV floor"].passed)
        self.assertTrue(two_bed["2-bed comps within 1 mi"].passed)

    def test_two_bed_with_thin_comps_does_not_pass(self):
        subject = listing(beds=2, sqft=950)
        # Far-away comps only: ARV exists but 2-bed comps inside 1 mi are few.
        near = [comp(ppsf=150, sqft=950, beds=2, lat=33.7502) for _ in range(2)]
        # ~2.7 mi away: inside the comps radius, outside the 1-mile 2-bed test.
        far = [comp(ppsf=150, sqft=950, beds=2, lat=33.7890) for _ in range(1)]
        res, rules = self.rules(subject, near + far)
        self.assertNotEqual(buybox.verdict(rules), "pass")

    def test_two_bed_fails_when_arv_under_85k(self):
        subject = listing(beds=2, sqft=950)
        cheap = [comp(ppsf=75, sqft=950, beds=2) for _ in range(4)]
        res, rules = self.rules(subject, cheap)
        self.assertEqual(buybox.verdict(rules), "fail")
        self.assertTrue(any(r.rule == "2-bed ARV floor" and not r.passed for r in rules))

    def test_manufactured_is_excluded_outright(self):
        subject = listing(property_type="MANUFACTURED")
        sold = [comp(ppsf=200) for _ in range(5)]
        res, rules = self.rules(subject, sold)
        self.assertEqual(buybox.verdict(rules), "fail")
        self.assertTrue(any(r.rule == "property type" and not r.passed for r in rules))

    def test_arv_outside_band_fails(self):
        subject = listing()
        expensive = [comp(ppsf=400, sqft=1500) for _ in range(5)]  # ARV 600k
        res, rules = self.rules(subject, expensive)
        self.assertEqual(buybox.verdict(rules), "fail")

    def test_pre_1950_goes_to_review_not_fail(self):
        subject = listing(year_built=1941)
        sold = [comp(ppsf=200) for _ in range(5)]
        res, rules = self.rules(subject, sold)
        self.assertEqual(buybox.verdict(rules), "review")

    def test_missing_contact_goes_to_review(self):
        subject = listing(listing_agent=Contact(), seller=Contact())
        sold = [comp(ppsf=200) for _ in range(5)]
        res, rules = self.rules(subject, sold)
        self.assertEqual(buybox.verdict(rules), "review")
        self.assertTrue(any(r.rule == "contactable" and not r.passed for r in rules))

    def test_every_rule_reports_a_reason(self):
        sold = [comp(ppsf=200) for _ in range(5)]
        _, rules = self.rules(listing(), sold)
        for rule in rules:
            self.assertTrue(rule.detail.strip(), rule.rule)


class CompFloorTests(unittest.TestCase):
    def test_single_comp_never_produces_a_deal(self):
        subject = listing(sqft=1500)
        one = [comp(ppsf=300, sqft=1500)]
        res = comps_mod.estimate_arv(subject, one, CFG["comps"], today=TODAY)
        rules = buybox.evaluate(subject, res, CFG)
        self.assertNotEqual(buybox.verdict(rules), "pass")
        self.assertTrue(any(r.rule == "comp confidence" and not r.passed for r in rules))


class DealStatusTests(unittest.TestCase):
    def test_meets_box_but_no_spread_is_review_not_deal(self):
        listings, comps = generate()
        L = ingest.read_listings(_as_csv(listings), source="seed")
        C = ingest.read_comps(_as_csv(comps))
        result = run(L, C, CFG, today=TODAY)
        for deal in result.passed:
            self.assertIsNotNone(deal.underwriting)
            self.assertNotEqual(deal.underwriting.grade, "D")
        self.assertTrue(any(d.underwriting and d.underwriting.grade == "D"
                            for d in result.review))


class UnderwritingTests(unittest.TestCase):
    def test_mao_has_no_repair_term(self):
        """Repairs are the operator's job. MAO must not silently model them."""
        subject = listing(sqft=1500, list_price=100_000, remarks="Needs work, as-is")
        uw = buybox.underwrite(subject, 300_000, 40, CFG)
        expected = 300_000 * 0.70 - 10_000
        self.assertAlmostEqual(uw.max_offer, round(expected, -2), delta=100)
        self.assertAlmostEqual(uw.spread, uw.max_offer - 100_000, delta=100)
        self.assertFalse(hasattr(uw, "repairs"))
        self.assertFalse(hasattr(uw, "repair_psf"))

    def test_open_offer_is_65pct_of_asking(self):
        subject = listing(list_price=100_000)
        uw = buybox.underwrite(subject, 300_000, 10, CFG)
        self.assertAlmostEqual(uw.offer_pct_of_asking, 0.65)
        self.assertEqual(uw.open_offer, 65_000)

    def test_open_offer_flags_when_above_mao(self):
        """If 65% of asking already exceeds MAO, the house is priced too high."""
        subject = listing(list_price=400_000)
        uw = buybox.underwrite(subject, 300_000, 10, CFG)
        self.assertGreater(uw.open_offer, uw.max_offer)
        self.assertEqual(uw.grade, "D")
        self.assertTrue(any("above MAO" in n for n in uw.notes))

    def test_grade_tracks_spread(self):
        deep = buybox.underwrite(listing(list_price=80_000), 300_000, 10, CFG)
        thin = buybox.underwrite(listing(list_price=300_000), 300_000, 10, CFG)
        self.assertIn(deep.grade, {"A", "B"})
        self.assertEqual(thin.grade, "D")


class FlexibleCompStandardTests(unittest.TestCase):
    """3 comps in a thin market, 5 where the neighbourhood is liquid."""

    def _sold_cluster(self, n, ppsf=200, sqft=1500):
        return [comp(ppsf=ppsf, sqft=sqft, lat=33.750 + i * 0.0005,
                     lon=-84.390) for i in range(n)]

    def test_thin_market_accepts_three_comps(self):
        subject = listing(sqft=1500, lat=33.750, lon=-84.390)
        thin = self._sold_cluster(3)
        res = comps_mod.estimate_arv(
            subject, thin, CFG["comps"], today=TODAY, liquidity=CFG["liquidity"]
        )
        self.assertEqual(res.confidence, "medium")
        self.assertIn("thin market", res.method)

    def test_liquid_market_demands_five_comps(self):
        subject = listing(sqft=1500, lat=33.750, lon=-84.390)
        liquid = self._sold_cluster(10)
        res = comps_mod.estimate_arv(
            subject, liquid, CFG["comps"], today=TODAY, liquidity=CFG["liquidity"]
        )
        self.assertEqual(res.confidence, "high")
        self.assertIn("liquid market", res.method)

    def test_same_three_comps_pass_thin_but_fail_liquid(self):
        """The heart of the rule.

        Three usable comps, in the price/sqft window, is enough where the market
        is thin. Put the identical three inside a deep market and they are no
        longer enough: nine sold comps in radius means five were findable.
        """
        subject = listing(sqft=1500, lat=33.750, lon=-84.390)
        usable = self._sold_cluster(3)
        # In radius and same type, but outside the sqft window: they prove market
        # depth without contributing to the ARV.
        padding = [
            comp(ppsf=200, sqft=3000, lat=33.7525 + i * 0.0002, lon=-84.390)
            for i in range(6)
        ]
        deep = usable + padding

        thin_cfg = dict(CFG["liquidity"], thin_markets=["atlanta"])
        liquid_cfg = dict(CFG["liquidity"], thin_markets=[])

        thin = comps_mod.estimate_arv(
            subject, deep, CFG["comps"], today=TODAY, liquidity=thin_cfg
        )
        liquid = comps_mod.estimate_arv(
            subject, deep, CFG["comps"], today=TODAY, liquidity=liquid_cfg
        )

        self.assertEqual(len(thin.comps_used), 3)
        self.assertEqual(len(liquid.comps_used), 3)  # same evidence both times
        self.assertEqual(thin.confidence, "medium")
        self.assertEqual(liquid.confidence, "low")
        self.assertIn("requires 3", thin.method)
        self.assertIn("requires 5", liquid.method)

        # And the block must actually reach the verdict.
        rules = buybox.evaluate(subject, liquid, CFG)
        self.assertTrue(any(r.rule == "comp confidence" and not r.passed for r in rules))


class ComplianceTests(unittest.TestCase):
    def test_dnc_blocks_deal(self):
        subject = listing()
        check = compliance.check(subject, {"4045550111"}, {})
        self.assertTrue(check.blocked)

    def test_opt_out_ledger_blocks_deal(self):
        subject = listing()
        check = compliance.check(subject, set(), {"4045550111": "opt_out"})
        self.assertTrue(check.blocked)

    def test_no_ledger_entry_is_cold_not_blocked(self):
        check = compliance.check(listing(), set(), {})
        self.assertFalse(check.blocked)
        self.assertEqual(check.consent, "cold")


class IngestTests(unittest.TestCase):
    def test_reso_style_headers(self):
        csv_text = (
            "ListingKey,UnparsedAddress,City,PostalCode,PropertySubType,BedroomsTotal,"
            "LivingArea,YearBuilt,ListPrice,StandardStatus,PublicRemarks,"
            "ListAgentDirectPhone,ListAgentEmail\n"
            "X1,1 Main St,Atlanta,30310,Single Family Residence,3,1500,1965,\"$150,000\","
            "Active,Needs work,404-555-0111,a@b.com\n"
        )
        rows = ingest.read_listings(csv_text)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].property_type, "SFR")
        self.assertEqual(rows[0].list_price, 150_000)
        self.assertEqual(rows[0].listing_agent.phone, "(404) 555-0111")

    def test_snake_case_headers_from_our_export(self):
        csv_text = (
            "listing_id,address,city,property_type,bedrooms,sqft,list_price,days_on_market\n"
            "A1,2 Main St,Atlanta,SFR,3,1500,\"$175,000\",12\n"
        )
        rows = ingest.read_listings(csv_text)
        self.assertEqual(rows[0].dom, 12)
        self.assertEqual(rows[0].sqft, 1500)

    def test_missing_required_columns_raises(self):
        with self.assertRaises(ValueError):
            ingest.read_listings("foo,bar\n1,2\n")


class ResoAdapterTests(unittest.TestCase):
    def test_fixture_maps_to_listings(self):
        fixture = ROOT / "data" / "reso_property.sample.json"
        if not fixture.exists():
            self.skipTest("run `python -m atl_deals sample` first")
        listings = reso.load_fixture(str(fixture))
        self.assertGreater(len(listings), 100)
        first = listings[0]
        self.assertTrue(first.address)
        self.assertEqual(first.property_type, first.property_type.upper())
        self.assertTrue(any(l.listing_agent.reachable for l in listings))


class DedupeTests(unittest.TestCase):
    def test_same_address_collapses_and_prefers_reachable_copy(self):
        from atl_deals.pipeline import dedupe

        blind = listing(listing_agent=Contact(), seller=Contact())
        reachable = listing(source="fsbo", source_id="F1")
        out = dedupe([blind, reachable])
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0].source_id, "F1")


class PipelineTests(unittest.TestCase):
    def test_end_to_end_on_seed_data(self):
        listings, comps = generate()
        L = ingest.read_listings(_as_csv(listings), source="seed")
        C = ingest.read_comps(_as_csv(comps))
        result = run(L, C, CFG, dnc_path=None, consent_path=None, today=TODAY)
        counts = result.counts()
        # FSBO copies of the same house collapse into the MLS record.
        self.assertEqual(counts["listings"] + counts["duplicates"], len(L))
        self.assertEqual(counts["duplicates"], 6)
        self.assertGreater(counts["review"], 0)
        self.assertGreater(counts["fail"], 0)

        # NO deal passes while repairs are unpriced. The end-buyer spread test
        # cannot run without the operator's repair number, so every would-be
        # pass is demoted to Review. This is the lesson from the two lost deals:
        # acquisition alone never made a deal sellable.
        self.assertEqual(counts["pass"], 0)
        blocked = [d for d in result.review
                   if any(r.rule == "buyer spread" and not r.passed for r in d.rules)]
        self.assertTrue(blocked, "expected review rows blocked on buyer spread")
        self.assertGreaterEqual(len(blocked), 10)

        # passing deals are sorted best-first
        scores = [d.score for d in result.passed]
        self.assertEqual(scores, sorted(scores, reverse=True))
        # rejected deals always state a reason
        for deal in result.rejected:
            self.assertTrue(deal.reasons)

    def test_sheet_tabs_are_square(self):
        listings, comps = generate()
        L = ingest.read_listings(_as_csv(listings), source="seed")
        C = ingest.read_comps(_as_csv(comps))
        result = run(L, C, CFG, today=TODAY)
        tabs = sheet.build_tabs(result, CFG)
        self.assertEqual(set(tabs), {"Deals", "Review", "Rejected", "Comps", "Buy Box", "Run Log"})
        for name, rows in tabs.items():
            widths = {len(r) for r in rows}
            self.assertEqual(len(widths), 1, f"{name} has ragged rows: {widths}")


def _as_csv(rows: list[dict]) -> str:
    import csv
    import io

    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()


if __name__ == "__main__":
    unittest.main()
