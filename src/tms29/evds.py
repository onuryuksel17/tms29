"""Fetch Turkish consumer price index levels from the TCMB EVDS3 service."""

from __future__ import annotations

import json
import math
import os
import re
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import pandas as pd

_SERIES = "TP.TUKFIY2025.GENEL"


def _month(label: str) -> pd.Period:
    if not isinstance(label, str) or not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", label):
        raise ValueError("use YYYY-MM dates")
    return pd.Period(label, freq="M")


def fetch_tufe(start: str = "2020-01", end: str | None = None, api_key: str | None = None) -> pd.Series:
    """Return monthly CPI levels (2025=100) for an inclusive interval.

    Use the EVDS_API_KEY environment variable or pass api_key. When end is
    omitted, allow a publication lag after the last observation. Never fill
    missing interior months. No network access happens at import time.
    """
    first = _month(start)
    last = _month(end) if end is not None else pd.Period(pd.Timestamp.today(), freq="M")
    if first > last:
        raise ValueError("start must not be after end")
    key = (api_key if api_key is not None else os.environ.get("EVDS_API_KEY", "")).strip()
    if not key or not key.isascii() or not key.isprintable():
        raise ValueError("provide a valid EVDS_API_KEY or api_key")
    url = (
        f"https://evds3.tcmb.gov.tr/igmevdsms-dis/series={_SERIES}"
        f"&startDate={first.start_time:%d-%m-%Y}&endDate={last.end_time:%d-%m-%Y}&type=json"
    )
    request = Request(url)
    request.add_unredirected_header("key", key)
    try:
        with urlopen(request, timeout=20) as response:
            payload = json.load(response)
    except HTTPError as exc:
        if exc.code in (401, 403):
            raise PermissionError("EVDS rejected access, check EVDS_API_KEY") from None
        raise ConnectionError(f"EVDS returned HTTP {exc.code}") from None
    except (URLError, OSError):
        raise ConnectionError("cannot reach EVDS") from None
    except ValueError:
        raise ValueError("invalid JSON from EVDS") from None

    if not isinstance(payload, dict) or not isinstance(payload.get("items"), list):
        raise ValueError("unexpected EVDS response")
    values = {}
    field = _SERIES.replace(".", "_")
    for row in payload["items"]:
        if not isinstance(row, dict) or field not in row:
            raise ValueError("missing EVDS CPI field")
        label = str(row.get("Tarih", ""))
        if not re.fullmatch(r"\d{4}-(0?[1-9]|1[0-2])", label):
            raise ValueError("expected monthly EVDS dates")
        month = pd.Period(label, freq="M")
        if not first <= month <= last:
            raise ValueError("unexpected EVDS month outside requested interval")
        raw = row[field]
        if raw in (None, ""):
            continue
        if month in values:
            raise ValueError(f"duplicate CPI month {month}")
        try:
            level = float(str(raw).replace(",", "."))
        except ValueError:
            raise ValueError(f"invalid CPI at {month}") from None
        if not math.isfinite(level) or level <= 0:
            raise ValueError(f"invalid CPI at {month}")
        values[month] = level
    if not values:
        raise ValueError("EVDS returned no CPI levels")
    expected = pd.period_range(first, last if end is not None else max(values), freq="M")
    missing = expected.difference(pd.PeriodIndex(list(values), freq="M"))
    if len(missing):
        raise ValueError(f"missing CPI at {missing[0]}")
    return pd.Series(values, name=_SERIES, dtype=float).sort_index()
