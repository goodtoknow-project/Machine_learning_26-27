"""GEÇİCİ model: arayüzü gerçek model hazır olana kadar çalıştırmak için.

Model ekibinin modeli hazır olunca bu dosya silinir ve app/tahmin.py gerçek modeli yükler.

Çalıştırma (proje kökünden):
    python app/gecici_model.py
Çıktı: models/gecici_model.joblib  (models/ klasörü .gitignore'da, dosya GitHub'a gitmez)
"""
import contextlib
import io
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.data import TARGET, load_raw
from src.models.evaluate import olcu
from src.preprocessing.data_quality import clean_invalid_records
from src.preprocessing.leakage import LEAKAGE_DROP_COLS
from src.preprocessing.missing import handle_missing

MODEL_YOLU = ROOT / "models" / "gecici_model.joblib"
EGITIM_YILLARI = [2015, 2016]
TEST_YILI = 2017

KATEGORIK = ["hotel", "arrival_date_month", "meal", "market_segment", "distribution_channel",
             "reserved_room_type", "deposit_type", "customer_type"]
SAYISAL = ["lead_time", "arrival_date_week_number", "arrival_date_day_of_month",
           "stays_in_weekend_nights", "stays_in_week_nights", "adults", "children", "babies",
           "is_repeated_guest", "previous_cancellations", "previous_bookings_not_canceled",
           "days_in_waiting_list", "adr", "has_agent"]
OZELLIKLER = KATEGORIK + SAYISAL


def _temiz_veri():
    # handle_missing sonunda "✓" yazdırıyor; Windows terminalinde (cp1254) bu hata verir.
    with contextlib.redirect_stdout(io.StringIO()):
        return handle_missing(clean_invalid_records(load_raw()))


def egit_ve_kaydet(yol: Path = MODEL_YOLU) -> dict:
    """Geçici modeli eğitir, 2017 verisinde ölçer ve kaydeder. Kaydedilen sözlüğü döndürür."""
    df = _temiz_veri()
    egitim = df[df["arrival_date_year"].isin(EGITIM_YILLARI)]
    test = df[df["arrival_date_year"] == TEST_YILI]

    # Bölme yapıldı; sızıntılı sütunlar artık atılabilir.
    X_egitim = egitim.drop(columns=LEAKAGE_DROP_COLS)[OZELLIKLER]
    X_test = test.drop(columns=LEAKAGE_DROP_COLS)[OZELLIKLER]
    y_egitim, y_test = egitim[TARGET], test[TARGET]

    on_isleme = ColumnTransformer([
        ("kat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), KATEGORIK),
        ("say", StandardScaler(), SAYISAL),
    ])
    pipeline = Pipeline([
        ("on_isleme", on_isleme),
        ("model", LogisticRegression(max_iter=2000)),
    ])
    pipeline.fit(X_egitim, y_egitim)

    # Gerekçe için: dönüştürülmüş her sütunun hangi orijinal sütundan geldiği ve
    # tipik rezervasyonun dönüştürülmüş hali (en sık kategori, ortanca sayı).
    kodlayici = pipeline.named_steps["on_isleme"].named_transformers_["kat"]
    kaynak = [kol for kol, kat in zip(KATEGORIK, kodlayici.categories_) for _ in kat] + SAYISAL
    tipik = {**{k: X_egitim[k].mode()[0] for k in KATEGORIK},
             **{k: X_egitim[k].median() for k in SAYISAL}}
    tipik_rezervasyon = np.asarray(
        pipeline.named_steps["on_isleme"].transform(pd.DataFrame([tipik])[OZELLIKLER]))[0]

    paket = {
        "pipeline": pipeline,
        "ozellikler": OZELLIKLER,
        "ozellik_kaynagi": kaynak,
        "tipik_rezervasyon": tipik_rezervasyon,
        "test_skoru": olcu(y_test, pipeline.predict_proba(X_test)[:, 1]),
        "egitim_satir": len(X_egitim),
        "test_satir": len(X_test),
        "aciklama": "GEÇİCİ lojistik regresyon (2015–2016 eğitim, 2017 test)",
        "olusturma": datetime.now().isoformat(timespec="seconds"),
    }
    yol.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(paket, yol)
    return paket


if __name__ == "__main__":
    paket = egit_ve_kaydet()
    print(f"Kaydedildi: {MODEL_YOLU}")
    print(f"Eğitim: {paket['egitim_satir']:,} satır  Test (2017): {paket['test_satir']:,} satır")
    for ad, deger in paket["test_skoru"].items():
        print(f"  {ad}: {deger:.3f}")
