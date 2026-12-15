"""Restate nominal TL amounts in the purchasing power of a target period.

    restated = nominal * cpi[target] / cpi[period]

Every period label is mapped to a calendar month. A month, a date or a
datetime maps to its own month; a quarter or a year maps to its *last*
month (``"2024Q1"`` -> 2024-03, ``"2024"`` -> 2024-12), because balance
sheet figures are stated at the end of the period.
"""

from __future__ import annotations

import datetime as _dt
from collections.abc import Iterable
from typing import Any, Literal, TypeVar

import numpy as np
import pandas as pd

PeriodLike = str | pd.Period | pd.Timestamp | _dt.date | np.datetime64
Frame = TypeVar("Frame", pd.Series, pd.DataFrame)
Axis = Literal[0, 1, "index", "columns"]

__all__ = ["adjust", "factors"]


def _to_month(label: Any) -> pd.Period:
    """Map one period label to the month whose CPI applies to it."""
    try:
        if isinstance(label, pd.Period):
            period = label
        elif isinstance(label, (pd.Timestamp, _dt.date, np.datetime64)):
            period = pd.Timestamp(label).to_period("M")
        else:
            period = pd.Period(str(label).strip())
        return period.asfreq("M", how="end")
    except (ValueError, TypeError) as exc:
        raise ValueError(f"cannot read {label!r} as a period (use e.g. '2024-06', '2024Q2', '2024')") from exc


def _to_months(labels: Iterable[Any]) -> pd.PeriodIndex:
    if isinstance(labels, pd.PeriodIndex):
        return labels.asfreq("M", how="end")
    if isinstance(labels, pd.DatetimeIndex):
        return labels.to_period("M")
    return pd.PeriodIndex([_to_month(x) for x in labels], freq="M")


def _monthly_cpi(cpi: pd.Series) -> pd.Series:
    if not isinstance(cpi, pd.Series):
        raise TypeError(f"cpi must be a pandas Series indexed by period, got {type(cpi).__name__}")
    values = pd.to_numeric(cpi, errors="raise").astype(float)
    values.index = _to_months(cpi.index)
    values = values.dropna()
    if values.index.has_duplicates:
        dupes = sorted({str(p) for p in values.index[values.index.duplicated()]})
        raise ValueError(f"cpi has more than one value for: {', '.join(dupes)}")
    if (values <= 0).any():
        bad = [str(p) for p in values.index[values <= 0]]
        raise ValueError(f"cpi must be positive; check: {', '.join(bad)}")
    return values


def factors(cpi: pd.Series, periods: Iterable[Any], target: PeriodLike | None = None) -> pd.Series:
    """Restatement coefficients ``cpi[target] / cpi[period]`` for each period.

    Parameters
    ----------
    cpi
        Price index (e.g. TÜFE 2003=100) indexed by month. The index may be a
        PeriodIndex, a DatetimeIndex or strings such as ``"2024-06"``.
    periods
        Period labels to compute coefficients for.
    target
        Reporting period whose purchasing power is used. Defaults to the
        latest of ``periods``.

    Returns
    -------
    pandas.Series
        One coefficient per entry of ``periods``, indexed by the original labels.
    """
    labels = pd.Index(list(periods) if not isinstance(periods, pd.Index) else periods)
    index = _monthly_cpi(cpi)
    if len(labels) == 0:
        return pd.Series([], index=labels, dtype=float)

    months = _to_months(labels)
    target_month = months.max() if target is None else _to_month(target)

    wanted = months.append(pd.PeriodIndex([target_month], freq="M"))
    missing = sorted({str(p) for p in wanted if p not in index.index})
    if missing:
        raise ValueError(f"cpi has no value for: {', '.join(missing)}")

    coefficients = index[target_month] / index.reindex(months).to_numpy()
    return pd.Series(coefficients, index=labels, dtype=float, name="factor")


def adjust(data: Frame, cpi: pd.Series, target: PeriodLike | None = None, *, axis: Axis = 0) -> Frame:
    """Restate a TL Series or DataFrame in the purchasing power of ``target``.

    Parameters
    ----------
    data
        Nominal amounts. Periods are read from the index (``axis=0``) or,
        for a DataFrame laid out like a financial statement with one column
        per period, from the columns (``axis=1``).
    cpi
        Monthly price index, e.g. TÜFE 2003=100 from TÜİK / TCMB EVDS.
    target
        Reporting period to restate to. Defaults to the latest period in ``data``.
    axis
        Where the periods are: 0 / "index" or 1 / "columns" (DataFrame only).

    Returns
    -------
    Same type as ``data``, with float values and the same labels.

    Examples
    --------
    >>> import pandas as pd, tms29
    >>> cpi = pd.Series({"2022-12": 1128.45, "2023-12": 1859.38})
    >>> sales = pd.Series({"2022-12": 100.0, "2023-12": 100.0})
    >>> tms29.adjust(sales, cpi).round(2).tolist()
    [164.77, 100.0]
    """
    if axis not in (0, 1, "index", "columns"):
        raise ValueError(f"axis must be 0, 1, 'index' or 'columns', got {axis!r}")
    on_columns = axis in (1, "columns")

    if isinstance(data, pd.Series):
        if on_columns:
            raise ValueError("a Series has no columns; use axis=0")
        coefficients = factors(cpi, data.index, target).to_numpy()
        return data.astype(float) * coefficients
    if isinstance(data, pd.DataFrame):
        labels = data.columns if on_columns else data.index
        coefficients = factors(cpi, labels, target).to_numpy()
        return data.astype(float).mul(coefficients, axis="columns" if on_columns else "index")
    raise TypeError(f"data must be a pandas Series or DataFrame, got {type(data).__name__}")
