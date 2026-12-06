"""Listing language must not be read as house condition."""

from atl_deals.condition import infer_tier


def test_brand_new_listing_is_not_a_new_roof():
    # This exact string once inferred TURNKEY and manufactured a TAKE.
    tier, reason = infer_tier("ACTIVE $28,900, 700sf, 2bd/1ba, listed 12/5/2026. Brand new listing.")
    assert tier != "TURNKEY", reason


def test_new_listing_is_not_turnkey():
    assert infer_tier("new listing at $25,000 on REMAX")[0] != "TURNKEY"


def test_price_drop_is_not_turnkey():
    assert infer_tier("$33,000 after a price drop")[0] != "TURNKEY"


def test_real_new_roof_still_reads_turnkey():
    assert infer_tier("brand new roof and new hvac")[0] == "TURNKEY"


def test_real_move_in_ready_still_reads_turnkey():
    assert infer_tier("renovated and move in ready")[0] == "TURNKEY"


def test_fire_damage_still_reads_distressed():
    assert infer_tier("fire damaged, needs full rehab")[0] in ("DISTRESSED", "SHELL")
