"""Ek deney: zamana göre bölme (2015–2016 eğitim -> 2017 test).

Ana deney katmanlı 70/15/15 bölmedir (bolme.py). Bu ek deney, modelin geçmişten öğrenip
gelecekteki rezervasyonları ne kadar iyi tahmin ettiğini ölçer.

Kurallar:
- En sonda yapılır. Ana deneyde seçilen TARİF (model türü, veri sürümü, hiperparametreler,
  eşik) aynen taşınır; model 2015–2016'da sıfırdan eğitilir, 2017'de BİR KEZ ölçülür.
  Bu deneyde ayar yapılmaz (eşik dahil).
- adr_oran yalnızca 2015–2016 eğitiminden öğrenilir.
- Ölçüm rezervasyon başınadır (agirlik = grup_buyuklugu), evaluate.py ile.
- Veride 2017 yalnızca Ocak–Ağustos aylarını içerir: test tarafında sonbahar ve kış yok.

Kullanım:
    from src.preprocessing.pipeline import build_dataset
    from src.models.zaman import zaman_deneyi
    from src.models.compare import skor_tablosu

    df = build_dataset(yil=True)
    sonuc = zaman_deneyi(model_kur, esik=0.33, surum="gruplanmis+ozellik", ad="Lojistik regresyon", df=df)
    skor_tablosu([sonuc])

model_kur: eğitim X'ini alıp EĞİTİLMEMİŞ bir model döndüren fonksiyon
(ör. sütunlara göre ColumnTransformer kuran bir Pipeline).
"""
from src.preprocessing.features import adr_ortalamalarini_ogren, add_adr_oran
from src.preprocessing.pipeline import build_dataset
from src.models.bolme import X_y, gruplamasiz

EGITIM_YILLARI = (2015, 2016)
TEST_YILI = 2017
SURUMLER = ("temizlik", "gruplanmis", "gruplanmis+ozellik")


def zaman_bol(df):
    """build_dataset(yil=True) çıktısını 2015–2016 eğitim ve 2017 test olarak ayırır.

    adr_oran eğitimden öğrenilip iki parçaya da eklenir.
    """
    if "arrival_date_year" not in df.columns:
        raise ValueError("Yıl sütunu yok: veriyi build_dataset(yil=True) ile alın.")

    yil = df["arrival_date_year"]
    egitim = df[yil.isin(EGITIM_YILLARI)]
    test = df[yil == TEST_YILI]
    if len(egitim) + len(test) != len(df):
        raise ValueError(f"Beklenmeyen yıl var: {sorted(yil.unique())}")

    ortalamalar = adr_ortalamalarini_ogren(egitim)   # yalnızca 2015–2016
    return add_adr_oran(egitim, ortalamalar), add_adr_oran(test, ortalamalar)


def zaman_deneyi(model_kur, esik, surum="gruplanmis+ozellik", ad="model", df=None, agirlik_adi=None):
    """Tarifi 2015–2016'da eğitir, 2017'de tahmin eder; skor_tablosu() için bir sözlük döndürür.

    esik:        ana deneyde seçilen eşik (burada yeniden seçilmez). Tek sayı ya da otele göre eşik için
                 {"City Hotel": ..., "Resort Hotel": ...}; sözlükte her test satırına kendi otelinin eşiği uygulanır.
    surum:       "temizlik", "gruplanmis" ya da "gruplanmis+ozellik".
    agirlik_adi: tarif ağırlıklı eğitim içeriyorsa fit parametresinin adı
                 (ör. Pipeline için "model__sample_weight"); eğitimde grup_buyuklugu verilir.
    Dönen sözlükte model ve 2017 tahminleri de bulunur ("egitilmis_model").
    """
    if surum not in SURUMLER:
        raise ValueError(f"surum şunlardan biri olmalı: {SURUMLER}")
    if df is None:
        df = build_dataset(yil=True)

    egitim, test = zaman_bol(df)
    if surum == "temizlik":
        egitim = gruplamasiz(egitim)   # kopyalar geri açılır (yalnızca eğitimde)
    ozellikler = surum == "gruplanmis+ozellik"

    X_egt, y_egt = X_y(egitim, ozellikler=ozellikler)
    X_test, y_test = X_y(test, ozellikler=ozellikler)

    model = model_kur(X_egt)
    fit_parametreleri = {agirlik_adi: egitim["grup_buyuklugu"]} if agirlik_adi else {}
    model.fit(X_egt, y_egt, **fit_parametreleri)

    if isinstance(esik, dict):   # otele göre eşik (18, A2): satır başına eşik dizisi
        esik = test["hotel"].map(esik).to_numpy()

    return {
        "model": ad,
        "veri_adimi": f"{surum} (2015-16 -> 2017)",
        "y_true": y_test,
        "y_score": model.predict_proba(X_test)[:, 1],
        "agirlik": test["grup_buyuklugu"],
        "esik": esik,
        "egitilmis_model": model,
    }
