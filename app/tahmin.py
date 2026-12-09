"""Arayüzün modele bağlandığı tek yer.

Ekranlar modeli doğrudan kullanmaz; bu dosyadaki fonksiyonları çağırır. Model, src/models/final_model.py'nin
kaydettiği pakettir (pipeline, ozellikler, esikler, adr_ortalamalari ...). Model değişirse burada bir şey değişmez.
Formdan gelen bilgi ozellikleri_hazirla ile ham satıra, oradan da eğitimdeki fonksiyonlarla
(ozellikleri_ekle, bkz. notebook 19) modelin beklediği sütunlara çevrilir.
"""
import sys
from datetime import date
from pathlib import Path

APP = Path(__file__).resolve().parent
ROOT = APP.parent
for yol in (ROOT, APP):
    if str(yol) not in sys.path:
        sys.path.insert(0, str(yol))

import joblib
import numpy as np
import pandas as pd

from src.models.kalibrasyon import kalibre_et
from src.preprocessing.pipeline import ozellikleri_ekle
from alanlar import AYLAR_EN, DEPOZITO, GEREKCE_GRUBU, KAYNAK, MUSTERI_TURU, ODA_TIPI, OTEL, PANSIYON

MODEL_YOLU = ROOT / "models" / "final_model.joblib"

VERIDEKI_EN_UZUN_LEAD_TIME = 737


def model_var_mi(yol: Path = MODEL_YOLU) -> bool:
    return Path(yol).exists()


def modeli_yukle(yol: Path = MODEL_YOLU) -> dict:
    return joblib.load(yol)


def bilgiyi_dogrula(bilgi: dict) -> tuple[list[str], list[str]]:
    """Formdaki bilgileri kontrol eder. (hatalar, uyarılar) döndürür."""
    hatalar, uyarilar = [], []
    if bilgi["cikis"] <= bilgi["giris"]:
        hatalar.append("Çıkış tarihi giriş tarihinden sonra olmalı.")
    if bilgi["giris"] < bilgi["rezervasyon_tarihi"]:
        hatalar.append("Giriş tarihi rezervasyon tarihinden önce olamaz.")
    if bilgi["yetiskin"] + bilgi["cocuk"] + bilgi["bebek"] == 0:
        hatalar.append("En az bir misafir olmalı.")
    if bilgi["gecelik_fiyat"] is None:
        hatalar.append("Gecelik fiyatı girin.")
    elif bilgi["gecelik_fiyat"] < 0:
        hatalar.append("Gecelik fiyat negatif olamaz.")
    if not hatalar and (bilgi["giris"] - bilgi["rezervasyon_tarihi"]).days > VERIDEKI_EN_UZUN_LEAD_TIME:
        uyarilar.append("Bu rezervasyon, modelin öğrendiği verideki en erken rezervasyondan "
                        "(737 gün) daha önce yapılmış. Sonuç güvenilir olmayabilir.")
    return hatalar, uyarilar


def _gece_sayilari(giris: date, cikis: date) -> tuple[int, int]:
    """(hafta sonu gecesi, hafta içi gecesi). Cumartesi ve pazar geceleri hafta sonu sayılır."""
    geceler = pd.date_range(giris, cikis, inclusive="left")
    hafta_sonu = int((geceler.dayofweek >= 5).sum())
    return hafta_sonu, len(geceler) - hafta_sonu


def hafta_numarasi(gun: date) -> int:
    """Veri setinin hafta numarası: haftalar pazar başlar, 1 Ocak'ı içeren hafta 1. haftadır.

    (ISO hafta numarası değil; verideki 793 farklı günün hepsiyle doğrulandı.)
    """
    ofset = (date(gun.year, 1, 1).weekday() + 1) % 7  # 1 Ocak'ın haftanın kaçıncı günü olduğu, pazar = 0
    return (gun.timetuple().tm_yday - 1 + ofset) // 7 + 1


