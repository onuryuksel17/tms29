import io
import json
from unittest.mock import patch
from urllib.error import HTTPError, URLError

import pandas as pd
import pytest

import tms29


def response(*pairs):
    rows = [{"Tarih": month, "TP_TUKFIY2025_GENEL": value} for month, value in pairs]
    return io.BytesIO(json.dumps({"items": rows}).encode())


def test_offline_request(monkeypatch):
    monkeypatch.setenv("EVDS_API_KEY", "dummy")
    data = response(("2026-2", "119.16"), ("2026-01", "115,73"))
    with patch("tms29.evds.urlopen", return_value=data) as send:
        levels = tms29.fetch_tufe("2026-01", "2026-02")
    req = send.call_args.args[0]
    assert "startDate=01-01-2026&endDate=28-02-2026" in req.full_url
    assert "dummy" not in req.full_url and req.get_header("Key") == "dummy"
    assert "Key" in req.unredirected_hdrs
    assert levels.index.equals(pd.period_range("2026-01", "2026-02", freq="M"))
    assert round(tms29.adjust(pd.Series({"2026-01": 100}), levels, "2026-02").item(), 2) == 102.96


def test_fail_before_network(monkeypatch):
    monkeypatch.delenv("EVDS_API_KEY", raising=False)
    with patch("tms29.evds.urlopen") as send:
        with pytest.raises(ValueError, match="EVDS_API_KEY"):
            tms29.fetch_tufe()
        with pytest.raises(ValueError, match="YYYY-MM"):
            tms29.fetch_tufe("2026-15")
        with pytest.raises(ValueError, match="after"):
            tms29.fetch_tufe("2025-12", "2025-01")
        send.assert_not_called()


@pytest.mark.parametrize("value", [None, "", "NaN", -1, 0, "invalid"])
def test_reject_bad_data(value):
    data = response(("2025-12", 110), ("2026-1", value), ("2026-2", 119))
    with patch("tms29.evds.urlopen", return_value=data), pytest.raises(ValueError, match="2026-01"):
        tms29.fetch_tufe("2025-12", "2026-02", "dummy")


def test_network_failures():
    for error, expected in [
        (HTTPError("", 403, "", {}, None), PermissionError),
        (URLError(""), ConnectionError),
    ]:
        with patch("tms29.evds.urlopen", side_effect=error), pytest.raises(expected):
            tms29.fetch_tufe(api_key="dummy")
