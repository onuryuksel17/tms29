"""CPI identities on the monthly TÜFE fixture, including reverse-time conversions."""

import pandas as pd
import pytest

from tms29 import factors


@pytest.mark.parametrize(
    ("a", "b", "c"),
    [
        ("2021-12", "2024-06", "2026-01"),
        ("2025-11", "2023-04", "2022-02"),
        ("2024Q1", "2024-06", "2024"),
        ("2025-12", "2025Q4", "2025"),
    ],
)
def test_factor_identities(tufe, a, b, c):
    to_c = factors(tufe, [a, b, c], target=c)
    ab = factors(tufe, [a], target=b).iloc[0]
    ba = factors(tufe, [b], target=a).iloc[0]

    assert to_c.iloc[2] == 1.0
    assert to_c.iloc[0] == pytest.approx(ab * to_c.iloc[1])
    assert ab * ba == pytest.approx(1.0)

    # A common rescaling changes the index level but never its ratios.
    rebased = tufe * (100 / tufe.loc["2025-12"])
    pd.testing.assert_series_equal(factors(rebased, [a, b, c], target=c), to_c)
