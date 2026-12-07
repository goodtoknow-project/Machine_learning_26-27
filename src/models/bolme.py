"""Ana bölme: gruplanmış veriyi katmanlı olarak %70 eğitim / %15 doğrulama / %15 test böler.

Kullanım:
    from src.preprocessing.pipeline import build_dataset
    from src.models.bolme import bol
    egitim, dogrulama, test = bol(build_dataset())
"""
from sklearn.model_selection import train_test_split

from src.data import TARGET

from src.preprocessing.pipeline import MODEL_DISI, SECILMEYEN_OZELLIKLER, YENI_OZELLIKLER

RANDOM_STATE = 42


def bol(df, random_state=RANDOM_STATE):
    """Gruplanmış veriyi katmanlı olarak %70 / %15 / %15 böler."""
    egitim, kalan = train_test_split(
        df, test_size=0.30, stratify=df[TARGET], random_state=random_state)
    dogrulama, test = train_test_split(
        kalan, test_size=0.50, stratify=kalan[TARGET], random_state=random_state)
    return egitim, dogrulama, test

def gruplamasiz(egitim):
    """Her satırı grup_buyuklugu kadar tekrarlar: kopyaların hepsi eğitimde kalır.
    Yalnızca eğitim setine uygulanır (temizlik sürümü)."""
    return egitim.loc[egitim.index.repeat(egitim["grup_buyuklugu"])]

def X_y(parca, ozellikler=True, secim=True):
    """Modele girecek sütunları (X) ve hedefi (y) ayırır.
    ozellikler=False ise yeni özellik sütunları da atılır.
    secim=True ise özellik seçiminde elenen sütunlar (SECILMEYEN_OZELLIKLER, bkz. 12) da atılır.
    secim=False yalnızca 12'deki "tüm özellikler" karşılaştırması içindir.
    arrival_date_year yalnızca yil=True ile geldiği için errors="ignore"."""
    at = [TARGET, *MODEL_DISI] + ([] if ozellikler else YENI_OZELLIKLER) + (SECILMEYEN_OZELLIKLER if secim else [])
    at = list(dict.fromkeys(at))   # aynı sütun iki listede de olabilir
    return parca.drop(columns=at, errors="ignore"), parca[TARGET]