# tms29

[![tests](https://github.com/onuryuksel17/tms29/actions/workflows/tests.yml/badge.svg)](https://github.com/onuryuksel17/tms29/actions/workflows/tests.yml)
[![PyPI](https://img.shields.io/pypi/v/tms29.svg)](https://pypi.org/project/tms29/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](https://github.com/onuryuksel17/tms29/blob/main/LICENSE)

A small open-source Python package that restates Turkish lira financial series (revenue, profit, balance sheet items) in the **purchasing power of a chosen reporting period** using TMS 29 principles. It works with pandas `Series` and `DataFrame` objects.

[Türkçe](https://github.com/onuryuksel17/tms29/blob/main/README.md)

**[Open the ASELSAN example](https://github.com/onuryuksel17/tms29/blob/main/docs/examples/aselsan.ipynb)** · Nominal revenue rose 75.19% from 2021 to 2022. Using year-end CPI to express both years in the same purchasing power gives growth of about 6.65%. The notebook includes the KAP source, a chart and a check for double adjustment.

## Installation

```bash
pip install tms29
```

Requires Python 3.10+ and pandas 2.0+.

## Quick example

```python
import pandas as pd
import tms29

# Aylık TÜFE (2003=100). TÜİK verisi; TCMB EVDS'de seri kodu TP.FG.J0.
tufe = pd.Series({"2022-12": 1128.45, "2023-12": 1859.38, "2024-12": 2684.55})

# Nominal yıllık hasılat (milyon TL)
hasilat = pd.Series({"2022-12": 1_000.0, "2023-12": 1_500.0, "2024-12": 2_000.0})

tms29.adjust(hasilat, tufe).round(2)           # hedef: en son dönem (2024-12)
# 2022-12    2378.97
# 2023-12    2165.68
# 2024-12    2000.00

tms29.adjust(hasilat, tufe, target="2023-12")  # 2023 sonu alım gücüyle
tms29.factors(tufe, hasilat.index)             # yalnızca düzeltme katsayıları
```

Revenue grew each year in nominal terms but fell each year in end-of-2024 lira.

You can use several period labels:

| Label | CPI month used |
|---|---|
| `"2024-06"`, `pd.Period("2024-06")` | 2024-06 |
| `"2024-06-30"`, `pd.Timestamp(...)`, `DatetimeIndex` | 2024-06 |
| `"2024Q2"`, `pd.Period("2024Q2")` | 2024-06 (last month of the quarter) |
| `"2024"` | 2024-12 (last month of the year) |

Use `axis=1` for financial statements with one period per column:

```python
bilanco = pd.DataFrame({"2023": [800.0], "2024Q4": [950.0]}, index=["ozkaynaklar"])
tms29.adjust(bilanco, tufe, axis=1)
```

If CPI data is missing, a `ValueError` identifies the missing month.

## Why adjust 2023 revenue using the 2024 index?

If the 2023 comparative in the 2024 year-end report is already in December 2024 purchasing power, use that month as the starting point for both columns. Since version 0.2.0, `measured_at` lets you preserve the original period labels.

```python
import pandas as pd
import tms29

tufe = pd.Series({"2024-12": 2684.55, "2025-12": 3513.87})
rapor = pd.DataFrame({"2023": [100.0], "2024": [150.0]}, index=["Hasılat"])
sonuc = tms29.adjust(rapor, tufe, measured_at="2024-12", target="2025-12", axis=1)
print(sonuc.round(2))
assert round(sonuc.loc["Hasılat", "2023"], 2) == 130.89
```

In this example, using the 2023 index would give 188.98. `measured_at` applies to the whole table and requires `target`. Process amounts from different reports separately by measurement date. Omit this option for nominal series.

## How do I join series when the CPI base year changes?

[TÜİK announcement on 2025=100](https://www.tuik.gov.tr/media/announcements/TUFE_Duyuru30102025.pdf) says historical data will also be published on the new base. First check whether one official series is sufficient. If you have a frozen archive on the old base, `chain` (introduced in 0.3.0) lets you rescale new levels of the same index using an overlapping month.

```python
import pandas as pd
import tms29

# TCMB EVDS, TP.FG.J0 ve TP.TUKFIY2025.GENEL
eski = pd.Series({"2025-11": 3482.96, "2025-12": 3513.87})
yeni = pd.Series({"2025-11": 109.415936, "2025-12": 110.386963, "2026-01": 115.73, "2026-02": 119.16})
seri = tms29.chain(eski, yeni, overlap="2025-12")
print(seri.pct_change().mul(100).round(2))
```

Keep the old levels through the overlap month. Multiply subsequent levels by the old-to-new index ratio for that month. The resulting monthly increases are 4.84% in [January 2026](https://veriportali.tuik.gov.tr/tr/press/58293) and 2.96% in [February 2026](https://veriportali.tuik.gov.tr/tr/press/58287). This extends your archive. Do not publish it as an official series. Use index levels and check that coverage matches. The default relative difference tolerance across overlapping months is 0.1%. A single overlap month cannot independently verify consistency.

## Adjusting with another index

For industrial cost analysis, you can also compare amounts against producer prices. This is a separate economic analysis from the CPI adjustment used for TMS 29 in Türkiye.

```python
import pandas as pd
import tms29

yiufe = pd.Series({"2022-12": 2021.19, "2023-12": 2915.02})
maliyet = pd.Series({"2022-12": 100.0})
print(tms29.adjust(maliyet, yiufe, target="2023-12").round(2))  # 144.22
```

[Example months](https://github.com/onuryuksel17/tms29/blob/main/tests/data/yiufe_2003.csv) come from the TÜİK domestic producer price index (2003=100), via TCMB EVDS series `TP.TUFE1YI.T1`. The [December 2023 bulletin](https://veriportali.tuik.gov.tr/tr/press/49406) reports an annual change of 44.22%. Your company’s costs may rise differently if its inputs have a different mix.

## TMS 29 principles

**TMS 29 Financial Reporting in Hyperinflationary Economies**, the Turkish equivalent of IAS 29, requires companies whose functional currency is hyperinflationary to present financial statements in the **measuring unit current at the end of the reporting period**. Under the Public Oversight Authority’s (KGK) November 2023 announcement, Türkiye applies it for periods ending on or after 31 December 2023 using TÜİK’s CPI.

Basic formula:

```
düzeltilmiş tutar = nominal tutar × (hedef dönem TÜFE / ilgili dönem TÜFE)
```

For example, 100 TRY in December 2022 equals 100 × 1859.38 / 1128.45 = **164.77 TRY** in December 2023 purchasing power. The factor of 1.6477 corresponds to the 64.77% annual inflation rate TÜİK reported for 2023. The tests verify this against actual data.

The standard treats items differently. This package performs only the **mechanical adjustment**. You choose the date for each item:

- **Monetary items** (cash, receivables and payables) already reflect current purchasing power at the reporting date and need no adjustment.
- **Non-monetary items** (inventory, fixed assets, capital and other equity items) are adjusted from acquisition or contribution dates.
- **Income statement items** are adjusted from the transaction date. In practice, monthly totals often use each month’s CPI.
- **Net monetary gain or loss** is calculated separately. The package does not yet calculate it.

### Avoid double adjustment

BIST companies’ statements published from year-end 2023 onward **already reflect TMS 29 adjustments**. Applying CPI for the original periods again would count inflation twice.

- For **nominal series** (such as pre-2023 statements or nominal datasets), set `period` to the period the amount belongs to.
- For **restated amounts from an earlier report**, use `measured_at` to specify the month whose purchasing power they reflect.

> This package is for analysis. It is insufficient on its own for audits, tax or official financial reporting and does not replace accounting advice.

### CPI data

The tests use actual CPI data (2003=100) from December 2021 to January 2026 in [`tests/data/tufe_2003.csv`](https://github.com/onuryuksel17/tms29/blob/main/tests/data/tufe_2003.csv). Download a longer series from [TCMB EVDS](https://evds2.tcmb.gov.tr/) with code `TP.FG.J0`. An EVDS helper is on the roadmap and open to contributors.

## Contributing

Contributions are welcome. No finance expertise is required. See [CONTRIBUTING.md](https://github.com/onuryuksel17/tms29/blob/main/CONTRIBUTING.md) and [good first issues](https://github.com/onuryuksel17/tms29/labels/good%20first%20issue). If you work with Borsa İstanbul data, our main project [bistpanel](https://github.com/onuryuksel17/bistpanel) also has [starter tasks](https://github.com/onuryuksel17/bistpanel/labels/good%20first%20issue).

---

## English summary

For comparatives already stated in a single report's purchasing power, use
`tms29.adjust(data, cpi, measured_at="2024-12", target="2025-12")` to preserve the original labels.
The same keyword works with `tms29.factors`. Omit it for nominal observations.

`tms29` restates Turkish lira amounts in the purchasing power of a chosen reporting period, following the logic of TMS 29 / IAS 29 (*Financial Reporting in Hyperinflationary Economies*):

```
restated = nominal × CPI[target] / CPI[period]
```

`tms29.adjust(data, cpi, target=None, axis=0)` takes a pandas Series or DataFrame and a monthly CPI Series (TÜFE 2003=100), and returns restated values. `target` defaults to the latest period in the data. Month, date, quarter (`"2024Q2"`) and year (`"2024"`) labels are supported; quarters and years use their last month. `tms29.factors(...)` returns only the coefficients. It is a mechanical restatement tool for analysis, not a full IAS 29 compliance engine. Note that Turkish listed companies have reported IAS 29-restated figures since FY2023, so don't restate those twice. Contributions are welcome; see [CONTRIBUTING.md](https://github.com/onuryuksel17/tms29/blob/main/CONTRIBUTING.md).

## License

[MIT](https://github.com/onuryuksel17/tms29/blob/main/LICENSE)
