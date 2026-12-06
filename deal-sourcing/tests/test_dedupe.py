"""Tests for duplicate collapsing in atl_deals.dedupe."""

from atl_deals.dedupe import merge_rows, duplicate_groups, _norm

F = ["address", "zip", "ask", "sqft", "beds", "status", "status_evidence", "remarks"]


def row(**kw):
    base = {f: "" for f in F}
    base.update({"zip": "38108"})
    base.update(kw)
    return base


def test_norm_folds_punctuation_and_case():
    assert _norm("123-B Main  St.") == "123 b main st"
    assert _norm("123 B Main St") == _norm("123-b main st")


def test_duplicate_groups_counts_twice():
    rows = [row(address="1 A St"), row(address="1 A St"), row(address="2 B St")]
    assert duplicate_groups(rows) == {("1 a st", "38108"): 2}


def test_verified_row_beats_blank_row():
    rows = [
        row(address="9 C St", status="", ask="90000"),
        row(address="9 C St", status="active", ask="90000"),
    ]
    out = merge_rows(rows, F)
    assert len(out) == 1
    assert out[0]["status"] == "active"


def test_missing_field_filled_from_loser():
    rows = [
        row(address="9 C St", status="active", sqft=""),
        row(address="9 C St", status="", sqft="1200"),
    ]
    out = merge_rows(rows, F)
    assert out[0]["sqft"] == "1200"


def test_price_clash_is_recorded_not_averaged():
    rows = [
        row(address="9 C St", status="active", ask="75000"),
        row(address="9 C St", status="", ask="55000"),
    ]
    out = merge_rows(rows, F)
    assert out[0]["ask"] == "75000"
    assert "ASK conflict 75000 vs 55000" in out[0]["remarks"]


def test_identical_rows_merge_without_a_clash():
    rows = [
        row(address="9 C St", status="active", ask="50000", sqft="1000"),
        row(address="9 C St", status="", ask="50000", sqft="1000"),
    ]
    out = merge_rows(rows, F)
    assert out[0]["remarks"] == ""


def test_distinct_properties_are_kept():
    rows = [
        row(address="9 C St", status="active"),
        row(address="9 D St", status="active"),
        row(address="9 C St", zip="38109", status="active"),
    ]
    assert len(merge_rows(rows, F)) == 3


def test_pending_does_not_beat_active_price():
    # a verified active row keeps its own ask even if a dead duplicate differs
    rows = [
        row(address="9 C St", status="active", ask="88000"),
        row(address="9 C St", status="pending", ask="99000"),
    ]
    out = merge_rows(rows, F)
    assert out[0]["status"] == "active"
    assert out[0]["ask"] == "88000"
