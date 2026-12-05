"""Skor karşılaştırma tablosu: her model ve her veri sürümü için olcu() sonuçları yan yana.

Bütün denemeler AYNI doğrulama setinde ölçülmelidir; aksi halde skorlar karşılaştırılamaz.
Ana metrik F1'dir ve rezervasyon başına ölçülür: her denemeye agirlik=grup_buyuklugu verilir.

Kullanım:
    from src.models.compare import skor_tablosu, yan_yana

    w = dogrulama["grup_buyuklugu"]
    sonuclar = [
        {"model": "Lojistik regresyon", "veri_adimi": "temizlik",   "y_true": y_dog, "y_score": s1, "agirlik": w},
        {"model": "Lojistik regresyon", "veri_adimi": "gruplanmis", "y_true": y_dog, "y_score": s2, "agirlik": w},
        {"model": "Random Forest",      "veri_adimi": "temizlik",   "y_true": y_dog, "y_score": s3, "agirlik": w,
         "esik": 0.42},   # isteğe bağlı: bu deneme için doğrulamada seçilen eşik
        ...
    ]
    tablo = skor_tablosu(sonuclar)       # her satır bir (veri sürümü, model) denemesi, tüm metrikler
    yan_yana(tablo)                      # F1: satırlar veri sürümü, sütunlar model
    yan_yana(tablo, "f1_tek")            # yalnızca tek rezervasyonlardaki F1
    yan_yana(tablo, referans="temizlik") # temizlik sürümüne göre fark
"""
import warnings

import pandas as pd

from src.models.evaluate import f1_kirilimi, olcu

METRIKLER = ["f1", "precision", "recall", "accuracy", "roc_auc", "pr_auc"]
KIRILIM = ["f1_tek", "f1_grup"]   # yalnızca agirlik verilen denemelerde


def skor_tablosu(sonuclar, esik: float = 0.5) -> pd.DataFrame:
    """Her deneme için olcu() (ve agirlik varsa f1_kirilimi()) çağırır, sonuçları tek tabloda toplar.

    sonuclar: her biri model, veri_adimi, y_true, y_score anahtarlarını taşıyan sözlükler.
      İsteğe bağlı: agirlik (grup_buyuklugu; verilirse rezervasyon başına ölçülür),
      esik (bu denemenin eşiği; verilmezse fonksiyonun esik değeri kullanılır).
    Ya bütün denemelere agirlik verilir ya hiçbirine: ağırlıklı ve ağırlıksız skorlar karşılaştırılamaz.
    Dönen tablonun indeksi (veri_adimi, model); satırlar verildiği sırada kalır.
    """
    if not sonuclar:
        raise ValueError("sonuclar boş: en az bir deneme gerekli")

    agirlikli = [s.get("agirlik") is not None for s in sonuclar]
    if any(agirlikli) and not all(agirlikli):
        raise ValueError("Bazı denemelerde agirlik var, bazılarında yok: "
                         "ya hepsi rezervasyon başına ya hepsi satır başına ölçülmeli")

    satirlar = []
    for s in sonuclar:
        agirlik = s.get("agirlik")
        e = s.get("esik", esik)
        satir = {
            "veri_adimi": s["veri_adimi"],
            "model": s["model"],
            "n_satir": len(s["y_true"]),
            "n_rezervasyon": int(round(sum(agirlik))) if agirlik is not None else len(s["y_true"]),
            **olcu(s["y_true"], s["y_score"], e, agirlik=agirlik),
        }
        if agirlik is not None:
            kirilim = f1_kirilimi(s["y_true"], s["y_score"], agirlik, e)
            satir.update({k: kirilim[k] for k in KIRILIM})
        satirlar.append(satir)

    tablo = pd.DataFrame(satirlar).set_index(["veri_adimi", "model"])
    if tablo.index.duplicated().any():
        tekrar = tablo.index[tablo.index.duplicated()].tolist()
        raise ValueError(f"Aynı (veri_adimi, model) birden fazla kez verildi: {tekrar}")
    if tablo["n_rezervasyon"].nunique() > 1 or tablo["n_satir"].nunique() > 1:
        warnings.warn("Denemeler farklı büyüklükte setlerde ölçülmüş; skorlar aynı doğrulama "
                      "setinde ölçülmediyse karşılaştırılamaz.", stacklevel=2)
    return tablo


def yan_yana(tablo: pd.DataFrame, metrik: str = "f1", referans: str | None = None) -> pd.DataFrame:
    """Tek bir metriği satırlarda veri sürümü, sütunlarda model olacak şekilde gösterir.

    Varsayılan metrik F1 (ana metrik). referans verilirse her hücre, aynı modelin referans
    veri sürümündeki skoruna göre farktır (pozitif = o sürüm skoru artırmış).
    """
    secenekler = [m for m in METRIKLER + KIRILIM if m in tablo.columns]
    if metrik not in secenekler:
        raise ValueError(f"Bilinmeyen metrik: {metrik}. Seçenekler: {secenekler}")

    adimlar = list(dict.fromkeys(tablo.index.get_level_values("veri_adimi")))
    modeller = list(dict.fromkeys(tablo.index.get_level_values("model")))
    pivot = tablo[metrik].unstack("model").reindex(index=adimlar, columns=modeller)

    if referans is not None:
        if referans not in pivot.index:
            raise ValueError(f"Referans veri sürümü bulunamadı: {referans}. Seçenekler: {adimlar}")
        pivot = pivot - pivot.loc[referans]
    return pivot
