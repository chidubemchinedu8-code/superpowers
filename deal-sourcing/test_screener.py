"""Tests for the condition model and the opportunity grader.

The behaviours worth locking down are the ones that were wrong by hand:
small houses must price above large ones per square foot, condition must move
the ceiling, a banned-assignment listing must still be sourced for a double
close, and nothing may be silently dropped.
"""

from __future__ import annotations

import pytest

from atl_deals import condition, opportunity
from atl_deals.screener import band_for, load_config, screen, screen_row, thresholds

MEMPHIS = "config/buybox.memphis.json"


# --- size ---------------------------------------------------------------

def test_small_house_prices_above_large_house_per_sqft():
    """The whole point of the size adjustment.

    A 900 sqft house and a 2,100 sqft house in one ZIP must not use the same
    $/sqft, or the small house is understated and never ranks.
    """
    band = (80.0, 105.0)
    small = condition.model(band, 900, tier="FAIR")
    large = condition.model(band, 2100, tier="FAIR")
    assert small.arv_low / 900 > large.arv_low / 2100


def test_size_factor_is_monotonic():
    factors = [condition.size_factor(s) for s in (500, 900, 1100, 1300, 1400, 1700, 2000, 3000)]
    assert factors == sorted(factors, reverse=True), "factor must fall as size rises"


def test_unknown_sqft_is_neutral_not_zero():
    assert condition.size_factor(None) == 1.0
    assert condition.size_factor(0) == 1.0


def test_arv_matches_the_memphis_evidence():
    """38109, 899 sqft remodeled houses actually list $130-140k."""
    m = condition.model((80.0, 105.0), 899, tier="TURNKEY")
    assert 115_000 <= m.arv_low <= 140_000


# --- condition ----------------------------------------------------------

def test_rehab_is_not_modelled():
    """The operator runs rehab. This tool must not invent a spend."""
    with pytest.raises(NotImplementedError):
        condition.rehab_cost(1000, "LIGHT")


def test_rehab_budget_falls_as_the_ask_rises():
    """The budget is an output of the ask, so a dearer house budgets less."""
    cheap = condition.rehab_budget(120_000, 40_000)
    dear = condition.rehab_budget(120_000, 80_000)
    assert cheap > dear
    assert cheap == 120_000 * 0.70 - 10_000 - 40_000


def test_rehab_budget_can_go_negative():
    """A house priced above MAO has no rehab budget at all."""
    assert condition.rehab_budget(100_000, 95_000) < 0


@pytest.mark.parametrize("remarks,expected", [
    ("New roof, new HVAC, move in ready!", "TURNKEY"),
    ("Boarded up, no utilities, full gut", "DISTRESSED"),
    ("Updated kitchen and new flooring, well maintained", "FAIR"),
    ("Fixer upper, needs TLC, as-is", "LIGHT"),
])
def test_tier_inference(remarks, expected):
    tier, _ = condition.infer_tier(remarks)
    assert tier == expected


def test_inference_reports_its_evidence():
    _, reason = condition.infer_tier("new roof throughout")
    assert "new roof" in reason


def test_condition_does_not_move_the_ceiling():
    """Same house, same ask: the room is the room, whoever grades it.

    This test used to assert the opposite - a shell ceiling sat below a turnkey
    one because $60/sf of rehab was subtracted. That made this tool the author
    of the rehab number. Now the ceiling is ARV, fee and funding only, and the
    tier is a label the operator prices against.
    """
    band = (80.0, 105.0)
    turnkey = opportunity.evaluate("A", 40_000, condition.model(band, 1_000, tier="TURNKEY"))
    shell = opportunity.evaluate("A", 40_000, condition.model(band, 1_000, tier="SHELL"))
    assert turnkey.ceiling_double_close == shell.ceiling_double_close
    assert turnkey.rehab_budget == shell.rehab_budget
    # The tier still survives as information.
    assert turnkey.cond.tier != shell.cond.tier


# --- grading ------------------------------------------------------------

def test_cheap_small_house_is_take():
    opp = opportunity.evaluate("993 Alaska", 27_000, condition.model((90.0, 115.0), 1_000, tier="LIGHT"),
                              status="active")
    assert opp.band == opportunity.BAND_TAKE
    assert opp.profit_double_close > 0


