import pandas as pd
import pytest

import tms29


def test_official_transition(tufe):
    # TCMB EVDS TP.TUKFIY2025.GENEL, retrieved 2026-12-16.
    new = pd.Series({"2025-11": 109.415936, "2025-12": 110.386963, "2026-01": 115.73, "2026-02": 119.16})
    linked = tms29.chain(tufe, new, overlap="2025-12")
    # https://veriportali.tuik.gov.tr/tr/press/58287
    rates = 100 * (tms29.factors(linked, ["2025-02", "2026-01"], target="2026-02") - 1)
    assert rates.round(2).tolist() == [31.53, 2.96]
    assert linked.loc["2025-12"] == tufe.loc["2025-12"]


def test_link_reproduces_january_2026(tufe):
    # Controlled change of scale using the real monthly fixture. Not a second official series.
    old = tufe.loc[:"2025-12"]
    new = tufe.loc["2025-11":] / tufe.loc["2025-01":"2025-12"].mean() * 100
    linked = tms29.chain(old[::-1], new, overlap="2025-12")
    expected = tufe.copy()
    expected.index = pd.PeriodIndex(expected.index, freq="M")
    pd.testing.assert_series_equal(linked, expected, check_names=False)
    rates = 100 * (tms29.factors(linked, ["2025-01", "2025-12"], target="2026-01") - 1)
    # https://veriportali.tuik.gov.tr/tr/press/58293
    assert rates.round(2).tolist() == [30.65, 4.84]


def test_chain_preserves_history_and_uses_new_growth():
    old = pd.Series({"2024-11": 190, "2024-12": 200})
    new = pd.Series({"2024-12": 100, "2025-01": 105})
    linked = tms29.chain(old, new, overlap="2024-12")
    assert linked.tolist() == [190, 200, 210]
    assert new.tolist() == [100, 105]
    assert str(linked.index[-1]) == "2025-01"


def test_chain_rejects_unreliable_links():
    old = pd.Series({"2024-11": 190, "2024-12": 200})
    with pytest.raises(ValueError, match="overlap"):
        tms29.chain(old, pd.Series({"2025-01": 105}), overlap="2024-12")
    with pytest.raises(ValueError, match="gap"):
        tms29.chain(old, pd.Series({"2024-12": 100, "2025-02": 105}), overlap="2024-12")
    with pytest.raises(ValueError, match="disagree"):
        tms29.chain(old, pd.Series({"2024-11": 80, "2024-12": 100}), overlap="2024-12")
    with pytest.raises(ValueError, match="finite"):
        tms29.chain(old, pd.Series({"2024-12": float("inf")}), overlap="2024-12")
    with pytest.raises(ValueError, match="positive"):
        tms29.chain(old, pd.Series({"2024-12": 0}), overlap="2024-12")
