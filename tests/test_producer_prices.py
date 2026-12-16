import pandas as pd
import pytest

import tms29


def test_monthly_producer_price_coverage(yiufe):
    months = pd.period_range("2021-12", "2025-12", freq="M")
    assert list(yiufe.index) == months.astype(str).tolist()
    assert yiufe.gt(0).all()


def test_producer_prices_december_2023(yiufe):
    # TÜİK, Yurt İçi Üretici Fiyat Endeksi, Aralık 2023, bulletin 49406.
    ratio = tms29.factors(yiufe, ["2022-12"], target="2023-12").item()
    assert round((ratio - 1) * 100, 2) == 44.22
    original = pd.Series({"2022-12": 100.0})
    adjusted = tms29.adjust(original, yiufe, target="2023-12")
    assert adjusted.item() == pytest.approx(100 * 2915.02 / 2021.19)