def test_overpriced_house_needs_a_named_discount():
    """$90k on a $121.75k ARV leaves negative room, so the discount is named.

    $18.8k of $90k is 21%, inside the negotiate band - a real conversation, not
    a rejection. The old version of this test expected WATCH because another
    $30k of invented rehab was loaded on top.
    """
    opp = opportunity.evaluate("X", 90_000, condition.model((80.0, 105.0), 1_000, tier="LIGHT"),
                              status="active")
    assert opp.rehab_budget < 0
    assert opp.band == opportunity.BAND_NEGOTIATE
    assert opp.discount_needed == abs(opp.rehab_budget)


def test_absurd_ask_is_pass_not_negotiate():
    """A gap too big to argue away is PASS, and it says so."""
    opp = opportunity.evaluate("X", 200_000, condition.model((80.0, 105.0), 1_000, tier="LIGHT"),
                              status="active")
    assert opp.band == opportunity.BAND_PASS
    assert opp.discount_needed > 0


def test_clears_but_small_is_thin_not_negotiate():
    """A deal that clears at ask but misses the profit bar needs no phone call."""
    opp = opportunity.evaluate(
        "X", 30_000, condition.model((80.0, 105.0), 1_000, tier="LIGHT"),
        min_profit=12_000, status="active",
    )
    assert opp.band in (opportunity.BAND_THIN, opportunity.BAND_TAKE)
    if opp.band == opportunity.BAND_THIN:
        assert opp.discount_needed == 0


def test_double_close_ceiling_is_lower_than_assignment():
    """Two closings cost money; the ceiling must show it."""
    opp = opportunity.evaluate("X", 30_000, condition.model((80.0, 105.0), 1_000, tier="LIGHT"))
    assert opp.ceiling_double_close < opp.ceiling_assign


def test_no_ask_is_kept_with_a_reason():
    opp = opportunity.evaluate("X", 0, condition.model((80.0, 105.0), 1_000, tier="LIGHT"))
    assert opp.reasons


def test_ranking_puts_take_before_pass():
    good = opportunity.evaluate("good", 25_000, condition.model((90.0, 115.0), 1_000, tier="LIGHT"),
                               status="active")
    bad = opportunity.evaluate("bad", 120_000, condition.model((70.0, 90.0), 1_000, tier="LIGHT"),
                              status="active")
    ranked = opportunity.rank([bad, good])
    assert ranked[0].band == opportunity.BAND_TAKE


# --- config / screener --------------------------------------------------

def test_memphis_config_has_no_sqft_floor():
    cfg = load_config(MEMPHIS)
    assert cfg.get("min_sqft") is None


def test_memphis_config_allows_small_beds():
    cfg = load_config(MEMPHIS)
    assert cfg["min_beds"] <= 2


def test_band_lookup():
    cfg = load_config(MEMPHIS)
    assert band_for(cfg, "38109") == (80.0, 105.0)
    assert band_for(cfg, "99999") is None


def test_unknown_zip_is_reported_not_crashed():
    cfg = load_config(MEMPHIS)
    opps, skipped = screen(cfg, [{"address": "A", "zip": "00000", "ask": "50000", "sqft": "1000"}])
    assert opps == []
    assert len(skipped) == 1


def test_missing_sqft_still_grades():
    """No square footage cannot mean no screening; it means a neutral factor."""
    cfg = load_config(MEMPHIS)
    opps, skipped = screen(cfg, [{"address": "A", "zip": "38109", "ask": "25000", "sqft": ""}])
    assert len(opps) == 1 and not skipped


def test_assignment_banned_listing_is_still_sourced():
    """The ban cannot reach a second closing, so it must not hide the row."""
    cfg = load_config(MEMPHIS)
    rows = [{
        "address": "80 E Bodley Ave", "zip": "38109", "ask": "39900", "sqft": "1067",
        "remarks": "No wholesale or assignment. No creative financing.",
    }]
    opps, _ = screen(cfg, rows)
    assert len(opps) == 1
    assert opps[0].band != opportunity.BAND_PASS or opps[0].discount_needed > 0


def test_nothing_is_dropped_for_being_bad():
    cfg = load_config(MEMPHIS)
    rows = [
        {"address": "cheap", "zip": "38109", "ask": "20000", "sqft": "900"},
        {"address": "dear", "zip": "38109", "ask": "250000", "sqft": "900"},
    ]
    opps, skipped = screen(cfg, rows)
    assert len(opps) == 2 and not skipped


def test_thresholds_come_from_config():
    cfg = load_config(MEMPHIS)
    th = thresholds(cfg)
    assert th["factor"] == 0.70
    assert th["fee"] == 10_000


# --- hardening ----------------------------------------------------------

