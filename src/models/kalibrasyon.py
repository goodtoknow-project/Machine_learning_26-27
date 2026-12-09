"""Olasılık kalibrasyonu: modelin iptal olasılığını gerçek iptal oranına çevirir (bkz. 20).

Final model class_weight="balanced" ile eğitildiği için olasılıkları yukarı kayık. Kalibrasyon
yalnızca ekranda gösterilen yüzde içindir; "iptal / yüksek risk" kararı yine düzeltilmemiş
olasılık ve otelin eşiğiyle verilir.

Yöntem: sigmoid (Platt). Düzeltilmiş olasılık = 1 / (1 + exp(-(a * logit(p) + b))).
a ve b yalnızca eğitimdeki kat dışı tahminlerden, rezervasyon başına ağırlıkla öğrenilir.

    from src.models.kalibrasyon import kalibrasyon_ogren, kalibre_et
    paket["kalibrasyon"] = kalibrasyon_ogren(skor_kat_disi, y_egt, w_egt)
    yuzde = kalibre_et(paket, olasilik)
"""
import numpy as np
from sklearn.linear_model import LogisticRegression


def _logit(p):
    p = np.clip(np.asarray(p, dtype=float), 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


def kalibrasyon_ogren(skor, y, agirlik=None) -> dict:
    """Kat dışı olasılıklardan sigmoid düzeltmenin iki katsayısını (a, b) öğrenir."""
    lr = LogisticRegression(C=np.inf).fit(_logit(skor).reshape(-1, 1), np.asarray(y), sample_weight=agirlik)
    return {"yontem": "sigmoid", "a": float(lr.coef_[0, 0]), "b": float(lr.intercept_[0])}


def kalibre_uygula(kalibrasyon: dict, olasilik):
    """Düzeltilmemiş olasılığa (tek sayı ya da dizi) kalibrasyonu uygular."""
    z = kalibrasyon["a"] * _logit(olasilik) + kalibrasyon["b"]
    sonuc = 1 / (1 + np.exp(-z))
    return float(sonuc) if np.ndim(olasilik) == 0 else sonuc


def kalibre_et(paket: dict, olasilik):
    """Arayüz için: paketteki kalibrasyonla düzeltilmemiş olasılığı gerçek yüzdeye çevirir."""
    return kalibre_uygula(paket["kalibrasyon"], olasilik)