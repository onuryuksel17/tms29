# Başlangıç issue'ları

Aşağıdaki her blok GitHub'da ayrı bir issue olarak açılmaya hazırdır: başlık `##` satırı, gövde altındaki metin. Etiketler her bloğun başında yazıyor.

---

## Gelir tablosu kalemleri için dönem ortalaması TÜFE seçeneği
**Etiketler:** good first issue, enhancement

Şu an çeyreklik veya yıllık bir etiket (`"2024Q2"`, `"2024"`) dönemin **son ayının** TÜFE'siyle düzeltiliyor. Bu bilanço kalemleri için doğru. Ama bir çeyreğin hasılatı çeyrek boyunca birikir. Bu yüzden analizlerde sık kullanılan yaklaşım, dönemdeki ayların **ortalama TÜFE**'sini kullanmaktır.

- `adjust` ve `factors` fonksiyonlarına `period_cpi: Literal["end", "mean"] = "end"` adlı bir parametre ekleyin.
- `"mean"` seçildiğinde, etiketin kapsadığı ayların TÜFE ortalaması kullanılsın (`"2024Q2"` için Nisan–Haziran). Aylık bir etiketin ortalaması kendisidir.
- Dönemdeki aylardan biri bile eksikse, eksik ayı söyleyen bir `ValueError` verilsin.
- `tests/test_core.py`'ye, `tests/data/tufe_2003.csv` verisiyle elle hesaplanmış en az iki test ekleyin. README'deki etiket tablosunun altına kısa bir not ekleyin.

**Tamam sayılır:** varsayılan davranış değişmiyor, `"mean"` seçeneği test ediliyor ve belgeleniyor.

---

## TCMB EVDS'den TÜFE çeken yardımcı fonksiyon
**Etiketler:** good first issue, enhancement

Kullanıcılar TÜFE'yi şu an kendileri indiriyor. `tms29.fetch_tufe(start="2020-01", end=None, api_key=None)` gibi bir fonksiyon, EVDS'deki `TP.FG.J0` serisini çekip `adjust` fonksiyonuna doğrudan verilebilecek bir `pd.Series` döndürsün.

- Yeni dosya: `src/tms29/evds.py`. HTTP için yalnızca standart kütüphane (`urllib.request`) kullanın; yeni zorunlu bağımlılık eklemeyin.
- API anahtarı parametreden ya da `EVDS_API_KEY` ortam değişkeninden alınsın; anahtar yoksa açıklayıcı bir hata versin.
- Güncel uç noktayı ve anahtarın nasıl gönderileceğini (başlık mı, parametre mi) EVDS'nin kendi dokümantasyonundan doğrulayın ve PR'da kaynağını belirtin.
- Testler ağa çıkmasın: EVDS yanıtını `unittest.mock` ile taklit edin.

**Tamam sayılır:** fonksiyon README'de örnekleniyor, testler ağ olmadan geçiyor.

---

## ÜFE (Yİ-ÜFE) ile düzeltme örneği ve testi
**Etiketler:** good first issue, documentation, tests

`adjust` herhangi bir aylık endeksle çalışır, ama bunu gösteren bir örnek ya da test yok. Bazı analizlerde (ör. sanayi şirketlerinin maliyetleri) Yİ-ÜFE ile karşılaştırma isteniyor.

- EVDS'den Yİ-ÜFE (2003=100) serisinin Aralık 2021 – Aralık 2025 aylık değerlerini `tests/data/yiufe_2003.csv` olarak ekleyin. İlk satırda kaynak, seri kodu ve indirme tarihi yazsın (`tufe_2003.csv` gibi).
- Yeni bir fixture ve en az bir test ekleyin. Örneğin Aralık 2022 → Aralık 2023 katsayısı, TÜİK'in açıkladığı yıllık Yİ-ÜFE değişimine eşit olmalı.
- README'ye "Başka bir endeksle düzeltme" başlıklı kısa bir bölüm ekleyin. TMS 29'un resmi uygulamasında TÜFE kullanıldığını da not edin.

