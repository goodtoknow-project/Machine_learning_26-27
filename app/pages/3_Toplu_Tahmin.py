"""Birden çok rezervasyonun iptal riskini CSV dosyasından hesaplayan sayfa (künye 6.1: toplu tahmin).

Dosya veri setinin sütun adlarıyla gelir; hesap tahmin.toplu_tahmin'de, Tek Rezervasyon ile aynı model,
aynı eşikler ve aynı kalibrasyonla yapılır. Her satır kendi otelinin sınırlarıyla değerlendirilir.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
import streamlit as st

import ortak
import tahmin
from alanlar import AYLAR_EN, DEPOZITO, OTEL

ortak.sayfa_ayari("Toplu Tahmin")

ortak.kenar_cubugu()
paket = ortak.model_getir()
if paket is None:
    ortak.dur()

st.title("Toplu Tahmin")

sol, sag = st.columns([3, 2], gap="large")
with sol:
    st.write("Birden çok rezervasyonu bir CSV dosyasıyla yükleyin; her biri için iptal olasılığını ve "
             "risk seviyesini görün. Hesap, Tek Rezervasyon sayfasındakiyle aynıdır.")
    dosya = st.file_uploader("Rezervasyon dosyası (CSV)", type="csv")
with sag:
    st.subheader("Dosya biçimi")
    st.write("Sütun adları veri setindeki gibidir (hotel_bookings.csv). Yalnızca rezervasyon anında "
             "bilinen sütunlar gerekir; dosyada başka sütunlar varsa kullanılmaz.")
    st.download_button("Örnek dosyayı indir", tahmin.toplu_ornek().to_csv(index=False).encode("utf-8"),
                       file_name="ornek_rezervasyonlar.csv", mime="text/csv")
    with st.expander("Gerekli sütunlar"):
        st.write(", ".join(f"`{s}`" for s in tahmin.TOPLU_SUTUNLAR))
        st.caption("Otel `City Hotel` ya da `Resort Hotel`, giriş ayı İngilizce ay adı (örn. July). "
                   "Hafta numarası giriş tarihinden hesaplanır, dosyada olması gerekmez. "
                   "`agent` ve `company` boş bırakılabilir: dolu olması acente ya da şirket kaydı "
                   "olduğu anlamına gelir.")

if dosya is None:
    ortak.dur()

try:
    ham = pd.read_csv(dosya)
except (pd.errors.ParserError, UnicodeDecodeError, pd.errors.EmptyDataError):
    st.write("Dosya okunamadı. Virgülle ayrılmış bir CSV dosyası yükleyin.")
    ortak.dur()

try:
    sonuc = tahmin.toplu_tahmin(ham, paket)
except ValueError as hata:
    st.write(f"{hata}. Örnek dosyadaki sütun adlarını kullanın.")
    ortak.dur()

# --- Özet ---------------------------------------------------------------------
st.divider()
hesaplanan = sonuc["not"] == ""
say = sonuc.loc[hesaplanan, "risk_seviyesi"].value_counts()
parcalar = [f"{say.get(s, 0)} {s.lower()}" for s in ["Yüksek", "Orta", "Düşük"]]
ozet = f"{len(sonuc)} rezervasyon: " + ", ".join(parcalar) + " riskli"
if (~hesaplanan).any():
    ozet += f"; {(~hesaplanan).sum()} satır hesaplanamadı (nedeni tablonun Not sütununda)"
st.write(ozet + ".")
st.caption("Her rezervasyon dosyadaki kendi otelinin risk sınırlarıyla değerlendirilir. "
           "Tablo en riskli rezervasyondan başlayarak sıralıdır.")

# --- Tablo --------------------------------------------------------------------
ay_no = {a: i + 1 for i, a in enumerate(AYLAR_EN)}
giris = pd.to_datetime(pd.DataFrame({
    "year": pd.to_numeric(ham["arrival_date_year"], errors="coerce"),
    "month": ham["arrival_date_month"].map(ay_no),
    "day": pd.to_numeric(ham["arrival_date_day_of_month"], errors="coerce"),
}), errors="coerce")
gece = (pd.to_numeric(ham["stays_in_weekend_nights"], errors="coerce")
        + pd.to_numeric(ham["stays_in_week_nights"], errors="coerce"))
tablo = pd.DataFrame({
    "Satır": range(1, len(ham) + 1),
    "Otel": ham["hotel"].map(OTEL).fillna(ham["hotel"]),
    "Giriş": giris.dt.strftime("%d.%m.%Y").fillna(""),
    "Gece": gece,
    "Depozito": ham["deposit_type"].map(DEPOZITO).fillna(ham["deposit_type"]),
    "İptal olasılığı": sonuc["iptal_olasiligi"] * 100,    # sayı: başlığa tıklayınca doğru sıralansın
    "Risk": sonuc["risk_seviyesi"],
    "Not": sonuc["not"],
}).sort_values("İptal olasılığı", ascending=False, na_position="last")

st.dataframe(
    tablo, hide_index=True, width="stretch",
    column_config={
        "Satır": st.column_config.NumberColumn(help="Yüklenen dosyadaki satır numarası"),
        "Gece": st.column_config.NumberColumn(format="%d"),
        "İptal olasılığı": st.column_config.NumberColumn(format="%%%.0f"),
        "Not": st.column_config.TextColumn(width="large"),
    },
)

indir = ham.copy()
indir["iptal_olasiligi"] = sonuc["iptal_olasiligi"].round(3)
indir["risk_seviyesi"] = sonuc["risk_seviyesi"]
indir["not"] = sonuc["not"]
st.download_button("Sonuçları indir (CSV)", indir.to_csv(index=False).encode("utf-8"),
                   file_name="iptal_riski_sonuclari.csv", mime="text/csv")

ortak.sayfa_alti()