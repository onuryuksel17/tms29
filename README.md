# tms29

[![tests](https://github.com/onuryuksel17/tms29/actions/workflows/tests.yml/badge.svg)](https://github.com/onuryuksel17/tms29/actions/workflows/tests.yml)
[![PyPI](https://img.shields.io/pypi/v/tms29.svg)](https://pypi.org/project/tms29/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](https://github.com/onuryuksel17/tms29/blob/main/LICENSE)

Türk lirası cinsinden finansal serileri (hasılat, kâr, bilanço kalemleri…) TMS 29 mantığıyla **seçilen raporlama döneminin satın alma gücüne** çeken küçük, açık kaynak bir Python paketi. pandas `Series` ve `DataFrame` ile çalışır.

*English summary below.*

**[ASELSAN örneğini açın](https://github.com/onuryuksel17/tms29/blob/main/docs/examples/aselsan.ipynb)** · 2021–2022 hasılatı nominal olarak %75,19 arttı.
Yıl sonu TÜFE değerleriyle aynı satın alma gücüne taşındığında artış yaklaşık %6,65 oldu.
Defterde KAP kaynağını, grafiği ve çift düzeltme kontrolünü bulabilirsiniz.

## Kurulum

```bash
pip install tms29
```

Python 3.10+ ve pandas 2.0+ gerekir.

## TCMB’den aylık TÜFE alma

`fetch_tufe` (0.4.0 ve sonrası), [EVDS3](https://evds3.tcmb.gov.tr/sorular) üzerinden
2025=100 bazlı genel endeksi (`TP.TUKFIY2025.GENEL`) alır. Kendi API anahtarınızı
`EVDS_API_KEY` ortam değişkenine tanımlayın. Deftere veya GitHub’a anahtar yazmayın.

```python
import pandas as pd
import tms29

tufe = tms29.fetch_tufe("2026-01", "2026-02")
print(tms29.adjust(pd.Series({"2026-01": 100.0}), tufe, target="2026-02").round(2))
```

Başlangıç ve bitiş ayları dahildir. Bitiş belirtilmezse son yayımlanan ay kullanılır.
Belirtilen aralıkta eksik ay varsa hesap durur. Başka bir bazdaki düzeylerle doğrudan birleştirmeyin.
Yerel endeksle çalışan `adjust` ve `factors` için anahtar gerekmez.
[TCMB Python kılavuzu](https://evds3.tcmb.gov.tr/igmevdsms-dis/documents/showDocument?docId=4)
anahtarın HTTP başlığında gönderilmesini tarif ediyor.

## Kısa örnek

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

Nominal olarak her yıl büyüyen hasılatın, 2024 sonu TL'siyle aslında her yıl küçüldüğü görülüyor.

Dönem etiketleri esnektir:

| Etiket | Kullanılan TÜFE ayı |
|---|---|
| `"2024-06"`, `pd.Period("2024-06")` | 2024-06 |
| `"2024-06-30"`, `pd.Timestamp(...)`, `DatetimeIndex` | 2024-06 |
| `"2024Q2"`, `pd.Period("2024Q2")` | 2024-06 (çeyreğin son ayı) |
| `"2024"` | 2024-12 (yılın son ayı) |

Mali tablo düzeninde (her sütun bir dönem) `axis=1` kullanın:

```python
bilanco = pd.DataFrame({"2023": [800.0], "2024Q4": [950.0]}, index=["ozkaynaklar"])
tms29.adjust(bilanco, tufe, axis=1)
```

Herhangi bir ay için TÜFE eksikse, hangi ayın eksik olduğunu söyleyen bir `ValueError` alırsınız; sessizce yanlış sonuç üretilmez.

## 2023 hasılatı neden 2024 endeksiyle düzeltilir?

2024 yıl sonu raporundaki 2023 karşılaştırması zaten Aralık 2024 satın alma gücüyle sunulmuşsa
iki sütunu da aynı aydan taşıyın. 0.2.0 sürümünden itibaren `measured_at` ile dönem etiketleri korunur.

```python
import pandas as pd
import tms29

tufe = pd.Series({"2024-12": 2684.55, "2025-12": 3513.87})
rapor = pd.DataFrame({"2023": [100.0], "2024": [150.0]}, index=["Hasılat"])
sonuc = tms29.adjust(rapor, tufe, measured_at="2024-12", target="2025-12", axis=1)
print(sonuc.round(2))
assert round(sonuc.loc["Hasılat", "2023"], 2) == 130.89
```

Bu temsili örnekte 2023 endeksini kullanmak 188,98 sonucunu verir.
`measured_at` bütün tablo için geçerlidir ve `target` gerektirir. Farklı raporlardan gelen tutarları
ölçüm tarihine göre ayrı işleyin. Nominal serilerde bu seçeneği boş bırakın.

## TÜFE baz yılı değişince seriler nasıl birleştirilir?

[TÜİK 2025=100 duyurusu](https://www.tuik.gov.tr/media/announcements/TUFE_Duyuru30102025.pdf)
geçmiş serilerin de yeni bazda sunulacağını belirtiyor. Önce tek resmî serinin yeterli olup olmadığına bakın.
Elinizde eski bazda dondurulmuş bir arşiv varsa 0.3.0 ile gelen `chain` ile aynı endeksin
yeni düzeylerini ortak bir aydan itibaren eski ölçeğe taşıyabilirsiniz.

```python
import pandas as pd
import tms29

# TCMB EVDS, TP.FG.J0 ve TP.TUKFIY2025.GENEL
eski = pd.Series({"2025-11": 3482.96, "2025-12": 3513.87})
yeni = pd.Series({"2025-11": 109.415936, "2025-12": 110.386963, "2026-01": 115.73, "2026-02": 119.16})
seri = tms29.chain(eski, yeni, overlap="2025-12")
print(seri.pct_change().mul(100).round(2))
```

Ortak ay dahil eski düzeyler korunur. Sonraki her yeni düzey, ortak aydaki eski / yeni endeks
oranıyla çarpılır. [Ocak 2026](https://veriportali.tuik.gov.tr/tr/press/58293) ve
[Şubat 2026](https://veriportali.tuik.gov.tr/tr/press/58287) aylık artışları %4,84 ve %2,96 çıkar.
Bu işlem kullanıcı arşivini sürdürür. Sonuç resmî seri olarak yayımlanmamalıdır.
Yüzde değişim girmeyin. Endeks kapsamlarının eşleştiğini kontrol edin. Tüm ortak aylardaki
göreli fark için varsayılan sınır %0,1’dir. Tek ortak ayda bağımsız tutarlılık kontrolü yapılamaz.

## Başka bir endeksle düzeltme

Sanayi maliyetlerini incelerken bir tutarı üretici fiyatlarıyla da karşılaştırabilirsiniz.
Bu, ayrı bir ekonomik analizdir. Türkiye’de TMS 29 uygulamasında kullanılan TÜFE ile karıştırmayın.

```python
import pandas as pd
import tms29

yiufe = pd.Series({"2022-12": 2021.19, "2023-12": 2915.02})
maliyet = pd.Series({"2022-12": 100.0})
print(tms29.adjust(maliyet, yiufe, target="2023-12").round(2))  # 144.22
```

[Örnek aylar](https://github.com/onuryuksel17/tms29/blob/main/tests/data/yiufe_2003.csv) TÜİK Yİ-ÜFE genel endeksinden (2003=100),
TCMB EVDS `TP.TUFE1YI.T1` serisiyle alındı. [Aralık 2023 bülteninde](https://veriportali.tuik.gov.tr/tr/press/49406)
yıllık değişim %44,22. Kendi girdileriniz farklı bir ürün sepeti içeriyorsa sonuç şirketinizin maliyet artışından ayrışabilir.

## TMS 29 mantığı

**TMS 29 Yüksek Enflasyonlu Ekonomilerde Finansal Raporlama** (IAS 29'un Türkiye karşılığı), fonksiyonel para birimi yüksek enflasyonlu olan şirketlerin finansal tablolarını raporlama dönemi sonundaki **ölçüm biriminin cari değeriyle** sunmasını ister. Kamu Gözetimi Kurumu'nun (KGK) Kasım 2023 duyurusuyla Türkiye'de 31 Aralık 2023 ve sonrasında sona eren dönemlerden itibaren uygulanmaktadır; kullanılacak endeks TÜİK'in TÜFE'sidir.

Temel formül:

```
düzeltilmiş tutar = nominal tutar × (hedef dönem TÜFE / ilgili dönem TÜFE)
```

Örnek: Aralık 2022'deki 100 TL, Aralık 2023 alım gücüyle 100 × 1859,38 / 1128,45 = **164,77 TL**'dir. Bu katsayı (1,6477), TÜİK'in açıkladığı %64,77'lik 2023 yıllık enflasyonunun ta kendisidir; testler bu eşitliği gerçek veriyle doğrular.

Standartta kalemler farklı ele alınır. Bu paket yalnızca **mekanik düzeltmeyi** yapar; hangi kaleme hangi tarihin uygulanacağına siz karar verirsiniz:

- **Parasal kalemler** (nakit, alacaklar, borçlar) raporlama tarihinde zaten cari alım gücündedir: düzeltilmez.
- **Parasal olmayan kalemler** (stoklar, maddi duran varlıklar, sermaye ve diğer özkaynak kalemleri) edinim veya katkı tarihlerinden itibaren düzeltilir.
- **Gelir tablosu kalemleri** işlemin gerçekleştiği tarihten itibaren düzeltilir. Uygulamada çoğunlukla aylık tutarlar kendi aylarının TÜFE'siyle düzeltilir.
- **Net parasal pozisyon kazancı/kaybı** ayrıca hesaplanır; bu paket (henüz) hesaplamaz.

### Dikkat: çift düzeltme

BIST şirketlerinin 2023 yıl sonundan itibaren yayımladığı tablolar **zaten TMS 29'a göre düzeltilmiştir**. Bu tutarları kendi dönemlerinin TÜFE'siyle yeniden düzeltmek enflasyonu iki kez saymak olur. Doğru kullanım:

- **Nominal seriler** (ör. 2023 öncesi tablolar, nominal veri setleri) için: `period` = tutarın ait olduğu dönem.
- **Önceki bir raporun düzeltilmiş tutarlarını** taşırken kaynak satın alma gücü ayını `measured_at` ile belirtin.

> Bu paket analiz amaçlıdır; denetim, vergi veya resmi finansal raporlama için tek başına yeterli değildir ve muhasebe danışmanlığı yerine geçmez.

### TÜFE verisi

Testlerde kullanılan gerçek TÜFE (2003=100) serisi [`tests/data/tufe_2003.csv`](https://github.com/onuryuksel17/tms29/blob/main/tests/data/tufe_2003.csv) dosyasındadır (Aralık 2021 – Ocak 2026). Daha uzun seriyi [TCMB EVDS](https://evds2.tcmb.gov.tr/)'den `TP.FG.J0` koduyla indirebilirsiniz. Bir EVDS yardımcı fonksiyonu yol haritasında (katkıya açık).

## Katkı

Katkılarınızı bekliyoruz. Finans uzmanı olmanız gerekmiyor. [CONTRIBUTING.md](https://github.com/onuryuksel17/tms29/blob/main/CONTRIBUTING.md) dosyasına ve [`good first issue`](https://github.com/onuryuksel17/tms29/labels/good%20first%20issue) etiketli konulara bakın.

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

## Lisans

[MIT](https://github.com/onuryuksel17/tms29/blob/main/LICENSE)
