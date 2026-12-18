"""Tek bir rezervasyonun iptal riskini hesaplayan sayfa."""
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

import ortak
import tahmin
from alanlar import DEPOZITO, KAYNAK, MUSTERI_TURU, ODA_TIPI, PANSIYON, VARSAYILAN

ortak.sayfa_ayari("Tek Rezervasyon")

ortak.kenar_cubugu()
paket = ortak.model_getir()
if paket is None:
    ortak.dur()

st.title("Tek Rezervasyon")


def secim(etiket, sozluk, varsayilan_anahtar, **kw):
    secenekler = list(sozluk)
    return st.selectbox(etiket, secenekler, index=secenekler.index(VARSAYILAN[varsayilan_anahtar]),
                        format_func=sozluk.get, **kw)


bugun = date.today()
form_sutunu, sonuc_sutunu = st.columns([3, 2], gap="large")

with form_sutunu:
    otel = ortak.otel_secimi("tek")

# "Yeni rezervasyon" düğmesi formun numarasını artırır: Streamlit numarası değişen formu yeni bir
# form sayar, bütün alanlar varsayılan değerleriyle gelir ve önceki sonuç ekrandan kalkar.
form_no = st.session_state.setdefault("tek_form_no", 0)


def yeni_rezervasyon() -> None:
    st.session_state["tek_form_no"] += 1


with form_sutunu, st.form(f"rezervasyon_{form_no}", border=False):
    st.caption("Çoğu alan en sık görülen değerle dolu gelir; yalnızca farklı olanları değiştirin.")
    st.subheader("Misafir ve tarih")
    c1, c2 = st.columns(2)
    giris = c1.date_input("Giriş tarihi", value=bugun + timedelta(days=30), format="DD.MM.YYYY")
    cikis = c2.date_input("Çıkış tarihi", value=bugun + timedelta(days=33), format="DD.MM.YYYY")
    c1, c2, c3 = st.columns(3)
    yetiskin = c1.number_input("Yetişkin", min_value=0, max_value=10, value=VARSAYILAN["yetiskin"])
    cocuk = c2.number_input("Çocuk", min_value=0, max_value=10, value=VARSAYILAN["cocuk"])
    bebek = c3.number_input("Bebek", min_value=0, max_value=5, value=VARSAYILAN["bebek"])

    st.subheader("Rezervasyon")
    kaynak = st.selectbox("Rezervasyon nereden geldi?", list(KAYNAK),
                          index=list(KAYNAK).index(VARSAYILAN["kaynak"]),
                          format_func=lambda k: KAYNAK[k][0])
    c1, c2 = st.columns(2)
    with c1:
        depozito = secim("Depozito", DEPOZITO, "depozito")
        gecelik_fiyat = st.number_input("Gecelik fiyat (€)", min_value=0.0, value=None,
                                        step=5.0, placeholder="Örn. 95")
    with c2:
        pansiyon = secim("Pansiyon", PANSIYON, "pansiyon")
        oda_tipi = secim("Oda tipi", ODA_TIPI, "oda_tipi")

    with st.expander("Gelişmiş (genelde değiştirmeniz gerekmez)"):
        c1, c2 = st.columns(2)
        with c1:
            rezervasyon_tarihi = st.date_input("Rezervasyonun yapıldığı tarih", value=bugun,
                                               format="DD.MM.YYYY",
                                               help="Eski bir rezervasyonu kontrol ediyorsanız değiştirin.")
            musteri_turu = secim("Müşteri türü", MUSTERI_TURU, "musteri_turu")
        with c2:
            daha_once_kaldi = st.toggle("Misafir daha önce otelde kaldı",
                                        value=VARSAYILAN["daha_once_kaldi"])
            onceki_iptal_olmayan = st.number_input("Önceki iptal edilmeyen rezervasyon", min_value=0,
                                                   value=VARSAYILAN["onceki_iptal_olmayan"])
            bekleme_gunu = st.number_input("Bekleme listesinde geçen gün", min_value=0,
                                           value=VARSAYILAN["bekleme_gunu"])

    gonder = st.form_submit_button("İptal riskini hesapla", type="primary", width="stretch")

if not gonder:
    with sonuc_sutunu:
        st.subheader("Sonuç")
        st.write("Rezervasyon bilgilerini girip \"İptal riskini hesapla\" düğmesine basın. "
                 "İptal olasılığı, ne yapmanız gerektiği ve sonucu etkileyen bilgiler burada görünür.")
    ortak.dur()

bilgi = dict(
    otel=otel, rezervasyon_tarihi=rezervasyon_tarihi, giris=giris, cikis=cikis,
    yetiskin=int(yetiskin), cocuk=int(cocuk), bebek=int(bebek),
    pansiyon=pansiyon, kaynak=kaynak, depozito=depozito,
    musteri_turu=musteri_turu, oda_tipi=oda_tipi, gecelik_fiyat=gecelik_fiyat,
    daha_once_kaldi=daha_once_kaldi, onceki_iptal_olmayan=int(onceki_iptal_olmayan), bekleme_gunu=int(bekleme_gunu),
)

with sonuc_sutunu:
    st.subheader("Sonuç")
    hatalar, uyarilar = tahmin.bilgiyi_dogrula(bilgi)
    if hatalar:
        st.write("Risk hesaplanamadı. Şunları düzeltip yeniden deneyin:")
        st.markdown("\n".join(f"- {h}" for h in hatalar))
if hatalar:
    ortak.dur()

with sonuc_sutunu:
    X = tahmin.ozellikleri_hazirla(bilgi, paket)
    olasilik = float(tahmin.iptal_olasiligi(paket, X)[0])      # düzeltilmemiş: karar bununla
    seviye = tahmin.risk_seviyesi(paket, olasilik, otel)

    ortak.risk_olcegi(tahmin.gosterilen_yuzde(paket, olasilik), seviye, tahmin.ekran_sinirlari(paket, otel))
    st.markdown("#### Ne yapmalı")
    st.write(ortak.RISK_ONERISI[seviye])
    for u in uyarilar:
        st.caption(u)

    st.markdown("#### Sonucu etkileyenler")
    neden = tahmin.gerekce(paket, X, bilgi)
    ortak.etken_grafigi(neden["artiranlar"], neden["azaltanlar"])
    st.caption("Çubuklar, bu rezervasyonun hangi bilgilerinin riski ortalama bir rezervasyona göre "
               "artırdığını ya da azalttığını gösterir. Uzun çubuk, büyük etki demektir.")

    st.button("Yeni rezervasyon", icon=":material/restart_alt:", on_click=yeni_rezervasyon,
              help="Formu varsayılan değerlere döndürür ve bu sonucu temizler. Seçili otel değişmez.")

ortak.sayfa_alti()