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
if paket is not None:
    ortak.model_notu(paket)

st.title(ortak.UYGULAMA_ADI)

sol, sag = st.columns([3, 2], gap="large")

with sol:
    st.write(
        "Bir rezervasyonun iptal edilme olasılığını, rezervasyon anında bilinen bilgilerle "
        "hesaplar. Riskli rezervasyonda misafirden teyit alabilir, depozito isteyebilir ya da "
        "doluluk planını buna göre yapabilirsiniz."
    )
    st.page_link("pages/1_Tek_Rezervasyon.py", label="Tek Rezervasyon", icon=":material/person:")
    st.caption("Bir rezervasyonun bilgilerini girin; iptal olasılığını ve onu neyin "
               "etkilediğini görün.")
    st.page_link("pages/3_Toplu_Tahmin.py", label="Toplu Tahmin", icon=":material/table_view:")
    st.caption("Birden çok rezervasyonu CSV dosyasıyla yükleyin; her birinin iptal olasılığını ve "
               "risk seviyesini görün.")
    st.page_link("pages/2_Analiz.py", label="Analiz", icon=":material/bar_chart:")
    st.caption("Geçmiş rezervasyonlarda iptallerin hangi aylarda, ne kadar önceden yapılan "
               "rezervasyonlarda, hangi depozito türünde ve hangi kaynakta yoğunlaştığını görün.")
    st.page_link("pages/4_Model.py", label="Model", icon=":material/insights:")
    st.caption("Kullanılan modelin başarısını, diğer modellerle karşılaştırmasını ve hangi bilgilere "
               "dayandığını görün.")
    st.caption("Otel türünü sol menüden bir kez seçmeniz yeterli; bütün sayfalarda geçerli olur.")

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