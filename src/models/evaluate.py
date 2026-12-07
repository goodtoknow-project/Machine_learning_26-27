"""Model değerlendirme: metrikler, eşik seçimi ve grafikler.

Tüm modeller bu fonksiyonları kullanır. y_true gerçek etiketler (1 = iptal),
y_score ise modelin iptal olasılığıdır (predict_proba(X)[:, 1]).

Ana metrik F1'dir ve rezervasyon başına ölçülür: gruplanmış veride bir satır birden
fazla aynı rezervasyonu temsil eder, bu yüzden her satır karmaşıklık matrisinde
grup_buyuklugu kadar sayılır. Bunun için fonksiyonlara agirlik=grup_buyuklugu verilir.
agirlik verilmezse her satır bir kez sayılır (satır başına ölçüm).

    from src.models.evaluate import olcu, f1_kirilimi, en_iyi_esik
    w = dogrulama["grup_buyuklugu"]
    esik, _ = en_iyi_esik(y_dog, y_score, agirlik=w)      # eşik yalnızca doğrulamada seçilir
    olcu(y_dog, y_score, esik, agirlik=w)                  # f1, precision, recall, accuracy, roc_auc, pr_auc
    f1_kirilimi(y_dog, y_score, w, esik)                   # ana F1 + yalnızca tek rezervasyon / yalnızca grup F1

Grafikler:
    karisiklik_matrisi_ciz(y_dog, y_score, esik, agirlik=w)   # rezervasyon sayılarıyla karmaşıklık matrisi
    egrileri_karsilastir(sonuclar)                           # birden fazla modelin ROC/PR eğrisi aynı grafikte
    onem = onem_hesapla(model, X_dog, y_dog, agirlik=w)      # permutation importance (ROC-AUC düşüşü)
    onem_ciz(onem)
"""
import re
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)

from src.data import ROOT

FIGURES_DIR = ROOT / "reports" / "figures"

# Grafik renkleri. Modeller bu sırayla renklenir (sıra sabit; renk ayırt edemeyenler için de
# ayrışacak şekilde seçilmiş). Her modele ayrıca farklı bir çizgi türü verilir.
SERI_RENKLERI = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
CIZGI_TURLERI = ["-", "--", "-.", ":"]
METIN_IKINCIL = "#666666"
IZGARA = "#e6e6e6"
REFERANS = "#999999"   # rastgele tahmin çizgileri


def _tr(sayi: float, basamak: int = 3) -> str:
    """Ondalık sayıyı Türkçe yazar: 0.804 -> '0,804'."""
    return f"{sayi:.{basamak}f}".replace(".", ",")


def _eksen_tr(eksen, basamak: int):
    """Eksen sayılarını Türkçe ondalık virgülle gösterir."""
    from matplotlib.ticker import FuncFormatter
    eksen.set_major_formatter(FuncFormatter(lambda v, _: _tr(v, basamak)))


def _eksen_sadelestir(ax):
    """Üst/sağ çerçeveyi kaldırır, ızgarayı ve eksen yazılarını geri planda tutar."""
    for kenar in ("top", "right"):
        ax.spines[kenar].set_visible(False)
    for kenar in ("left", "bottom"):
        ax.spines[kenar].set_color(REFERANS)
    ax.tick_params(colors=METIN_IKINCIL)
    ax.grid(color=IZGARA, linewidth=0.8)
    ax.set_axisbelow(True)


def _hazirla(y_true, y_score, agirlik=None):
    """Girdileri numpy dizisine çevirir ve uzunlukları kontrol eder."""
    y_true = np.asarray(y_true)
    y_score = np.asarray(y_score, dtype=float)
    if len(y_true) != len(y_score):
        raise ValueError(f"y_true ({len(y_true)}) ve y_score ({len(y_score)}) aynı uzunlukta olmalı")
    if agirlik is not None:
        agirlik = np.asarray(agirlik, dtype=float)
        if len(agirlik) != len(y_true):
            raise ValueError(f"agirlik ({len(agirlik)}) ve y_true ({len(y_true)}) aynı uzunlukta olmalı")
        if (agirlik < 0).any():
            raise ValueError("agirlik negatif olamaz")
    return y_true, y_score, agirlik


