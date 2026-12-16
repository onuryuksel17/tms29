from pathlib import Path

import pandas as pd
import pytest

DATA = Path(__file__).parent / "data"


@pytest.fixture(scope="session")
def tufe() -> pd.Series:
    """Real monthly TÜFE (2003=100), Dec 2021 - Jan 2026, indexed by 'YYYY-MM' strings."""
    frame = pd.read_csv(DATA / "tufe_2003.csv", comment="#", dtype={"date": str})
    return frame.set_index("date")["tufe"]


@pytest.fixture(scope="session")
def yiufe() -> pd.Series:
    """Monthly domestic producer prices from December 2021 to December 2025."""
    return pd.read_csv(DATA / "yiufe_2003.csv", comment="#", index_col="date")["yiufe"]
