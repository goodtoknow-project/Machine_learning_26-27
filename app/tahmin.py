"""Arayüzün modele bağlandığı tek yer.

Ekranlar modeli doğrudan kullanmaz; bu dosyadaki fonksiyonları çağırır. Gerçek model
geldiğinde yalnızca MODEL_YOLU ve gerekiyorsa ozellikleri_hazirla değişir.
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

from alanlar import AYLAR_EN, DEPOZITO, GEREKCE_GRUBU, KAYNAK, MUSTERI_TURU, ODA_TIPI, OTEL, PANSIYON

MODEL_YOLU = ROOT / "models" / "gecici_model.joblib"

# Geçici sınırlar; kesin sınırlar ekibin eşik ayarı adımında belirlenecek.
RISK_SINIRLARI = (0.30, 0.60)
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


def ozellikleri_hazirla(bilgi: dict, ozellikler: list[str]) -> pd.DataFrame:
    """Formdaki bilgileri modelin beklediği tek satırlık tabloya çevirir (arka plan hesapları)."""
    giris: date = bilgi["giris"]
    hafta_sonu, hafta_ici = _gece_sayilari(giris, bilgi["cikis"])
    segment, kanal, acente = KAYNAK[bilgi["kaynak"]][1]
    satir = {
        "hotel": bilgi["otel"],
        "lead_time": (giris - bilgi["rezervasyon_tarihi"]).days,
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
        "previous_cancellations": bilgi["onceki_iptal"],
        "previous_bookings_not_canceled": bilgi["onceki_iptal_olmayan"],
        "reserved_room_type": bilgi["oda_tipi"],
        "deposit_type": bilgi["depozito"],
        "days_in_waiting_list": bilgi["bekleme_gunu"],
        "customer_type": bilgi["musteri_turu"],
        "adr": float(bilgi["gecelik_fiyat"]),
        "has_agent": acente,
    }
    return pd.DataFrame([satir])[ozellikler]


def iptal_olasiligi(paket: dict, X: pd.DataFrame) -> np.ndarray:
    return paket["pipeline"].predict_proba(X)[:, 1]


def risk_seviyesi(olasilik: float) -> str:
    dusuk, yuksek = RISK_SINIRLARI
    if olasilik < dusuk:
        return "Düşük"
    if olasilik < yuksek:
        return "Orta"
    return "Yüksek"


def _deger_metni(grup: str, bilgi: dict) -> str:
    """Gerekçe satırında, o başlık için çalışanın girdiği değeri kısaca yazar."""
    gece = (bilgi["cikis"] - bilgi["giris"]).days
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
                           + f", {bilgi['onceki_iptal']} önceki iptal",
        "Oda tipi": ODA_TIPI.get(bilgi["oda_tipi"], bilgi["oda_tipi"]),
        "Depozito": DEPOZITO.get(bilgi["depozito"], bilgi["depozito"]),
        "Bekleme listesi": f"{bilgi['bekleme_gunu']} gün",
        "Müşteri türü": MUSTERI_TURU.get(bilgi["musteri_turu"], bilgi["musteri_turu"]),
        "Gecelik fiyat": f"{bilgi['gecelik_fiyat']:.0f} €",
    }
    return metinler.get(grup, "")


def gerekce(paket: dict, X: pd.DataFrame, bilgi: dict, adet: int = 3,
            alt_sinir: float = 0.05) -> dict[str, list[tuple[str, str, float]]]:
    """Lojistik regresyon katsayılarıyla, bu rezervasyonda riski en çok artıran ve azaltan etkenler.

    Her etkenin katkısı tipik bir rezervasyona göre hesaplanır: katsayı × (değer − tipik değer).
    Tipik rezervasyon, eğitim verisinde kategorilerin en sık görüleni ve sayıların ortancasıdır.
    Böylece en sık görülen seçim (örn. "depozito yok") etken olarak çıkmaz; sadece tipikten
    ayrılan bilgiler gösterilir. Aynı başlıktaki sütunların katkıları toplanır.
    Döndürür: {"artiranlar": [(başlık, değer metni, katkı), ...], "azaltanlar": [...]}
    """
    pipeline = paket["pipeline"]
    x = np.asarray(pipeline.named_steps["on_isleme"].transform(X))[0]
    katsayi = pipeline.named_steps["model"].coef_[0]
    katki = katsayi * (x - paket["tipik_rezervasyon"])

    toplam = (pd.Series(katki, index=[GEREKCE_GRUBU[k] for k in paket["ozellik_kaynagi"]])
              .groupby(level=0).sum())
    toplam = toplam[toplam.abs() >= alt_sinir]

    def liste(seri):
        return [(grup, _deger_metni(grup, bilgi), float(deger)) for grup, deger in seri.items()]

    return {
        "artiranlar": liste(toplam[toplam > 0].sort_values(ascending=False).head(adet)),
        "azaltanlar": liste(toplam[toplam < 0].sort_values().head(adet)),
    }