def olcu(y_true, y_score, esik: float = 0.5, agirlik=None) -> dict:
    """Eşiğe bağlı (F1, precision, recall, accuracy) ve eşikten bağımsız (ROC-AUC, PR-AUC) metrikleri döndürür.

    agirlik: her satırın kaç rezervasyonu temsil ettiği (grup_buyuklugu). Verilirse tüm metrikler
    rezervasyon başına hesaplanır (sklearn'de sample_weight). None ise her satır bir kez sayılır.
    Ana metrik F1'dir; PR-AUC künyede yok, yalnızca ek bilgi.
    """
    y_true, y_score, agirlik = _hazirla(y_true, y_score, agirlik)
    y_pred = (y_score >= esik).astype(int)
    return {
        "esik": esik,
        "f1": f1_score(y_true, y_pred, sample_weight=agirlik, zero_division=0),
        "precision": precision_score(y_true, y_pred, sample_weight=agirlik, zero_division=0),
        "recall": recall_score(y_true, y_pred, sample_weight=agirlik, zero_division=0),
        "accuracy": accuracy_score(y_true, y_pred, sample_weight=agirlik),
        "roc_auc": roc_auc_score(y_true, y_score, sample_weight=agirlik),
        "pr_auc": average_precision_score(y_true, y_score, sample_weight=agirlik),
    }


def f1_kirilimi(y_true, y_score, agirlik, esik: float = 0.5) -> dict:
    """Ana F1'i ve doğrulama setinin iki parçasındaki F1'i döndürür (hepsi rezervasyon başına).

    - f1:      tüm satırlar
    - f1_tek:  yalnızca tek rezervasyonlar (agirlik == 1)
    - f1_grup: yalnızca birden fazla rezervasyonu temsil eden satırlar (agirlik > 1)
    Yüksek ana skorun kolay tahmin edilen büyük gruplardan gelip gelmediğini görmek içindir.
    Bir parçada hiç satır yoksa o değer NaN olur.
    """
    if agirlik is None:
        raise ValueError("f1_kirilimi için agirlik (grup_buyuklugu) gerekli")
    y_true, y_score, agirlik = _hazirla(y_true, y_score, agirlik)
    y_pred = (y_score >= esik).astype(int)

    def _f1(maske):
        if not maske.any():
            return float("nan")
        return f1_score(y_true[maske], y_pred[maske], sample_weight=agirlik[maske], zero_division=0)

    tumu = np.ones(len(y_true), dtype=bool)
    return {"f1": _f1(tumu), "f1_tek": _f1(agirlik == 1), "f1_grup": _f1(agirlik > 1)}


def en_iyi_esik(y_true, y_score, agirlik=None) -> tuple[float, float]:
    """F1'i en yüksek yapan karar eşiğini bulur. (esik, f1) döndürür.

    Yalnızca DOĞRULAMA setinde kullanılmalıdır; test setinde eşik seçilmez.
    agirlik verilirse rezervasyon başına F1'e göre seçer. Bulunan eşik, olcu() ile aynı kuralı
    kullanır: y_score >= esik ise "iptal".
    """
    y_true, y_score, agirlik = _hazirla(y_true, y_score, agirlik)
    precision, recall, esikler = precision_recall_curve(y_true, y_score, sample_weight=agirlik)
    precision, recall = precision[:-1], recall[:-1]   # son nokta (recall=0) bir eşiğe karşılık gelmez
    toplam = precision + recall
    f1 = np.divide(2 * precision * recall, toplam, out=np.zeros_like(toplam), where=toplam > 0)
    i = int(np.argmax(f1))
    return float(esikler[i]), float(f1[i])


def karisiklik_matrisi_ciz(y_true, y_score, esik: float = 0.5, baslik: str = "", agirlik=None):
    """Verilen eşikte karmaşıklık matrisi (confusion matrix) çizer.

    agirlik verilirse hücreler rezervasyon sayısını gösterir (her satır grup_buyuklugu kadar sayılır).
    """
    y_true, y_score, agirlik = _hazirla(y_true, y_score, agirlik)
    y_pred = (y_score >= esik).astype(int)
    cm = confusion_matrix(y_true, y_pred, sample_weight=agirlik)
    cm = np.rint(cm).astype(int)   # ağırlıklar tam sayı (rezervasyon sayısı)
    birim = "rezervasyon" if agirlik is not None else "satır"
    disp = ConfusionMatrixDisplay(cm, display_labels=["Geldi", "İptal"])
    disp.plot(values_format="d", cmap="Blues", colorbar=False)
    for yazi in disp.text_.ravel():   # binlik ayırıcı nokta: 8497 -> 8.497
        yazi.set_text(f"{int(yazi.get_text()):,}".replace(",", "."))
    disp.ax_.set_xlabel("Modelin tahmini")
    disp.ax_.set_ylabel("Gerçekte")
    disp.ax_.set_title(baslik or f"Karmaşıklık matrisi (eşik {_tr(esik, 2)}, {birim} sayısı)")
    return disp.figure_


