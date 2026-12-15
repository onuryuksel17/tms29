# Katkı rehberi / Contributing

Katkınız için teşekkürler! Finans veya muhasebe uzmanı olmanız gerekmiyor: konuların çoğu küçük ve iyi tarif edilmiş Python işleri. Issue ve PR'larda Türkçe ya da İngilizce yazabilirsiniz.

*Thanks for helping! You don't need to be an accountant. Turkish and English are both fine in issues and PRs.*

## Kurulum / Setup

```bash
git clone https://github.com/<kullanici-adiniz>/tms29 && cd tms29
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest -q --doctest-modules src tests
ruff check src tests
ruff format src tests
```

## Nereden başlamalı / Where to start

- [`good first issue`](https://github.com/onuryuksel17/tms29/labels/good%20first%20issue) etiketli konular küçük ve kendi içinde tamamlanır.
- Başlamadan önce issue'ya "bunu alıyorum" diye yazın. Böylece iki kişi aynı işi yapmaz.
- Takıldığınız yerde issue altında soru sorun; yarım kalmış bir taslak PR (draft) da memnuniyetle karşılanır.

## Kurallar / Ground rules

1. **Her PR tek bir değişiklik ve testi içersin.** Hata düzeltmesiyse, önce başarısız olan bir test ekleyin.
2. **Sayısal sonuçları sessizce değiştirmeyin.** Mevcut testlerdeki değerler gerçek TÜFE verisine ve TÜİK'in açıkladığı enflasyon oranlarına dayanır. Bir değeri değiştiren PR'da nedenini açıklayın.
3. **Test verisi küçük ve kaynaklı olsun.** `tests/data/` altına eklediğiniz her dosyanın ilk satırında kaynak ve indirme tarihi yazsın (ör. `# TUFE (2003=100), TUIK; via TCMB EVDS series TP.FG.J0, retrieved 2026-12-15`). Lisanslı veya ücretli kaynaklardan veri eklemeyin.
4. **Testler ağa çıkmasın.** EVDS gibi dış servisleri kullanan kodun testlerinde yanıtı taklit edin (mock); gerçek API anahtarı veya istek gerektirmesin.
5. **Yeni bağımlılık eklemeyin**; gerekiyorsa isteğe bağlı (`[project.optional-dependencies]`) olsun ve issue'da önce konuşalım.
6. **Yapay zekâ araçları serbest**, ama gönderdiğiniz kodu anlamış ve çalıştırmış olmalısınız.

## Kod nerede / Where things live

| Dosya | İçerik |
|---|---|
| `src/tms29/core.py` | `adjust` ve `factors`, dönem etiketlerinin aya çevrilmesi |
| `tests/test_core.py` | testler |
| `tests/data/tufe_2003.csv` | gerçek aylık TÜFE (2003=100), Ara 2021 – Oca 2026 |

## PR kontrol listesi / PR checklist

- [ ] `pytest -q --doctest-modules src tests` geçiyor
- [ ] `ruff check src tests` ve `ruff format --check src tests` temiz
- [ ] Davranış değiştiyse README güncellendi
- [ ] PR açıklamasında ilgili issue numarası var (`Closes #12` gibi)

## Sürüm yayınlama (yalnızca bakımcılar)

Bkz. [docs/RELEASING.md](docs/RELEASING.md).
