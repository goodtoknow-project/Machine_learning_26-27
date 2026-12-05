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
"""
import re
from pathlib import Path

import numpy as np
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
    """Verilen eşikte confusion matrix çizer.

    agirlik verilirse hücreler rezervasyon sayısını gösterir (her satır grup_buyuklugu kadar sayılır).
    """
    y_true, y_score, agirlik = _hazirla(y_true, y_score, agirlik)
    y_pred = (y_score >= esik).astype(int)
    cm = confusion_matrix(y_true, y_pred, sample_weight=agirlik)
    cm = np.rint(cm).astype(int)   # ağırlıklar tam sayı (rezervasyon sayısı)
    birim = "rezervasyon" if agirlik is not None else "satır"
    disp = ConfusionMatrixDisplay(cm, display_labels=["İptal yok", "İptal"])
    disp.plot(values_format="d")
    disp.ax_.set_title(baslik or f"Confusion matrix (eşik={esik:.2f}, {birim} sayısı)")
    return disp.figure_


def egrileri_ciz(y_true, y_score, ad: str = "", agirlik=None):
    """ROC ve PR eğrilerini yan yana çizer. PR'da kesikli çizgi, rastgele tahminin taban değeridir.

    agirlik verilirse eğriler rezervasyon başına çizilir.
    """
    y_true, y_score, agirlik = _hazirla(y_true, y_score, agirlik)
    fpr, tpr, _ = roc_curve(y_true, y_score, sample_weight=agirlik)
    precision, recall, _ = precision_recall_curve(y_true, y_score, sample_weight=agirlik)
    taban = float(np.average(y_true, weights=agirlik))

    fig, (ax_roc, ax_pr) = plt.subplots(1, 2, figsize=(11, 4.5))
    ax_roc.plot(fpr, tpr, label=ad)
    ax_roc.plot([0, 1], [0, 1], "--", color="gray")
    ax_roc.set(title=f"ROC - {ad}", xlabel="Yanlış pozitif oranı", ylabel="Doğru pozitif oranı")

    ax_pr.plot(recall, precision, label=ad)
    ax_pr.axhline(taban, ls="--", color="gray")
    ax_pr.set(title=f"PR - {ad}", xlabel="Recall", ylabel="Precision")

    fig.tight_layout()
    return fig


def _dosya_adi(ad: str) -> str:
    """Model adını dosya adına çevirir: 'Lojistik regresyon / ham' -> 'lojistik_regresyon_ham'."""
    return re.sub(r"\W+", "_", ad.lower()).strip("_")


def grafikleri_kaydet(y_true, y_score, ad: str, esik: float = 0.5,
                      klasor: Path | str = FIGURES_DIR, goster: bool = False,
                      agirlik=None) -> list[Path]:
    """Bir modelin confusion matrix ve ROC/PR grafiklerini çizip klasöre PNG olarak kaydeder.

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
            y_true, y_score, esik, baslik=f"{ad} - confusion matrix (eşik={esik:.2f}, {birim} sayısı)",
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
