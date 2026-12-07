"""Modeller için ortak hazırlık: veri + bölme + adr_oran ve ön işleme.

Kullanım:
    from src.models.hazirlik import veri_hazirla, on_isleme_kur
    egitim, dogrulama, test = veri_hazirla()
"""
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.models.bolme import bol
from src.preprocessing.features import adr_ortalamalarini_ogren, add_adr_oran
from src.preprocessing.pipeline import build_dataset


def veri_hazirla():
    """Veriyi alır, böler, adr_oran'ı yalnızca eğitimden öğrenip üç parçaya ekler."""
    egitim, dogrulama, test = bol(build_dataset())
    ortalamalar = adr_ortalamalarini_ogren(egitim)
    return (add_adr_oran(egitim, ortalamalar),
            add_adr_oran(dogrulama, ortalamalar),
            add_adr_oran(test, ortalamalar))


def on_isleme_kur(X):
    """X'in sütun türlerine göre ön işleme kurar: kategoriklere one-hot, sayısallara ölçekleme."""
    kategorik = X.select_dtypes(include="str").columns.tolist()
    sayisal = X.select_dtypes(include="number").columns.tolist()
    return ColumnTransformer([
        ("kategorik", OneHotEncoder(handle_unknown="ignore"), kategorik),
        ("sayisal", StandardScaler(), sayisal),
    ])