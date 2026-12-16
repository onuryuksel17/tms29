import pandas as pd
import pytest

import tms29


def test_comparatives_keep_labels_without_historical_cpi():
    cpi = pd.Series({"2024-12": 2684.55, "2025-12": 3513.87})
    sales = pd.Series([150.0, 100.0], index=["2024", "2023"], name="sales")
    expected = sales * (3513.87 / 2684.55)
    result = tms29.adjust(sales, cpi, target="2025", measured_at="2024")
    pd.testing.assert_series_equal(result, expected)
    assert round(result["2023"], 2) == 130.89
    frame = sales.to_frame().T
    moved = tms29.adjust(frame, cpi, "2025", axis=1, measured_at="2024Q4")
    pd.testing.assert_frame_equal(moved, expected.to_frame().T)
    restored = tms29.adjust(moved, cpi * 100, "2024", axis=1, measured_at="2025")
    pd.testing.assert_frame_equal(restored, frame)


def test_measurement_requires_target_and_source_cpi():
    cpi = pd.Series({"2025": 3513.87})
    with pytest.raises(ValueError, match="target"):
        tms29.factors(cpi, ["2023"], measured_at="2024")
    with pytest.raises(ValueError, match="2024-12"):
        tms29.factors(cpi, ["2023"], "2025", measured_at="2024")


# Annual TÜFE change announced by TÜİK for December of each year.
ANNUAL_INFLATION = {2023: 64.77, 2024: 44.38, 2025: 30.89}


@pytest.mark.parametrize("year", sorted(ANNUAL_INFLATION))
def test_year_end_factor_matches_announced_inflation(tufe, year):
    # 100 TL of last December, restated to this December, is 100 * (1 + annual inflation).
    sales = pd.Series({f"{year - 1}-12": 100.0})
    restated = tms29.adjust(sales, tufe, target=f"{year}-12")
    assert restated.iloc[0] == pytest.approx(100 + ANNUAL_INFLATION[year], abs=0.005)


def test_formula_and_default_target(tufe):
    revenue = pd.Series([10.0, 20.0, 30.0], index=["2024-03", "2024-06", "2024-12"])
    restated = tms29.adjust(revenue, tufe)  # target = latest period, 2024-12

    expected = [10.0 * 2684.55 / 2139.47, 20.0 * 2684.55 / 2319.29, 30.0]
    assert restated.tolist() == pytest.approx(expected)
    assert restated.index.tolist() == revenue.index.tolist()
    assert revenue.tolist() == [10.0, 20.0, 30.0]  # input untouched


def test_dataframe_rows_and_period_index(tufe):
    index = pd.period_range("2025-01", periods=3, freq="M")
    df = pd.DataFrame({"revenue": [100.0, 110.0, 120.0], "net_income": [10.0, -5.0, None]}, index=index)
    restated = tms29.adjust(df, tufe, target="2025-12")

    f = tms29.factors(tufe, index, target="2025-12")
    assert restated["revenue"].tolist() == pytest.approx((df["revenue"] * f.to_numpy()).tolist())
    assert restated.loc[index[1], "net_income"] == pytest.approx(-5.0 * 3513.87 / 2883.75)
    assert pd.isna(restated.loc[index[2], "net_income"])  # NaN stays NaN


def test_statement_layout_with_quarter_and_year_columns(tufe):
    # One row per item, one column per period, as in published statements.
    statement = pd.DataFrame({"2024Q4": [500.0], "2025": [800.0]}, index=["equity"])
    restated = tms29.adjust(statement, tufe, axis=1)

    # 2024Q4 -> 2024-12, 2025 -> 2025-12, which is also the default target.
    assert restated.loc["equity", "2024Q4"] == pytest.approx(500.0 * 3513.87 / 2684.55)
    assert restated.loc["equity", "2025"] == pytest.approx(800.0)


def test_datetime_index_uses_calendar_month(tufe):
    dates = pd.to_datetime(["2023-06-30", "2023-12-31"])
    restated = tms29.adjust(pd.Series([1.0, 1.0], index=dates), tufe)
    assert restated.iloc[0] == pytest.approx(1859.38 / 1351.59)


def test_missing_cpi_month_is_an_error(tufe):
    with pytest.raises(ValueError, match="2019-12"):
        tms29.adjust(pd.Series({"2019-12": 1.0}), tufe, target="2024-12")
    with pytest.raises(ValueError, match="2030-12"):
        tms29.adjust(pd.Series({"2024-12": 1.0}), tufe, target="2030-12")


def test_bad_cpi_is_rejected():
    with pytest.raises(ValueError, match="positive"):
        tms29.factors(pd.Series({"2024-01": 0.0, "2024-02": 1.0}), ["2024-01"])
    with pytest.raises(ValueError, match="more than one"):
        tms29.factors(pd.Series([1.0, 2.0], index=["2024-03", "2024Q1"]), ["2024-03"])


def test_bad_arguments(tufe):
    with pytest.raises(TypeError):
        tms29.adjust([1.0, 2.0], tufe)
    with pytest.raises(ValueError, match="axis"):
        tms29.adjust(pd.Series({"2024-12": 1.0}), tufe, axis=1)
    with pytest.raises(ValueError, match="cannot read"):
        tms29.adjust(pd.Series({"not a date": 1.0}), tufe)


def test_empty_input(tufe):
    assert tms29.adjust(pd.Series([], dtype=float), tufe).empty