def ozellikleri_hazirla(bilgi: dict, paket: dict) -> pd.DataFrame:
    """Formdaki bilgileri modelin beklediği tek satırlık tabloya çevirir (arka plan hesapları).

    Önce ham veri sütunları kurulur, sonra yeni özellikler eğitimdeki fonksiyonlarla eklenir
    (ozellikleri_ekle: tatil, hafta sonu gelişi, L -> Diğer, birleşim sütunları, adr_oran).
    arrival_date_year yalnızca tatil ve hafta sonu hesabı içindir, modele verilmez.
    """
    giris: date = bilgi["giris"]
    hafta_sonu, hafta_ici = _gece_sayilari(giris, bilgi["cikis"])
    segment, kanal, acente, sirket = KAYNAK[bilgi["kaynak"]][1]
    satir = {
        "hotel": bilgi["otel"],
        "lead_time": (giris - bilgi["rezervasyon_tarihi"]).days,
        "arrival_date_year": giris.year,
        "arrival_date_month": AYLAR_EN[giris.month - 1],
        "arrival_date_week_number": hafta_numarasi(giris),
        "arrival_date_day_of_month": giris.day,
        "stays_in_weekend_nights": hafta_sonu,
        "stays_in_week_nights": hafta_ici,
        "adults": bilgi["yetiskin"],
        "children": bilgi["cocuk"],
        "babies": bilgi["bebek"],
        "meal": bilgi["pansiyon"],
        "market_segment": segment,
        "distribution_channel": kanal,
        "is_repeated_guest": int(bilgi["daha_once_kaldi"]),
        "previous_bookings_not_canceled": bilgi["onceki_iptal_olmayan"],
        "reserved_room_type": bilgi["oda_tipi"],
        "deposit_type": bilgi["depozito"],
        "days_in_waiting_list": bilgi["bekleme_gunu"],
        "customer_type": bilgi["musteri_turu"],
        "adr": float(bilgi["gecelik_fiyat"]),
        "has_agent": acente,
        "has_company": sirket,
    }
    df = ozellikleri_ekle(pd.DataFrame([satir]), paket["adr_ortalamalari"])
    return df[paket["ozellikler"]]


def iptal_olasiligi(paket: dict, X: pd.DataFrame) -> np.ndarray:
    return paket["pipeline"].predict_proba(X)[:, 1]


def risk_seviyesi(paket: dict, olasilik: float, otel: str) -> str:
    """Düzeltilmemiş olasılık ve otelin sınırlarıyla risk seviyesi.
    Yüksek: otelin karar eşiğinin üstü (modelin "iptal" dediği yer). Orta: iptallerin %90'ını
    Orta ya da Yüksek'e alan sınırın üstü. Sınırlar final_model.py'de seçiliyor (bkz. 18, bölüm 7)."""
    sinir = paket["risk_sinirlari"][otel]
    if olasilik >= sinir["yuksek"]:
        return "Yüksek"
    if olasilik >= sinir["orta"]:
        return "Orta"
    return "Düşük"


def gosterilen_yuzde(paket: dict, olasilik: float) -> float:
    """Ekranda gösterilen iptal olasılığı: kalibrasyonla gerçek iptal oranına çevrilmiş hali (bkz. 20).
    Karar (risk_seviyesi) düzeltilmemiş olasılıkla verilir; düzeltme sıralamayı değiştirmez."""
    return float(kalibre_et(paket, olasilik))


def ekran_sinirlari(paket: dict, otel: str) -> tuple[float, float]:
    """Otelin Orta ve Yüksek sınırlarının ekrandaki (düzeltilmiş) karşılıkları."""
    sinir = paket["risk_sinirlari"][otel]
    return gosterilen_yuzde(paket, sinir["orta"]), gosterilen_yuzde(paket, sinir["yuksek"])


GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]


def _deger_metni(grup: str, bilgi: dict, X: pd.DataFrame) -> str:
    """Gerekçe satırında, o başlık için çalışanın girdiği (ya da ondan hesaplanan) değeri kısaca yazar."""
    gece = (bilgi["cikis"] - bilgi["giris"]).days
    adr_oran = float(X["adr_oran"].iloc[0]) if "adr_oran" in X.columns else None
    metinler = {
        "Otel türü": OTEL.get(bilgi["otel"], bilgi["otel"]),
        "Rezervasyonun ne kadar önceden yapıldığı":
            f"{(bilgi['giris'] - bilgi['rezervasyon_tarihi']).days} gün önce",
        "Giriş dönemi": bilgi["giris"].strftime("%d.%m.%Y"),
        "Konaklama süresi": f"{gece} gece",
        "Kişi sayısı": f"{bilgi['yetiskin']} yetişkin, {bilgi['cocuk']} çocuk, {bilgi['bebek']} bebek",
        "Pansiyon": PANSIYON.get(bilgi["pansiyon"], bilgi["pansiyon"]),
        "Rezervasyon kaynağı": KAYNAK[bilgi["kaynak"]][0],
        "Müşteri geçmişi": ("daha önce kalmış" if bilgi["daha_once_kaldi"] else "ilk kez geliyor")
                           + (f", {bilgi['onceki_iptal_olmayan']} önceki konaklama"
                              if bilgi["onceki_iptal_olmayan"] else ""),
        "Oda tipi": ODA_TIPI.get(bilgi["oda_tipi"], bilgi["oda_tipi"]),
        "Depozito": DEPOZITO.get(bilgi["depozito"], bilgi["depozito"]),
        "Bekleme listesi": f"{bilgi['bekleme_gunu']} gün",
        "Müşteri türü": MUSTERI_TURU.get(bilgi["musteri_turu"], bilgi["musteri_turu"]),
        "Gecelik fiyat": f"{bilgi['gecelik_fiyat']:.0f} €",
        "Fiyatın dönem ortalamasına göre durumu":
            "" if adr_oran is None else
            f"aynı otel ve aydaki ortalamadan %{abs(adr_oran - 1) * 100:.0f} "
            + ("pahalı" if adr_oran >= 1 else "ucuz"),
        "Resmi tatile denk gelmesi": "evet" if int(X["tatil_konaklama"].iloc[0]) else "hayır",
        "Hafta sonu gelişi": f"{GUNLER[bilgi['giris'].weekday()]} girişi",
    }
    return metinler.get(grup, "")


