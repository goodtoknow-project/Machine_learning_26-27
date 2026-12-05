"""Ana bölme: gruplanmış veriyi katmanlı olarak %70 eğitim / %15 doğrulama / %15 test böler.

Kullanım:
    from src.preprocessing.pipeline import build_dataset
    from src.models.bolme import bol
    egitim, dogrulama, test = bol(build_dataset())
"""
from sklearn.model_selection import train_test_split

from src.data import TARGET

RANDOM_STATE = 42


def bol(df, random_state=RANDOM_STATE):
    """Gruplanmış veriyi katmanlı olarak %70 / %15 / %15 böler."""
    egitim, kalan = train_test_split(
        df, test_size=0.30, stratify=df[TARGET], random_state=random_state)
    dogrulama, test = train_test_split(
        kalan, test_size=0.50, stratify=kalan[TARGET], random_state=random_state)
    return egitim, dogrulama, test