def egrileri_karsilastir(sonuclar, baslik: str = ""):
    """Birden fazla modelin ROC ve PR eğrilerini aynı grafikte, yan yana çizer.

    sonuclar: skor_tablosu() ile aynı biçimde sözlükler; model, y_true, y_score anahtarları,
      isteğe bağlı agirlik (rezervasyon başına çizim) ve esik (eğri üzerinde nokta olarak işaretlenir).
    Hepsi AYNI doğrulama setinde olmalıdır. Lejantta her modelin ROC-AUC / PR-AUC değeri yazar.
    Gri kesikli çizgiler rastgele tahmini gösterir.
    """
    if not sonuclar:
        raise ValueError("sonuclar boş: en az bir model gerekli")
    if len(sonuclar) > len(SERI_RENKLERI):
        raise ValueError(f"En fazla {len(SERI_RENKLERI)} model çizilebilir")
    if len({len(s["y_true"]) for s in sonuclar}) > 1:
        raise ValueError("Modeller farklı büyüklükte setlerde: hepsi aynı doğrulama setinde olmalı")

    fig, (ax_roc, ax_pr) = plt.subplots(1, 2, figsize=(12, 5))
    for i, s in enumerate(sonuclar):
        y_true, y_score, agirlik = _hazirla(s["y_true"], s["y_score"], s.get("agirlik"))
        stil = {"color": SERI_RENKLERI[i], "ls": CIZGI_TURLERI[i % len(CIZGI_TURLERI)], "lw": 2}

        fpr, tpr, _ = roc_curve(y_true, y_score, sample_weight=agirlik)
        precision, recall, _ = precision_recall_curve(y_true, y_score, sample_weight=agirlik)
        roc_auc = roc_auc_score(y_true, y_score, sample_weight=agirlik)
        pr_auc = average_precision_score(y_true, y_score, sample_weight=agirlik)
        ax_roc.plot(fpr, tpr, label=f"{s['model']} ({_tr(roc_auc)})", **stil)
        ax_pr.plot(recall, precision, label=f"{s['model']} ({_tr(pr_auc)})", **stil)

        if s.get("esik") is not None:   # seçilen eşikte modelin durduğu nokta
            w = np.ones(len(y_true)) if agirlik is None else agirlik
            tahmin = y_score >= s["esik"]
            yakalanan = (w * tahmin * (y_true == 1)).sum() / (w * (y_true == 1)).sum()
            yanlis_alarm = (w * tahmin * (y_true == 0)).sum() / (w * (y_true == 0)).sum()
            isabet = (w * tahmin * (y_true == 1)).sum() / max((w * tahmin).sum(), 1e-12)
            nokta = {"color": SERI_RENKLERI[i], "s": 64, "edgecolors": "white", "linewidths": 2, "zorder": 3}
            ax_roc.scatter(yanlis_alarm, yakalanan, **nokta)
            ax_pr.scatter(yakalanan, isabet, **nokta)

    taban = float(np.average(y_true, weights=agirlik))   # rastgele tahminin precision'ı = iptal oranı
    ax_roc.plot([0, 1], [0, 1], ls=":", color=REFERANS, lw=1.2, label=f"Rastgele ({_tr(0.5)})")
    ax_pr.axhline(taban, ls=":", color=REFERANS, lw=1.2, label=f"Rastgele ({_tr(taban)})")

    ax_roc.set(title="ROC eğrisi (parantez içinde ROC-AUC)",
               xlabel="Yanlış alarm oranı (gelenlerin kaçına \"iptal\" dendi)",
               ylabel="Yakalanan iptal oranı (recall)", xlim=(0, 1), ylim=(0, 1.01))
    ax_pr.set(title="Precision-recall eğrisi (parantez içinde PR-AUC)",
              xlabel="Yakalanan iptal oranı (recall)",
              ylabel="Precision (\"iptal\" denenlerin kaçı iptal)", xlim=(0, 1), ylim=(0, 1.01))
    for ax, yer in ((ax_roc, "lower right"), (ax_pr, "lower left")):
        _eksen_sadelestir(ax)
        _eksen_tr(ax.xaxis, 1)
        _eksen_tr(ax.yaxis, 1)
        ax.legend(loc=yer, frameon=False, fontsize=9)
    if any(s.get("esik") is not None for s in sonuclar):
        fig.text(0.5, -0.02, "Noktalar: her modelin doğrulamada seçilen eşikte durduğu yer.",
                 ha="center", color=METIN_IKINCIL, fontsize=9)
    if baslik:
        fig.suptitle(baslik)
    fig.tight_layout()
    return fig