def _kaynak_sutunlar(on_isleme) -> list[str]:
    """Ön işleme sonrası her sütunun hangi orijinal sütundan geldiği (one-hot sütunları kendi sütununa)."""
    kaynak = []
    for ad, donusturucu, sutunlar in on_isleme.transformers_:
        if ad == "remainder":
            continue
        if hasattr(donusturucu, "categories_"):          # OneHotEncoder: her kategori bir sütun
            for sutun, kategoriler in zip(sutunlar, donusturucu.categories_):
                kaynak += [sutun] * len(kategoriler)
        else:
            kaynak += list(sutunlar)
    return kaynak


def katkilar(paket: dict, X: pd.DataFrame) -> pd.Series:
    """Tek satırlık X için her orijinal sütunun tahmine katkısı (SHAP değeri, log-odds ölçeğinde).

    Katkı, bu rezervasyonun riskini modelin ortalama tahminine göre ne kadar artırdığını (+) ya da
    azalttığını (−) gösterir; katkıların toplamı + ortalama = modelin ham skoru.
    LightGBM (pred_contrib) ve XGBoost (pred_contribs) kendi içinde hesaplar, ek paket gerekmez.
    """
    from scipy import sparse

    on_isleme = paket["pipeline"].named_steps["on_isleme"]
    model = paket["pipeline"].named_steps["model"]
    Xt = on_isleme.transform(X)
    if sparse.issparse(Xt):
        Xt = Xt.toarray()

    tur = type(model).__name__
    if tur == "LGBMClassifier":
        k = model.predict(Xt, pred_contrib=True)
    elif tur == "XGBClassifier":
        import xgboost
        k = model.get_booster().predict(xgboost.DMatrix(Xt), pred_contribs=True)
    else:
        raise NotImplementedError(f"Gerekçe yalnızca LightGBM ve XGBoost için yazıldı (model: {tur}).")
    if sparse.issparse(k):
        k = k.toarray()
    k = np.asarray(k)[0, :-1]                             # son sütun ortalama (bias)
    return pd.Series(k, index=_kaynak_sutunlar(on_isleme)).groupby(level=0, sort=False).sum()


def gerekce(paket: dict, X: pd.DataFrame, bilgi: dict, adet: int = 3,
            alt_sinir: float = 0.05) -> dict[str, list[tuple[str, str, float]]]:
    """Bu rezervasyonda riski en çok artıran ve azaltan etkenler.

    Her sütunun katkısı modelin ortalama tahminine göre hesaplanır (katkilar). Aynı başlıktaki
    sütunların katkıları toplanır (GEREKCE_GRUBU); birleşim sütunları ait oldukları konunun başlığına katılır.
    alt_sinir'den küçük katkılar gösterilmez.
    Döndürür: {"artiranlar": [(başlık, değer metni, katkı), ...], "azaltanlar": [...]}
    """
    katki = katkilar(paket, X)
    eksik = [s for s in katki.index if s not in GEREKCE_GRUBU]
    if eksik:   # sessizce atılmasın: yeni bir sütunun başlığı alanlar.py'de yazılmamış
        raise KeyError(f"GEREKCE_GRUBU'nda başlığı olmayan sütunlar: {eksik}")
    toplam = katki.groupby(katki.index.map(GEREKCE_GRUBU)).sum()
    toplam = toplam[toplam.abs() >= alt_sinir]

    def liste(seri):
        return [(grup, _deger_metni(grup, bilgi, X), float(deger)) for grup, deger in seri.items()]

    return {
        "artiranlar": liste(toplam[toplam > 0].sort_values(ascending=False).head(adet)),
        "azaltanlar": liste(toplam[toplam < 0].sort_values().head(adet)),
    }