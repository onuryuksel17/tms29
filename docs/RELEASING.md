# Sürüm yayınlama

PyPI'a yayın, GitHub Actions ve **trusted publishing** (OIDC) ile yapılır. Hiçbir yerde API token'ı saklanmaz.

## Tek seferlik kurulum

1. **PyPI'da bekleyen yayıncı (pending publisher) ekleyin.** <https://pypi.org/manage/account/publishing/> adresinde "Add a new pending publisher" → GitHub:
   - PyPI Project Name: `tms29`
   - Owner: `onuryuksel17`
   - Repository name: `tms29`
   - Workflow name: `publish.yml`
   - Environment name: `pypi`
2. **GitHub'da `pypi` ortamını oluşturun.** Repo → Settings → Environments → New environment → `pypi`. İsterseniz "Required reviewers" ekleyerek her yayını elle onaylayın.

İlk başarılı yayından sonra bekleyen yayıncı kalıcı yayıncıya dönüşür ve proje PyPI'da sizin adınıza açılır.

## Her sürümde

1. `pyproject.toml` ve `src/tms29/__init__.py` içindeki sürümü yükseltin (ikisi aynı olmalı).
2. Değişikliği `main`'e alın; `tests` iş akışının yeşil olduğunu görün.
3. GitHub → Releases → "Draft a new release" → etiket `v<sürüm>` (ör. `v0.1.0`) → Publish.
4. `publish` iş akışı testleri çalıştırır, etiketin sürümle eşleştiğini kontrol eder, paketi derler ve PyPI'a yükler.
