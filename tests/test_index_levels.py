"""Public CPI APIs reject bad levels without treating missing observations as zero."""

import pandas as pd
import pytest

from tms29 import adjust, factors


@pytest.mark.parametrize("bad", [float("inf"), float("-inf"), 0.0, -1.0])
def test_invalid_input_level_names_its_month(bad):
    cpi = pd.Series({"2020-01": bad, "2020-02": 125.0})
    with pytest.raises(ValueError, match="2020-01"):
        factors(cpi, ["2020-01"], target="2020-02")


def test_adjust_rejects_infinite_target_not_infinite_money():
    cpi = pd.Series({"2020-01": 100.0, "2020-02": float("inf")})
    with pytest.raises(ValueError, match="2020-02"):
        adjust(pd.Series({"2020-01": 40.0}), cpi, target="2020-02")


def test_unused_infinite_level_is_still_invalid():
    cpi = pd.Series({"2020-01": 100.0, "2020-02": 125.0, "2020-03": float("inf")})
    with pytest.raises(ValueError, match="2020-03"):
        factors(cpi, ["2020-01"], target="2020-02")


def test_unused_nan_is_dropped():
    cpi = pd.Series({"2020-01": 100.0, "2020-02": float("nan"), "2020-03": 125.0})
    assert factors(cpi, ["2020-01"], target="2020-03").tolist() == [1.25]


@pytest.mark.parametrize(("source", "target"), [("2020-02", "2020-01"), ("2020-01", "2020-02")])
def test_requested_nan_level_is_a_missing_month(source, target):
    cpi = pd.Series({"2020-01": 100.0, "2020-02": float("nan")})
    with pytest.raises(ValueError, match="no value for: 2020-02"):
        factors(cpi, [source], target=target)
