"""An unverified listing must never be presented as a callable deal."""

import json
from pathlib import Path

from atl_deals import screener, opportunity

CFG = json.loads(Path("config/buybox.memphis.json").read_text())


def _row(status, **kw):
    row = {
        "address": "1 Test St", "zip": "38109", "ask": "10000", "sqft": "960",
        "beds": "3", "status": status, "status_evidence": "test", "remarks": "",
    }
    row.update(kw)
    return row


def test_unknown_status_cannot_be_take_even_with_a_huge_spread():
    # $10,000 on a 960sqft house is the same shape as 1732 Farrington, a real
    # TAKE. Unverified, it must still not be callable.
    opps, _ = screener.screen(CFG, [_row("unknown")])
    assert opps[0].band == opportunity.BAND_VERIFY


def test_unknown_status_keeps_the_numbers_visible():
    opps, _ = screener.screen(CFG, [_row("unknown")])
    assert opps[0].profit_assign != 0
    assert any("never verified" in r for r in opps[0].reasons)


def test_active_with_same_numbers_is_take():
    opps, _ = screener.screen(CFG, [_row("active")])
    assert opps[0].band == opportunity.BAND_TAKE


def test_blank_status_is_treated_as_unverified():
    opps, _ = screener.screen(CFG, [_row("")])
    assert opps[0].band == opportunity.BAND_VERIFY
