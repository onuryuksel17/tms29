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

__all__ = ["adjust", "chain", "factors"]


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
    invalid = ~np.isfinite(values) | (values <= 0)
    if invalid.any():
        bad = [str(p) for p in values.index[invalid]]
        raise ValueError(f"cpi must be positive and finite; check: {', '.join(bad)}")
    return values


def chain(old: pd.Series, new: pd.Series, *, overlap: PeriodLike, rtol: float = 0.001) -> pd.Series:
    """Join monthly levels of the same index across a change of base.

    Keep the old scale through the explicit overlap month. Apply the new
    series' growth thereafter. Every shared month must match after rescaling
    within a relative tolerance (default 0.1%). The output has a monthly
    PeriodIndex. Never provide percentage changes or different baskets.
    """
    if not np.isfinite(rtol) or rtol < 0:
        raise ValueError("rtol must be finite and non-negative")
    left, right = _monthly_cpi(old), _monthly_cpi(new)
    for series in (left, right):
        if series.index.hasnans or not np.isfinite(series.to_numpy()).all():
            raise ValueError("expected valid months and finite index levels")
    anchor = _to_month(overlap)
    if anchor not in left.index or anchor not in right.index:
        raise ValueError(f"overlap month {anchor} must exist in both series")
    scaled = right * (left.loc[anchor] / right.loc[anchor])
    if not np.isfinite(scaled.to_numpy()).all() or (scaled <= 0).any():
        raise ValueError("rescaled index must be positive and finite")
    common = left.index.intersection(right.index)
    matches = np.isclose(scaled.loc[common], left.loc[common], rtol=rtol, atol=0)
    if not matches.all():
        raise ValueError(f"index levels disagree after rescaling at {common[~matches][0]}")
    if left.index.max() > right.index.max():
        raise ValueError("new series ends before the old series")
    linked = pd.concat([left[left.index <= anchor], scaled[scaled.index > anchor]]).sort_index()
    gaps = pd.period_range(linked.index[0], linked.index[-1], freq="M").difference(linked.index)
    if len(gaps):
        raise ValueError(f"gap in linked monthly series at {gaps[0]}")
    return linked.rename(old.name)


def factors(
    cpi: pd.Series,
    periods: Iterable[Any],
    target: PeriodLike | None = None,
    *,
    measured_at: PeriodLike | None = None,
) -> pd.Series:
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
        latest of ``periods``. Required when specifying ``measured_at``.
    measured_at
        Common purchasing-power date of an already restated report.
        Original labels are preserved and need not appear in the CPI series.

    Returns
    -------
    pandas.Series
        One coefficient per entry of ``periods``, indexed by the original labels.
    """
    labels = pd.Index(list(periods) if not isinstance(periods, pd.Index) else periods)
    if measured_at is not None and target is None:
        raise ValueError("specify target when using measured_at")
    index = _monthly_cpi(cpi)
    if len(labels) == 0:
        return pd.Series([], index=labels, dtype=float)

    if measured_at is None:
        months = _to_months(labels)
    else:
        months = pd.PeriodIndex([_to_month(measured_at)], freq="M").repeat(len(labels))
    target_month = months.max() if target is None else _to_month(target)

    wanted = months.append(pd.PeriodIndex([target_month], freq="M"))
    missing = sorted({str(p) for p in wanted if p not in index.index})
    if missing:
        raise ValueError(f"cpi has no value for: {', '.join(missing)}")

    coefficients = index[target_month] / index.reindex(months).to_numpy()
    return pd.Series(coefficients, index=labels, dtype=float, name="factor")


def adjust(
    data: Frame,
    cpi: pd.Series,
    target: PeriodLike | None = None,
    *,
    axis: Axis = 0,
    measured_at: PeriodLike | None = None,
) -> Frame:
    """Restate a TL Series or DataFrame in the purchasing power of ``target``.

    Parameters
    ----------
    data
        Amounts. Periods are read from the index (``axis=0``) or,
        for a DataFrame laid out like a financial statement with one column
        per period, from the columns (``axis=1``).
    cpi
        Monthly price index, e.g. TÜFE 2003=100 from TÜİK / TCMB EVDS.
    target
        Reporting period to restate to. Defaults to the latest period in ``data``.
    axis
        Where the periods are: 0 / "index" or 1 / "columns" (DataFrame only).
    measured_at
        Use one common source month for all values already expressed in that
        month's purchasing power. Requires an explicit target. Omit for nominal data.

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
        coefficients = factors(cpi, data.index, target, measured_at=measured_at).to_numpy()
        return data.astype(float) * coefficients
    if isinstance(data, pd.DataFrame):
        labels = data.columns if on_columns else data.index
        coefficients = factors(cpi, labels, target, measured_at=measured_at).to_numpy()
        return data.astype(float).mul(coefficients, axis="columns" if on_columns else "index")
    raise TypeError(f"data must be a pandas Series or DataFrame, got {type(data).__name__}")
