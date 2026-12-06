import pytest

from atl_deals import condition as C
from atl_deals import opportunity as O

def test_gut_rehabs_are_never_graded_turnkey():
    """A gut rehab must never fall out as the cheapest, most profitable TAKE.

    1732 Farrington St was the top line on the sheet at +$53,838 because the
    tier was inferred from remarks that never mentioned the gut. Any listing
    whose text says the interior is gutted has to price in the rebuild.
    """
    band = (80, 105)
    turnkey = C.model(band, 969, "Sold as-is", "TURNKEY")
    gutted = C.model(band, 969, "Full gut rehab, interior completely gutted", None)

    assert gutted.tier != "TURNKEY"
    assert gutted.rehab > 4 * turnkey.rehab

    take = O.evaluate(address="x", ask=10000, cond=turnkey, status="active")
    fixed = O.evaluate(address="x", ask=10000, cond=gutted, status="active")
    assert take.profit_double_close > fixed.profit_double_close


def test_explicit_tier_column_overrides_inferred_text():
    """An operator-set tier must win over whatever the remarks suggest."""
    band = (80, 105)
    inferred = C.model(band, 969, "Completely gutted, needs everything", None)
    explicit = C.model(band, 969, "Completely gutted, needs everything", "TURNKEY")
    assert inferred.tier != explicit.tier, "explicit tier was ignored"
