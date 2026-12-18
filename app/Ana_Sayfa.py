"""Rezervasyon iptal riski uygulaması — giriş sayfası.

Çalıştırma (proje kökünden):
    streamlit run app/Ana_Sayfa.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import streamlit as st

import ortak
import tahmin
from alanlar import OTEL

ortak.sayfa_ayari()

otel = ortak.otel_ayari()
paket = ortak.model_getir()

st.html(ortak.logo_html(yazi_rem=3.25))
st.write("Rezervasyonun iptal olasılığını, daha rezervasyon anında öğrenin.")

sol, sag = st.columns([3, 2], gap="large")

with sol:
    with st.container(border=True):
        st.subheader(":material/person: Tek Rezervasyon", anchor=False)
        st.caption("Bir rezervasyonun bilgilerini girin; iptal olasılığını ve onu neyin etkilediğini görün.")
        if st.button("Rezervasyon gir", type="primary"):
            st.switch_page("pages/1_Tek_Rezervasyon.py")
    with st.container(border=True):
        st.subheader(":material/table_view: Toplu Tahmin", anchor=False)
        st.caption("Birden çok rezervasyonu CSV dosyasıyla yükleyin; her birinin iptal olasılığını ve "
                   "risk seviyesini görün.")
        if st.button("Dosya yükle", type="primary"):
            st.switch_page("pages/3_Toplu_Tahmin.py")
    with st.expander("Nasıl kullanılır?"):
        st.markdown(
            "1. Sol menüden otelinizi seçin; risk sınırları otele göre ayarlanır.\n"
            "2. Tek bir rezervasyon için **Tek Rezervasyon**'u, bir liste için **Toplu Tahmin**'i açın.\n"
            "3. Riskli rezervasyonda misafirden teyit alın ya da depozito isteyin; doluluk planını "
            "buna göre yapın.\n\n"
            "Geçmiş verinin özeti **Analiz**'de, modelin başarısı ve dayandığı bilgiler **Model**'de."
        )

with sag:
    st.subheader("Risk seviyeleri")
    sinirlar = tahmin.ekran_sinirlari(paket, otel) if paket is not None else None
    satirlar = "".join(
        f"""<tr>
  <td style="padding:.7rem .8rem .7rem 0;vertical-align:top;white-space:nowrap">
    <span style="display:inline-block;width:.8rem;height:.8rem;margin-right:.5rem;
                 vertical-align:-1px;background:{ortak.RISK_TONU[seviye]}"></span>{seviye}
    <div style="margin-left:1.3rem;font-size:.85rem;color:{ortak.TAS_GRISI}">
      {ortak.risk_aralik_metni(seviye, sinirlar) if sinirlar else ""}</div></td>
  <td style="padding:.7rem 0;vertical-align:top">{oneri}</td>
</tr>"""
        for seviye, oneri in ortak.RISK_ONERISI.items()
    )
    st.html(f"""
<table style="border-collapse:collapse;width:100%;color:{ortak.MUREKKEP}">
  <thead><tr style="text-align:left;font-size:.85rem;color:{ortak.TAS_GRISI}">
    <th style="font-weight:400;padding-bottom:.3rem">Seviye</th>
    <th style="font-weight:400;padding-bottom:.3rem">Ne yapmalı</th></tr></thead>
  <tbody style="border-top:1px solid #D6DCE4">{satirlar}</tbody>
</table>""")
    st.caption(f"Sınırlar {OTEL[otel].lower()} için. Yüksek: modelin rezervasyonu iptal olarak "
               "tahmin ettiği seviye. Orta ve Yüksek birlikte, geçmişte iptal edilen rezervasyonların "
               "%90'ını kapsıyor. Oteli sol menüden değiştirince sınırlar da değişir.")

ortak.sayfa_alti()
