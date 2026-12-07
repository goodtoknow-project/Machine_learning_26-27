"""Rezervasyon iptal riski uygulaması — giriş sayfası.

Çalıştırma (proje kökünden):
    streamlit run app/Ana_Sayfa.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import streamlit as st

import ortak

st.set_page_config(page_title="Good to Know", page_icon="🏨", layout="centered")

ortak.otel_ayari()
paket = ortak.model_getir()
if paket is not None:
    ortak.gecici_model_notu(paket)

st.title("🏨 Good to Know")
st.markdown("##### Rezervasyon iptal riski")
st.write(
    "Bu uygulama, bir rezervasyonun iptal edilme riskini **rezervasyon anında bilinen "
    "bilgilerle** tahmin eder. Riskli rezervasyonları önceden görüp misafirden teyit "
    "almanıza, depozito istemenize ya da doluluk planını buna göre yapmanıza yardımcı olur."
)

st.subheader("Ne yapabilirsiniz?")
st.markdown(
    "- **Tek Rezervasyon:** Bir rezervasyonun bilgilerini girin, iptal riskini ve "
    "nedenlerini görün.\n"
    "- **Analiz:** Geçmiş rezervasyonlarda iptallerin hangi aylarda, ne kadar önceden "
    "yapılan rezervasyonlarda, hangi depozito türünde ve hangi kaynakta yoğunlaştığını görün.\n"
    "- **Toplu Liste** *(yakında)*: Rezervasyon listesini yükleyin, riskliden aza sıralı "
    "listeyi indirin.\n"
    "- **Gece Planı** *(yakında)*: Bir gece için beklenen iptal sayısını görün."
)

st.subheader("Risk seviyeleri ne anlama geliyor?")
st.markdown(
    "| Seviye | Önerilen davranış |\n"
    "|---|---|\n"
    "| 🟢 **Düşük** | Ek işlem gerekmez; esnek iptal koşulları sunulabilir. |\n"
    "| 🟡 **Orta** | Giriş tarihi yaklaşınca misafirden teyit alın. |\n"
    "| 🔴 **Yüksek** | Misafiri arayıp teyit alın ya da depozito isteyin. |"
)
st.caption("Sol menüden sayfa seçin. Otel türünüzü sol üstten bir kez ayarlamanız yeterli.")
