"""Final model: eğitir, eşikleri seçer, doğrulamada ölçer ve kaydeder.

Model, 17'deki hiperparametre aramasının sonucudur. Eşikler 18'deki gibi eğitimdeki kat dışı
tahminlerden seçilir (doğrulama ve test seti eşik seçimine girmez).

Çalıştırma (proje kökünden):
    python -m src.models.final_model
Çıktı: models/final_model.joblib  (models/ klasörü .gitignore'da, dosya GitHub'a gitmez)

Kaydedilen sözlük (paket):
    pipeline          eğitilmiş ön işleme + model (predict_proba ile iptal olasılığı)
    ozellikler        modelin beklediği 28 sütun, bu sırayla
    esikler           {"City Hotel": eşik, "Resort Hotel": eşik}; olasılık >= eşik ise "iptal"
    adr_ortalamalari  adr_oran için eğitimden öğrenilen ortalamalar (add_adr_oran'a verilir)
    risk_sinirlari    {otel: {"orta": ..., "yuksek": ...}} düzeltilmemiş olasılık ölçeğinde; yuksek = eşik,
                      orta = iptallerin %90'ını Orta ya da Yüksek'e alan sınır (bkz. esik.risk_sinirlari_sec, 18 bölüm 7)
    dogrulama_skoru   doğrulama setinde F1 (Genel, f1_tek, City, Resort), ROC-AUC, PR-AUC
    kalibrasyon       ekranda gösterilecek yüzde için sigmoid düzeltme {yontem, a, b}; kalibre_et(paket, olasilik) ile
                      kullanılır (bkz. src/models/kalibrasyon.py, 20). Eşik kararı düzeltilmemiş olasılıkla verilir.
    kalibrasyon_skoru doğrulamada Brier skoru, düzeltmeden önce ve sonra
    model_adi, otele_esik, aciklama, olusturma, egitim_satir, dogrulama_satir
"""
import contextlib
import io
from datetime import datetime

import joblib
from lightgbm import LGBMClassifier
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score

from src.data import ROOT
from src.models.bolme import X_y
from src.models.esik import esikleri_sec, kat_disi_tahmin, kat_numaralari, model_kur, olc, risk_sinirlari_sec
from src.models.hazirlik import veri_hazirla
from src.models.kalibrasyon import kalibrasyon_ogren, kalibre_uygula
from src.preprocessing.features import adr_ortalamalarini_ogren

MODEL_YOLU = ROOT / "models" / "final_model.joblib"

# Final model (17, Adım 4). Başka bir model seçilirse yalnızca bu iki satır değişir.
FINAL_MODEL_ADI = "Ayarlı LightGBM (17, deneme 9)"
FINAL_MODEL = LGBMClassifier(n_estimators=844, learning_rate=0.05, num_leaves=15, min_child_samples=20,
                             subsample=0.7, subsample_freq=1, colsample_bytree=0.6, reg_lambda=5,
                             class_weight="balanced", random_state=42, n_jobs=-1, verbose=-1)

# True: her otelin kendi eşiği (18'deki A2). False: iki otele tek eşik (A).
OTELE_ESIK = True


def egit_ve_kaydet(yol=MODEL_YOLU) -> dict:
    """Final modeli eğitir, eşikleri seçer, doğrulamada ölçer ve kaydeder. Kaydedilen sözlüğü döndürür."""
    # veri_hazirla kontrol sonunda "✓" yazdırıyor; Windows terminalinde (cp1254) bu hata verebilir.
    with contextlib.redirect_stdout(io.StringIO()):
        egitim, dogrulama, _ = veri_hazirla()          # test seti burada kullanılmıyor
    X_egt, y_egt = X_y(egitim)
    w_egt, otel_egt = egitim["grup_buyuklugu"], egitim["hotel"]
    X_dog, y_dog = X_y(dogrulama)
    w_dog, otel_dog = dogrulama["grup_buyuklugu"], dogrulama["hotel"]

    # 1. Eşikler: eğitimdeki kat dışı tahminlerden
    kat_no = kat_numaralari(X_egt, y_egt)
    skor_kat_disi = kat_disi_tahmin(FINAL_MODEL, X_egt, y_egt, kat_no)
    esikler = esikleri_sec(y_egt, skor_kat_disi, w_egt, otel_egt)["A2" if OTELE_ESIK else "A"]
    risk_sinirlari = risk_sinirlari_sec(y_egt, skor_kat_disi, w_egt, otel_egt, esikler)

    # 1b. Kalibrasyon: aynı kat dışı tahminlerden (yalnızca ekrandaki yüzde için, bkz. 20)
    kalibrasyon = kalibrasyon_ogren(skor_kat_disi, y_egt, w_egt)

    # 2. Model: eğitim setinin tamamıyla
    pipeline = model_kur(FINAL_MODEL, X_egt).fit(X_egt, y_egt)

    # 3. Doğrulamada ölçüm (bilgi için; eşik burada seçilmiyor)
    skor_dog = pipeline.predict_proba(X_dog)[:, 1]
    dogrulama_skoru = {
        **olc(y_dog, skor_dog, w_dog, otel_dog, esikler),
        "roc_auc": roc_auc_score(y_dog, skor_dog, sample_weight=w_dog),
        "pr_auc": average_precision_score(y_dog, skor_dog, sample_weight=w_dog),
    }
    kalibrasyon_skoru = {
        "brier_once": brier_score_loss(y_dog, skor_dog, sample_weight=w_dog),
        "brier_sonra": brier_score_loss(y_dog, kalibre_uygula(kalibrasyon, skor_dog), sample_weight=w_dog),
    }

    paket = {
        "pipeline": pipeline,
        "ozellikler": list(X_egt.columns),
        "esikler": esikler,
        "risk_sinirlari": risk_sinirlari,
        "adr_ortalamalari": adr_ortalamalarini_ogren(egitim),   # veri_hazirla'daki ile aynı
        "dogrulama_skoru": dogrulama_skoru,
        "kalibrasyon": kalibrasyon,
        "kalibrasyon_skoru": kalibrasyon_skoru,
        "model_adi": FINAL_MODEL_ADI,
        "otele_esik": OTELE_ESIK,
        "aciklama": f"{FINAL_MODEL_ADI}, {'otele göre eşik' if OTELE_ESIK else 'tek eşik'}",
        "olusturma": datetime.now().isoformat(timespec="seconds"),
        "egitim_satir": len(X_egt),
        "dogrulama_satir": len(X_dog),
    }
    yol.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(paket, yol)
    return paket


if __name__ == "__main__":
    paket = egit_ve_kaydet()
    print(f"Kaydedildi: {MODEL_YOLU}")
    print(f"Model: {paket['aciklama']}")
    print(f"Eğitim: {paket['egitim_satir']:,} satır, doğrulama: {paket['dogrulama_satir']:,} satır, "
          f"{len(paket['ozellikler'])} sütun")
    print("Eşikler:", {o: round(e, 3) for o, e in paket["esikler"].items()})
    print("Risk sınırları (orta, yüksek):",
          {o: (round(s["orta"], 3), round(s["yuksek"], 3)) for o, s in paket["risk_sinirlari"].items()})
    print("Doğrulama:", {ad: round(d, 3) for ad, d in paket["dogrulama_skoru"].items()})
    print("Kalibrasyon:", {ad: (round(d, 3) if isinstance(d, float) else d) for ad, d in paket["kalibrasyon"].items()})
    print("Brier (doğrulama):", {ad: round(d, 4) for ad, d in paket["kalibrasyon_skoru"].items()})