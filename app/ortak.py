"""Bütün sayfalarda kullanılan arayüz parçaları: otel ayarı ve model yükleme."""
import sys
from pathlib import Path

APP = Path(__file__).resolve().parent
ROOT = APP.parent
for yol in (ROOT, APP):
    if str(yol) not in sys.path:
        sys.path.insert(0, str(yol))

import streamlit as st

from alanlar import OTEL
import tahmin


def otel_ayari() -> str:
    """Kenar çubuğunda otel türü seçimi. Seçim sayfalar arasında korunur."""
    st.sidebar.markdown("### 🏨 Good to Know")
    secenekler = list(OTEL)
    mevcut = st.session_state.get("otel_secimi", secenekler[0])
    secim = st.sidebar.selectbox("Oteliniz", secenekler, index=secenekler.index(mevcut),
                                 format_func=OTEL.get)
    st.session_state["otel_secimi"] = secim
    return secim


@st.cache_resource
def _yukle(yol: str, degisme_zamani: float) -> dict:
    # degisme_zamani önbellek anahtarına girer: model dosyası yenilenirse yeniden yüklenir.
    return tahmin.modeli_yukle(yol)


def model_getir() -> dict | None:
    """Modeli yükler. Model dosyası yoksa oluşturma düğmesi gösterir ve None döndürür."""
    if tahmin.model_var_mi():
        yol = tahmin.MODEL_YOLU
        return _yukle(str(yol), yol.stat().st_mtime)

    st.warning("Tahmin modeli henüz oluşturulmamış.")
    if st.button("Modeli oluştur (yaklaşık yarım dakika)"):
        from gecici_model import egit_ve_kaydet
        with st.spinner("Model eğitiliyor..."):
            egit_ve_kaydet()
        st.rerun()
    return None


def gecici_model_notu(paket: dict) -> None:
    st.sidebar.caption(
        "⚠️ Şu an **geçici bir model** kullanılıyor. Sonuçlar ön izleme amaçlıdır; "
        "ekibin asıl modeli hazır olunca değiştirilecek."
    )
    with st.sidebar.expander("Model hakkında"):
        skor = paket["test_skoru"]
        st.write(paket["aciklama"])
        st.write(f"2017 rezervasyonlarında (modelin görmediği veri) ölçülen başarı:")
        st.write(f"- ROC-AUC: {skor['roc_auc']:.2f}\n- PR-AUC: {skor['pr_auc']:.2f}")
        st.caption(f"Oluşturma: {paket['olusturma']}")
