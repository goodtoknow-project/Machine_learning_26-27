"""Karar eşiği seçimi: kat dışı tahminler ve otele göre eşik (bkz. 18).

Eşikler yalnızca eğitim setinden seçilir: eğitim 17'deki 5 kata bölünür, her satır onu görmemiş
bir modelle tahmin edilir (kat dışı tahmin), eşik bu tahminlerde F1'i en yükseltecek şekilde seçilir.
18 ve final model (final_model.py) aynı fonksiyonları kullanır.

    from src.models.esik import kat_numaralari, kat_disi_tahmin, esikleri_sec
    kat_no = kat_numaralari(X_egt, y_egt)
    skor = kat_disi_tahmin(model, X_egt, y_egt, kat_no)
    esikler = esikleri_sec(y_egt, skor, w_egt, otel_egt)["A2"]   # {"City Hotel": ..., "Resort Hotel": ...}
"""
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import Pipeline

from src.models.evaluate import en_iyi_esik, f1_kirilimi
from src.models.hazirlik import on_isleme_kur

OTELLER = ["City Hotel", "Resort Hotel"]
KAT_SAYISI = 5
CV = StratifiedGroupKFold(n_splits=KAT_SAYISI, shuffle=True, random_state=42)   # 17 ile aynı katlar


def model_kur(model, X):
    """Ön işleme + modelden oluşan, henüz eğitilmemiş pipeline."""
    return Pipeline([("on_isleme", on_isleme_kur(X)), ("model", clone(model))])


def kat_numaralari(X, y) -> pd.Series:
    """Her eğitim satırının hangi katta olduğu (0–4). 17'deki cv.split ile aynı katlar."""
    kat_no = pd.Series(-1, index=X.index)
    for k, (_, olc_idx) in enumerate(CV.split(X, y, groups=X.index)):
        kat_no.iloc[olc_idx] = k
    return kat_no


def kat_disi_tahmin(model, X, y, kat_no) -> pd.Series:
    """Her satırın iptal olasılığını, o satırın katını görmemiş bir modelle tahmin eder."""
    skor = pd.Series(np.nan, index=X.index)
    for k in range(KAT_SAYISI):
        egt = kat_no != k
        pipe = model_kur(model, X[egt]).fit(X[egt], y[egt])
        skor[~egt] = pipe.predict_proba(X[~egt])[:, 1]
    return skor


def esikleri_sec(y, skor, w, otel) -> dict:
    """A (tek eşik) ve A2 (otele göre eşik) için {otel: eşik} sözlükleri döndürür.
    F1 rezervasyon başına (w = grup_buyuklugu)."""
    tek = en_iyi_esik(y, skor, agirlik=w)[0]
    return {
        "A":  {o: tek for o in OTELLER},
        "A2": {o: en_iyi_esik(y[otel == o], skor[otel == o], agirlik=w[otel == o])[0] for o in OTELLER},
    }


def olc(y, skor, w, otel, esikler) -> dict:
    """Her satıra kendi otelinin eşiğini uygulayıp Genel, f1_tek, City ve Resort F1'ini döndürür."""
    esik = otel.map(esikler).to_numpy()
    genel = f1_kirilimi(y, skor, w, esik)
    satir = {"Genel": genel["f1"], "f1_tek": genel["f1_tek"]}
    for o in OTELLER:
        m = (otel == o).to_numpy()
        satir[o] = f1_kirilimi(y[m], skor[m], w[m], esik[m])["f1"]
    return satir



ORTA_KAPSAMA = 0.90   # Orta + Yüksek, iptallerin bu kadarını kapsamalı (bkz. 18, bölüm 7)


def risk_sinirlari_sec(y, skor, w, otel, esikler, kapsama=ORTA_KAPSAMA) -> dict:
    """Her otel için risk seviyesi sınırları (düzeltilmemiş olasılık ölçeğinde).

    - yuksek: otelin karar eşiği (esikler); bunun üstü "Yüksek", modelin "iptal" dediği yer.
    - orta:   o oteldeki iptallerin (rezervasyon başına) `kapsama` kadarını Orta ya da Yüksek'e alan
              en yüksek sınır; bunun altı "Düşük".
    Kat dışı tahminlerle kullanılır (eşiklerle aynı tahminler). Döndürür: {otel: {"orta": ..., "yuksek": ...}}
    """
    sinirlar = {}
    for o in OTELLER:
        m = (otel == o) & (y == 1)
        s = np.asarray(skor[m], dtype=float)
        a = np.asarray(w[m], dtype=float)
        sira = np.argsort(-s)                                  # büyükten küçüğe
        birikimli = np.cumsum(a[sira]) / a.sum()               # en yüksek skorlardan başlayarak yakalanan iptal payı
        orta = float(s[sira][np.searchsorted(birikimli, kapsama)])
        sinirlar[o] = {"orta": min(orta, esikler[o]), "yuksek": esikler[o]}
    return sinirlar