**Tamam sayılır:** veri kaynaklı, test geçiyor, README bölümü eklendi.

---

## Örnek Jupyter defteri: bir BIST şirketinin hasılatını reel hale getirmek
**Etiketler:** good first issue, documentation

`docs/examples/` altına, paketin uçtan uca kullanımını gösteren kısa bir defter (`.ipynb`) ekleyin:

1. TÜFE'yi `tests/data/tufe_2003.csv` dosyasından okuyun.
2. Kamuya açık bir kaynaktan (KAP) alınmış, **nominal** bir yıllık hasılat serisi kullanın (2023 öncesi yıllar). Kaynağı defterde belirtin.
3. Seriyi son yılın TL'sine çekin, nominal ve reel seriyi aynı grafikte gösterin.
4. README'deki "çift düzeltme" uyarısını bir hücrede kısaca açıklayın.

Defteri çıktılarıyla birlikte kaydedin; README'den bağlantı verin. Matplotlib yalnızca defterde kullanılsın, paket bağımlılığı olmasın.

**Tamam sayılır:** defter baştan sona hatasız çalışıyor ve README'den bağlantılı.

---

## Tip denetimi: `py.typed` ve mypy
**Etiketler:** good first issue, typing

Paketin tip ipuçları var ama henüz denetlenmiyor ve dışarıya duyurulmuyor.

- `src/tms29/py.typed` boş dosyasını ekleyin (PEP 561), wheel'e dahil olduğunu doğrulayın.
- `mypy` paketini `dev` bağımlılıklarına, `[tool.mypy]` ayarını `pyproject.toml`'a ekleyin (`strict = true` hedefleyin; `pandas-stubs` gerekebilir).
- `.github/workflows/tests.yml`'e `mypy src` adımını ekleyin ve çıkan hataları düzeltin.

**Tamam sayılır:** `mypy src` CI'da temiz geçiyor.

---

## Testleri genişletme: katsayıların matematiksel özellikleri
**Etiketler:** good first issue, tests

Mevcut testler belirli değerleri kontrol ediyor. Her TÜFE serisi için geçerli olması gereken özellikleri de test edelim:

- **Birim:** hedef dönemin kendi katsayısı 1'dir.
- **Zincirleme:** a → c katsayısı = (a → b katsayısı) × (b → c katsayısı).
- **Ters çevirme:** a → b katsayısı × b → a katsayısı = 1.
- **Ölçek bağımsızlığı:** TÜFE serisini bir sabitle çarpmak sonucu değiştirmez (baz yılı değişikliği).

Bunları `tests/test_properties.py` dosyasında, gerçek veriyle `pytest.mark.parametrize` kullanarak ya da isteğe bağlı olarak `hypothesis` ile yazın.

**Tamam sayılır:** dört özellik de test ediliyor ve geçiyor.

---

## Yeni baz yıllı TÜFE serisiyle zincirleme
**Etiketler:** help wanted, enhancement

15.12.2026'da EVDS'den çekildiğinde `TP.FG.J0` (2003=100) serisi Ocak 2026'da bitiyordu. Sonraki aylar için TÜİK'in yeni baz yıllı TÜFE serisinin eski seriye zincirlenmesi gerekiyor.

- TÜİK'in baz yılı değişikliğini ve resmi zincirleme yöntemini araştırın; KGK'nın TMS 29 uygulaması için bir açıklaması varsa onu bulun. Kaynakları issue'ya ekleyin.
- `tms29.chain(old, new, overlap=...)` gibi, iki endeksi ortak bir ayda birleştiren küçük bir yardımcı önerin.
- Zincirleme sonrası katsayıların, TÜİK'in açıkladığı yıllık enflasyonla tutarlı olduğunu gösteren bir test ekleyin.

Bu iş araştırma gerektirdiği için `good first issue` değil; tartışmaya katılmak herkese açık.
