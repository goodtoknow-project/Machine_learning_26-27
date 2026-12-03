"""Tek bir rezervasyonun iptal riskini hesaplayan sayfa."""
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

import ortak
import tahmin
from alanlar import DEPOZITO, KAYNAK, MUSTERI_TURU, ODA_TIPI, PANSIYON, VARSAYILAN

st.set_page_config(page_title="Tek Rezervasyon · Good to Know", page_icon="🏨", layout="centered")

otel = ortak.otel_ayari()
paket = ortak.model_getir()
if paket is None:
    st.stop()
ortak.gecici_model_notu(paket)

st.title("Tek Rezervasyon")
st.write("Rezervasyon bilgilerini girin. Gri alanlar en sık görülen değerlerle dolu gelir.")


def secim(etiket, sozluk, varsayilan_anahtar, **kw):
    secenekler = list(sozluk)
    return st.selectbox(etiket, secenekler, index=secenekler.index(VARSAYILAN[varsayilan_anahtar]),
                        format_func=sozluk.get, **kw)


bugun = date.today()
with st.form("rezervasyon"):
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
            onceki_iptal = st.number_input("Önceki iptal sayısı", min_value=0,
                                           value=VARSAYILAN["onceki_iptal"])
            onceki_iptal_olmayan = st.number_input("Önceki iptal edilmeyen rezervasyon", min_value=0,
                                                   value=VARSAYILAN["onceki_iptal_olmayan"])
            bekleme_gunu = st.number_input("Bekleme listesinde geçen gün", min_value=0,
                                           value=VARSAYILAN["bekleme_gunu"])

    gonder = st.form_submit_button("İptal riskini hesapla", type="primary", use_container_width=True)

if not gonder:
    st.stop()

bilgi = dict(
    otel=otel, rezervasyon_tarihi=rezervasyon_tarihi, giris=giris, cikis=cikis,
    yetiskin=int(yetiskin), cocuk=int(cocuk), bebek=int(bebek),
    pansiyon=pansiyon, kaynak=kaynak, depozito=depozito,
    musteri_turu=musteri_turu, oda_tipi=oda_tipi, gecelik_fiyat=gecelik_fiyat,
    daha_once_kaldi=daha_once_kaldi, onceki_iptal=int(onceki_iptal),
    onceki_iptal_olmayan=int(onceki_iptal_olmayan), bekleme_gunu=int(bekleme_gunu),
)

hatalar, uyarilar = tahmin.bilgiyi_dogrula(bilgi)
for h in hatalar:
    st.error(h)
if hatalar:
    st.stop()
for u in uyarilar:
    st.warning(u)

X = tahmin.ozellikleri_hazirla(bilgi, paket["ozellikler"])
olasilik = float(tahmin.iptal_olasiligi(paket, X)[0])
seviye = tahmin.risk_seviyesi(olasilik)

ONERI = {
    "Düşük": ("🟢", st.success, "Ek işlem gerekmez; esnek iptal koşulları sunulabilir."),
    "Orta": ("🟡", st.warning, "Giriş tarihi yaklaşınca misafirden teyit alın."),
    "Yüksek": ("🔴", st.error, "Misafiri arayıp teyit alın ya da depozito isteyin."),
}
ikon, kutu, oneri = ONERI[seviye]

st.divider()
kutu(f"{ikon} **{seviye} risk** — iptal olasılığı yaklaşık **%{olasilik * 100:.0f}**\n\n{oneri}")
st.progress(olasilik)

neden = tahmin.gerekce(paket, X, bilgi)
c1, c2 = st.columns(2)
with c1:
    st.markdown("**Riski artıranlar**")
    if neden["artiranlar"]:
        for baslik, deger, _ in neden["artiranlar"]:
            st.markdown(f"🔺 {baslik}: *{deger}*")
    else:
        st.caption("Belirgin bir etken yok.")
with c2:
    st.markdown("**Riski azaltanlar**")
    if neden["azaltanlar"]:
        for baslik, deger, _ in neden["azaltanlar"]:
            st.markdown(f"🔻 {baslik}: *{deger}*")
    else:
        st.caption("Belirgin bir etken yok.")
st.caption("Etkenler, bu rezervasyonun tipik bir rezervasyondan hangi yönlerde ayrıldığını gösterir.")
