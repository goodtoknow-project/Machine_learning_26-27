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

# --- Toplu tahmin -----------------------------------------------------------
# CSV, veri setinin (hotel_bookings.csv) sütun adlarıyla gelir. Yalnızca rezervasyon anında bilinen
# sütunlar istenir: hedef (is_canceled) ve sızıntılı sütunlar (LEAKAGE_DROP_COLS) dosyada varsa yok sayılır.
# Satırlar eğitimdeki temizlik adımlarından, 19'da build_dataset() ile birebir aynı olduğu kontrol edilen
# sırayla geçer: clean_invalid_records → add_has_company → handle_missing → ozellikleri_ekle.
TOPLU_SUTUNLAR = [
    "hotel", "lead_time", "arrival_date_year", "arrival_date_month", "arrival_date_day_of_month", "stays_in_weekend_nights", "stays_in_week_nights", "adults", "children",
    "babies", "meal", "market_segment", "distribution_channel", "is_repeated_guest",
    "previous_bookings_not_canceled", "reserved_room_type", "deposit_type", "agent", "company",
    "days_in_waiting_list", "customer_type", "adr",
]
# children boş olabilir (eğitimdeki gibi 0 sayılır); agent ve company'de yalnızca dolu/boş olması kullanılır.
_SAYISAL = ["lead_time", "arrival_date_year", "arrival_date_day_of_month",
            "stays_in_weekend_nights", "stays_in_week_nights", "adults", "children", "babies",
            "is_repeated_guest", "previous_bookings_not_canceled", "days_in_waiting_list", "adr"]


def toplu_ornek() -> pd.DataFrame:
    """İndirilebilir örnek dosya: gerekli sütunlar ve uydurma üç rezervasyon (veri setinden alınmadı)."""
    return pd.DataFrame([
        ["City Hotel", 45, 2027, "March", 12, 1, 2, 2, 0, 0, "BB", "Online TA", "TA/TO", 0, 0, "A",
         "No Deposit", 9, None, 0, "Transient", 110.0],
        ["Resort Hotel", 120, 2027, "July", 8, 2, 5, 2, 1, 0, "HB", "Offline TA/TO", "TA/TO", 0, 0, "D",
         "No Deposit", 240, None, 0, "Transient", 165.0],
        ["City Hotel", 7, 2027, "February", 2, 0, 1, 1, 0, 0, "BB", "Corporate", "Corporate", 1, 3, "A",
         "No Deposit", None, 40, 0, "Transient", 85.0],
    ], columns=TOPLU_SUTUNLAR)


def toplu_tahmin(ham: pd.DataFrame, paket: dict) -> pd.DataFrame:
    """Yüklenen tablodaki her satır için iptal olasılığı ve risk seviyesi.

    Gerekli sütun eksikse ValueError verir. Hesaplanamayan satırlar atılmaz; "not" sütununda nedeni yazar.
    Döndürür (yüklenen satır sırasıyla): olasilik (düzeltilmemiş, karar bununla), iptal_olasiligi (ekranda
    gösterilen, kalibre), risk_seviyesi, not.
    """
    import contextlib
    import io

    from src.preprocessing.data_quality import clean_invalid_records
    from src.preprocessing.group_features import add_has_company
    from src.preprocessing.missing import handle_missing

    eksik = [s for s in TOPLU_SUTUNLAR if s not in ham.columns]
    if eksik:
        raise ValueError(f"Dosyada şu sütunlar yok: {', '.join(eksik)}")

    df = ham[TOPLU_SUTUNLAR].reset_index(drop=True).copy()
    sonuc = pd.DataFrame({"olasilik": np.nan, "iptal_olasiligi": np.nan,
                          "risk_seviyesi": "", "not": ""}, index=df.index)

    def isaretle(maske, metin):
        maske = pd.Series(maske, index=df.index) & (sonuc["not"] == "")
        sonuc.loc[maske, "not"] = metin

    for s in _SAYISAL:
        df[s] = pd.to_numeric(df[s], errors="coerce")
    bos = df[[s for s in _SAYISAL if s != "children"]].isna().any(axis=1)
    isaretle(bos, "Sayı olması gereken bir alan boş ya da sayı değil")
    isaretle(~df["hotel"].isin(OTEL), "Otel 'City Hotel' ya da 'Resort Hotel' olmalı")
    isaretle(~df["arrival_date_month"].isin(AYLAR_EN), "Giriş ayı İngilizce ay adı olmalı (örn. July)")
    tarih = pd.to_datetime(pd.DataFrame({
        "year": df["arrival_date_year"], "month": df["arrival_date_month"].map({a: i + 1 for i, a in enumerate(AYLAR_EN)}),
        "day": df["arrival_date_day_of_month"]}), errors="coerce")
    isaretle(tarih.isna(), "Giriş tarihi geçersiz")
    # Hafta numarası dosyadan alınmaz, tarihten Tek Rezervasyon'daki kuralla hesaplanır: veri setinin
    # hafta numarası ISO haftası değildir, elle doldurulunca kolayca yanlış olur.
    df["arrival_date_week_number"] = tarih.map(lambda t: hafta_numarasi(t.date()) if pd.notna(t) else np.nan)

    uygun = df[sonuc["not"] == ""]
    temiz = clean_invalid_records(uygun)
    isaretle(df.index.isin(uygun.index) & ~df.index.isin(temiz.index),
             "Hatalı kayıt: misafir yok, fiyat negatif ya da aşırı, ya da bebek sayısı olağan dışı")
    if len(temiz):
        yil = temiz["arrival_date_year"]
        x = add_has_company(temiz.drop(columns="arrival_date_year"))
        with contextlib.redirect_stdout(io.StringIO()):      # check_missing "✓" yazdırıyor
            x = handle_missing(x)
        isaretle(df.index.isin(temiz.index) & ~df.index.isin(x.index), "Rezervasyon kaynağı bilinmiyor (Undefined)")
        if len(x):
            x["arrival_date_year"] = yil.loc[x.index]
            X = ozellikleri_ekle(x, paket["adr_ortalamalari"])[paket["ozellikler"]]
            p = iptal_olasiligi(paket, X)
            sonuc.loc[X.index, "olasilik"] = p
            sonuc.loc[X.index, "iptal_olasiligi"] = kalibre_et(paket, p)
            sonuc.loc[X.index, "risk_seviyesi"] = [risk_seviyesi(paket, float(o), h)
                                                   for o, h in zip(p, x["hotel"])]
    return sonuc