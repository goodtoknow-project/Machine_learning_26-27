"""Model değerlendirme: metrikler ve grafikler.

Tüm modeller bu fonksiyonları kullanır. y_true gerçek etiketler (1 = iptal),
y_score ise modelin iptal olasılığıdır (predict_proba(X)[:, 1]).
"""
import numpy as np
import matplotlib.pyplot as plt
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)


def olcu(y_true, y_score, esik: float = 0.5) -> dict:
    """Eşikten bağımsız (ROC-AUC, PR-AUC) ve eşiğe bağlı (F1, precision, recall) metrikleri döndürür."""
    y_true = np.asarray(y_true)
    y_score = np.asarray(y_score)
    y_pred = (y_score >= esik).astype(int)
    return {
        "esik": esik,
        "roc_auc": roc_auc_score(y_true, y_score),
        "pr_auc": average_precision_score(y_true, y_score),
        "f1": f1_score(y_true, y_pred),
        "precision": precision_score(y_true, y_pred, zero_division=0),
        "recall": recall_score(y_true, y_pred, zero_division=0),
    }


def karisiklik_matrisi_ciz(y_true, y_score, esik: float = 0.5, baslik: str = ""):
    """Verilen eşikte confusion matrix çizer."""
    y_pred = (np.asarray(y_score) >= esik).astype(int)
    cm = confusion_matrix(y_true, y_pred)
    disp = ConfusionMatrixDisplay(cm, display_labels=["İptal yok", "İptal"])
    disp.plot(values_format="d")
    disp.ax_.set_title(baslik or f"Confusion matrix (eşik={esik})")
    return disp.figure_


def egrileri_ciz(y_true, y_score, ad: str = ""):
    """ROC ve PR eğrilerini yan yana çizer. PR'da kesikli çizgi, rastgele tahminin taban değeridir."""
    fpr, tpr, _ = roc_curve(y_true, y_score)
    precision, recall, _ = precision_recall_curve(y_true, y_score)
    taban = float(np.mean(np.asarray(y_true)))

    fig, (ax_roc, ax_pr) = plt.subplots(1, 2, figsize=(11, 4.5))
    ax_roc.plot(fpr, tpr, label=ad)
    ax_roc.plot([0, 1], [0, 1], "--", color="gray")
    ax_roc.set(title=f"ROC - {ad}", xlabel="Yanlış pozitif oranı", ylabel="Doğru pozitif oranı")

    ax_pr.plot(recall, precision, label=ad)
    ax_pr.axhline(taban, ls="--", color="gray")
    ax_pr.set(title=f"PR - {ad}", xlabel="Recall", ylabel="Precision")

    fig.tight_layout()
    return fig
