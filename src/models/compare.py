"""Skor karşılaştırma tablosu: her model ve her veri adımı için olcu() sonuçları yan yana.

Kullanım:
    from src.models.compare import skor_tablosu, yan_yana

    sonuclar = [
        {"model": "Lojistik regresyon", "veri_adimi": "temizlik", "y_true": y_test, "y_score": y_score},
        {"model": "Random Forest",      "veri_adimi": "temizlik", "y_true": y_test, "y_score": y_score_rf},
        ...
    ]
    tablo = skor_tablosu(sonuclar)        # her satır bir (veri adımı, model) denemesi, tüm metrikler
    yan_yana(tablo, "pr_auc")             # satırlar veri adımı, sütunlar model
    yan_yana(tablo, "pr_auc", referans="temizlik")   # referans adıma göre fark
"""
import pandas as pd

from src.models.evaluate import olcu

METRIKLER = ["roc_auc", "pr_auc", "f1", "precision", "recall"]


def skor_tablosu(sonuclar, esik: float = 0.5) -> pd.DataFrame:
    """Her deneme için olcu() çağırır ve sonuçları tek tabloda toplar.

    sonuclar: her biri model, veri_adimi, y_true, y_score anahtarlarını taşıyan sözlükler.
    Dönen tablonun indeksi (veri_adimi, model); satırlar verildiği sırada kalır.
    """
    satirlar = []
    for s in sonuclar:
        satirlar.append({
            "veri_adimi": s["veri_adimi"],
            "model": s["model"],
            "n_test": len(s["y_true"]),
            **olcu(s["y_true"], s["y_score"], esik),
        })
    if not satirlar:
        raise ValueError("sonuclar boş: en az bir deneme gerekli")

    tablo = pd.DataFrame(satirlar).set_index(["veri_adimi", "model"])
    if tablo.index.duplicated().any():
        tekrar = tablo.index[tablo.index.duplicated()].tolist()
        raise ValueError(f"Aynı (veri_adimi, model) birden fazla kez verildi: {tekrar}")
    return tablo


def yan_yana(tablo: pd.DataFrame, metrik: str = "pr_auc", referans: str | None = None) -> pd.DataFrame:
    """Tek bir metriği satırlarda veri adımı, sütunlarda model olacak şekilde gösterir.

    referans verilirse her hücre, aynı modelin referans veri adımındaki skoruna göre farktır
    (pozitif = o adım skoru artırmış).
    """
    if metrik not in tablo.columns:
        raise ValueError(f"Bilinmeyen metrik: {metrik}. Seçenekler: {METRIKLER}")

    adimlar = list(dict.fromkeys(tablo.index.get_level_values("veri_adimi")))
    modeller = list(dict.fromkeys(tablo.index.get_level_values("model")))
    pivot = tablo[metrik].unstack("model").reindex(index=adimlar, columns=modeller)

    if referans is not None:
        if referans not in pivot.index:
            raise ValueError(f"Referans veri adımı bulunamadı: {referans}. Seçenekler: {adimlar}")
        pivot = pivot - pivot.loc[referans]
    return pivot
