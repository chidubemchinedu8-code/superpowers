import pytest

from atl_deals import condition as C
from atl_deals import opportunity as O

def test_condition_does_not_change_the_budget():
    """Two houses at the same ask have the same room. Only the tier differs.

    This used to be the opposite test: a gut rehab was priced at 3x the rehab
    of a turnkey house so it could not rank as the top TAKE. That was this
    tool doing the operator's job badly. A gutted house and a turnkey house
    at the same ask now both show the same rehab budget; what the tier tells
    you is how much of that budget the work will actually eat.
    """
    band = (80, 105)
    turnkey = C.model(band, 969, "Sold as-is", "TURNKEY", ask=10_000)
    gutted = C.model(band, 969, "Full gut rehab, interior completely gutted", None, ask=10_000)

    assert gutted.tier != "TURNKEY"
    assert gutted.rehab_budget == turnkey.rehab_budget

    a = O.evaluate(address="x", ask=10_000, cond=turnkey, status="active")
    b = O.evaluate(address="x", ask=10_000, cond=gutted, status="active")
    assert a.rehab_budget == b.rehab_budget


def test_rehab_budget_is_the_ceiling_minus_the_ask():
    band = (80, 105)
    m = C.model(band, 969, ask=40_000)
    o = O.evaluate(address="x", ask=40_000, cond=m, status="active")
    assert o.rehab_budget == o.ceiling_assign - 40_000


def test_explicit_tier_column_overrides_inferred_text():
    """An operator-set tier must win over whatever the remarks suggest."""
    band = (80, 105)
    inferred = C.model(band, 969, "Completely gutted, needs everything", None)
    explicit = C.model(band, 969, "Completely gutted, needs everything", "TURNKEY")
    assert inferred.tier != explicit.tier, "explicit tier was ignored"