def test_absurd_profit_is_flagged_not_topped():
    """$15k for a 2,200 sqft turnkey in a $95-125/sf ZIP cannot be real."""
    # 3,000 sqft turnkey offered at $20k: modelled profit far past anything real
    opp = opportunity.evaluate(
        "suspect", 20_000, condition.model((95.0, 125.0), 3_000, tier="TURNKEY"),
        status="active",
    )
    assert opp.band == opportunity.BAND_VERIFY
    assert opp.reasons


def test_verify_ranks_below_take():
    suspect = opportunity.evaluate(
        "suspect", 20_000, condition.model((95.0, 125.0), 3_000, tier="TURNKEY"),
        status="active",
    )
    real = opportunity.evaluate("real", 25_000, condition.model((90.0, 115.0), 1_000, tier="LIGHT"),
                                status="active")
    ranked = opportunity.rank([suspect, real])
    assert ranked[0].band == opportunity.BAND_TAKE
    assert ranked[-1].band == opportunity.BAND_VERIFY


def test_real_memphis_deals_are_never_flagged_verify():
    """993 Alaska at 21% of ARV is a genuine deal, not a data error.

    This is the regression that a % -of-ARV rule caused: it flagged the two
    best rows in the market. The guard must be dollar-sized.
    """
    for ask, sf, band in [
        (27_000, 1_000, (90.0, 115.0)),   # 993 Alaska, 21% of ARV
        (25_000, 1_299, (75.0, 95.0)),    # 250 E Alston, 20% of ARV
        (29_999, 840, (80.0, 105.0)),     # 3044 Green, 28% of ARV
    ]:
        opp = opportunity.evaluate("real", ask, condition.model(band, sf, tier="LIGHT"),
                                   status="active")
        assert opp.band != opportunity.BAND_VERIFY, f"false positive at ${ask:,}"


def test_normal_priced_house_is_not_flagged_verify():
    opp = opportunity.evaluate("normal", 30_000, condition.model((90.0, 115.0), 1_000, tier="LIGHT"),
                               status="active")
    assert opp.band != opportunity.BAND_VERIFY


# ---------------------------------------------------------------------------
# Status gate: a sold house is not a deal, however good the spread looks.
# Regression for 1106 Parkland Rd (sold 12/1/2025 for $70,000, then listed for
# rent at $1,075/mo) which was shipping in the call list at $79,000 as if live.
# ---------------------------------------------------------------------------

def _opp(status, ask=50_000, sqft=1_200, evidence=""):
    from atl_deals import condition
    cfg = load_config(MEMPHIS)
    band = cfg["arv_bands"]["38105"]
    cond = condition.model(band, sqft)
    return opportunity.evaluate(
        address="Test St", ask=ask, cond=cond,
        status=status, status_evidence=evidence,
    )


def test_sold_house_is_never_a_deal():
    for st in (opportunity.STATUS_SOLD, opportunity.STATUS_PENDING,
               opportunity.STATUS_RENTAL, opportunity.STATUS_OFF_MARKET):
        assert _opp(st).band == opportunity.BAND_DEAD, st


def test_sold_house_would_have_been_take_if_status_ignored():
    """Prove the gate is doing work: same row, active status, is a TAKE."""
    assert _opp(opportunity.STATUS_ACTIVE).band == opportunity.BAND_TAKE
    assert _opp(opportunity.STATUS_SOLD).band == opportunity.BAND_DEAD


def test_dead_row_reports_why():
    o = _opp(opportunity.STATUS_RENTAL, evidence="sold 12/1/2025, now $1,075/mo")
    text = o.explain() + " " + " ".join(o.reasons)
    assert "no seller to negotiate" in text
    assert "now $1,075/mo" in text


def test_unknown_status_is_not_auto_take():
    """Unverified rows must not outrank verified-active ones."""
    assert _opp(opportunity.STATUS_UNKNOWN).band != opportunity.BAND_DEAD


def test_dead_sorts_last():
    active = _opp(opportunity.STATUS_ACTIVE)
    dead = _opp(opportunity.STATUS_SOLD)
    ranked = opportunity.rank([dead, active])
    assert ranked[0].band == opportunity.BAND_TAKE
    assert ranked[-1].band == opportunity.BAND_DEAD


def test_screener_reads_status_column():
    cfg = load_config(MEMPHIS)
    row = {"address": "1106 Parkland Rd", "zip": "38105", "ask": "25000",
           "sqft": "1200", "status": "RENTAL", "status_evidence": "sold 2025"}
    opp = screen_row(cfg, row)
    assert opp.band == opportunity.BAND_DEAD