def egrileri_ciz(y_true, y_score, ad: str = "", agirlik=None):
    """Tek bir modelin ROC ve PR eğrilerini yan yana çizer (egrileri_karsilastir'ın tek modelli hali).

    agirlik verilirse eğriler rezervasyon başına çizilir.
    """
    return egrileri_karsilastir([{"model": ad or "Model", "y_true": y_true,
                                  "y_score": y_score, "agirlik": agirlik}])


def onem_hesapla(model, X, y, agirlik=None, n_repeats: int = 5, random_state: int = 42) -> pd.DataFrame:
    """Permutation importance: her sütun tek tek karıştırılınca ROC-AUC ne kadar düşüyor?

    model: eğitilmiş model ya da Pipeline (X'i one-hot'tan ÖNCEKİ haliyle alır, böylece önem
      asıl sütunlar için hesaplanır). X, y: DOĞRULAMA seti (eğitim değil).
    agirlik verilirse ROC-AUC rezervasyon başına hesaplanır.
    Karıştırma n_repeats kez tekrarlanır; 'onem' ortalama düşüş, 'std' tekrarlar arası oynaklık.
    Skor olarak ROC-AUC kullanılır: tek bir eşiğe bağlı olmadığı için F1'den daha kararlıdır.
    """
    from sklearn.inspection import permutation_importance

    sonuc = permutation_importance(model, X, y, scoring="roc_auc", n_repeats=n_repeats,
                                   random_state=random_state, sample_weight=agirlik)
    return (pd.DataFrame({"sutun": X.columns, "onem": sonuc.importances_mean, "std": sonuc.importances_std})
            .sort_values("onem", ascending=False).reset_index(drop=True))


def onem_ciz(onem: pd.DataFrame, baslik: str = "", ilk_n: int | None = None):
    """onem_hesapla() sonucunu yatay çubuklarla çizer: en önemli sütun en üstte.

    Çubuk = ortalama ROC-AUC düşüşü, ince çizgi = tekrarlar arası oynaklık (± std).
    ilk_n verilirse yalnızca en önemli ilk_n sütun çizilir.
    """
    t = onem.head(ilk_n) if ilk_n else onem
    t = t.iloc[::-1]   # barh alttan çizer: en önemli üstte kalsın
    fig, ax = plt.subplots(figsize=(8, 0.32 * len(t) + 1.2))
    ax.barh(t["sutun"], t["onem"], color=SERI_RENKLERI[0], height=0.7,
            xerr=t["std"], error_kw={"ecolor": METIN_IKINCIL, "elinewidth": 1, "capsize": 0})
    ax.axvline(0, color=REFERANS, lw=1)
    _eksen_sadelestir(ax)
    ax.grid(axis="y", visible=False)
    _eksen_tr(ax.xaxis, 2)
    ax.set_xlabel("ROC-AUC düşüşü (sütun karıştırılınca)")
    ax.set_title(baslik or "Öznitelik önemi (permutation importance)")
    fig.tight_layout()
    return fig


def _dosya_adi(ad: str) -> str:
    """Model adını dosya adına çevirir: 'Lojistik regresyon / ham' -> 'lojistik_regresyon_ham'."""
    return re.sub(r"\W+", "_", ad.lower()).strip("_")


def grafikleri_kaydet(y_true, y_score, ad: str, esik: float = 0.5,
                      klasor: Path | str = FIGURES_DIR, goster: bool = False,
                      agirlik=None) -> list[Path]:
    """Bir modelin karmaşıklık matrisi ve ROC/PR grafiklerini çizip klasöre PNG olarak kaydeder.

    Dosyalar: <ad>_karisiklik.png ve <ad>_roc_pr.png. Kaydedilen dosyaların yollarını döndürür.
    goster=False iken figürler kapatılır (notebook'ta ekrana basılmaz).
    agirlik verilirse grafikler rezervasyon başına çizilir.
    """
    klasor = Path(klasor)
    klasor.mkdir(parents=True, exist_ok=True)
    temel = _dosya_adi(ad)
    birim = "rezervasyon" if agirlik is not None else "satır"

    figurler = {
        f"{temel}_karisiklik.png": karisiklik_matrisi_ciz(
            y_true, y_score, esik, baslik=f"{ad} - karmaşıklık matrisi (eşik={esik:.2f}, {birim} sayısı)",
            agirlik=agirlik),
        f"{temel}_roc_pr.png": egrileri_ciz(y_true, y_score, ad, agirlik=agirlik),
    }

    yollar = []
    for dosya, fig in figurler.items():
        yol = klasor / dosya
        fig.savefig(yol, dpi=200, bbox_inches="tight")
        yollar.append(yol)
        if goster:
            plt.show()
        else:
            plt.close(fig)
    return yollar
