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


UYGULAMA_ADI = "Good to Know"


def sayfa_ayari(baslik: str | None = None) -> None:
    """Her sayfanın ilk Streamlit çağrısı: sekme başlığı, simge ve geniş düzen."""
    st.set_page_config(
        page_title=f"{baslik} – {UYGULAMA_ADI}" if baslik else UYGULAMA_ADI,
        page_icon=":material/hotel:",
        layout="wide",
    )


def otel_ayari() -> str:
    """Kenar çubuğunda otel türü seçimi. Seçim sayfalar arasında korunur."""
    st.sidebar.markdown(f"#### {UYGULAMA_ADI}")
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

    st.write("Tahmin yapabilmek için önce modelin oluşturulması gerekiyor.")
    if st.button("Modeli oluştur", help="Birkaç dakika sürer: model, eşikler için 5 kez ve "
                                        "sonra tüm eğitim verisiyle bir kez eğitilir."):
        from src.models.final_model import egit_ve_kaydet
        with st.spinner("Model eğitiliyor..."):
            egit_ve_kaydet()
        st.rerun()
    return None


def _ondalik(sayi: float) -> str:
    return f"{sayi:.2f}".replace(".", ",")


def model_notu(paket: dict) -> None:
    """Kenar çubuğunda "Model hakkında": model, eşikler ve modelin eğitimde görmediği veride ölçülen başarı."""
    with st.sidebar.expander("Model hakkında"):
        st.write(paket["aciklama"])
        esik = paket["esikler"]
        st.write(f"Karar eşiği: {OTEL['City Hotel']} {_ondalik(esik['City Hotel'])}, "
                 f"{OTEL['Resort Hotel']} {_ondalik(esik['Resort Hotel'])}")
        skor = paket["dogrulama_skoru"]
        st.write("Doğrulama verisinde (modelin eğitimde görmediği rezervasyonlar) ölçülen başarı:")
        st.write(f"- F1: {_ondalik(skor['Genel'])} ({OTEL['City Hotel']} {_ondalik(skor['City Hotel'])}, "
                 f"{OTEL['Resort Hotel']} {_ondalik(skor['Resort Hotel'])})\n"
                 f"- ROC-AUC: {_ondalik(skor['roc_auc'])}\n- PR-AUC: {_ondalik(skor['pr_auc'])}")
        st.caption(f"Oluşturma: {paket['olusturma']}")


# --- Sonuç görünümü ---------------------------------------------------------

MUREKKEP = "#1A2230"
KOBALT = "#1E3A8A"
TAS_GRISI = "#7A8699"
# Risk seviyeleri kobaltın tonlarıyla: açık = düşük, koyu = yüksek. Seviyenin adı her zaman
# yazıyla da gösterilir; renk tek başına bilgi taşımaz.
RISK_TONU = {"Düşük": "#C9D5EC", "Orta": "#6F8FD0", "Yüksek": KOBALT}
RISK_ONERISI = {
    "Düşük": "Ek işlem gerekmez; esnek iptal koşulları sunulabilir.",
    "Orta": "Giriş tarihi yaklaşınca misafirden teyit alın.",
    "Yüksek": "Misafiri arayıp teyit alın ya da depozito isteyin.",
}


def risk_aralik_metni(seviye: str, sinirlar: tuple[float, float]) -> str:
    """Seviyenin olasılık aralığı, örn. "%12–%41". Ek almayan yazım: sınırlar değişse de doğru okunur.
    sinirlar: seçili otelin Orta ve Yüksek sınırları, ekrandaki (düzeltilmiş) ölçekte (tahmin.ekran_sinirlari)."""
    dusuk, yuksek = (round(x * 100) for x in sinirlar)
    return {"Düşük": f"%0–%{dusuk}", "Orta": f"%{dusuk}–%{yuksek}", "Yüksek": f"%{yuksek}–%100"}[seviye]


def risk_olcegi(olasilik: float, seviye: str, sinirlar: tuple[float, float]) -> None:
    """Büyük olasılık rakamı, seviyenin adı ve sınırların görüldüğü yatay ölçek.
    olasilik ve sinirlar ekrandaki (düzeltilmiş) ölçekte; seviye tahmin.risk_seviyesi'nden gelir."""
    dusuk, yuksek = sinirlar
    dilimler = [("Düşük", 0.0, dusuk), ("Orta", dusuk, yuksek), ("Yüksek", yuksek, 1.0)]
    parcalar, etiketler = [], []
    for ad, bas, son in dilimler:
        genislik = (son - bas) * 100
        parcalar.append(f'<div style="width:{genislik:.0f}%;background:{RISK_TONU[ad]}"></div>')
        vurgu = f"font-weight:700;color:{MUREKKEP}" if ad == seviye else ""
        etiketler.append(f'<div style="width:{genislik:.0f}%;{vurgu}">{ad}</div>')
    konum = min(max(olasilik, 0.0), 1.0) * 100
    st.html(f"""
<div style="font-family:inherit;color:{MUREKKEP}">
  <div style="font-size:4.5rem;font-weight:700;line-height:1;color:{KOBALT};
              font-variant-numeric:tabular-nums">%{olasilik * 100:.0f}</div>
  <div style="margin-top:.35rem;font-size:1.05rem">iptal olasılığı, <b>{seviye.lower()} risk</b></div>
  <div role="img" aria-label="Risk ölçeği: {seviye}"
       style="position:relative;margin-top:1.25rem;height:14px">
    <div style="display:flex;height:100%;border-radius:2px;overflow:hidden">{''.join(parcalar)}</div>
    <div style="position:absolute;left:calc({konum:.1f}% - 1.5px);top:-6px;width:3px;height:26px;
                background:{MUREKKEP}"></div>
  </div>
  <div style="display:flex;margin-top:.4rem;font-size:.85rem;color:{TAS_GRISI}">{''.join(etiketler)}</div>
</div>""")


def etken_grafigi(artiranlar: list, azaltanlar: list) -> None:
    """Riski artıran ve azaltan etkenler tek terazide: artıranlar ortadan sağa, azaltanlar sola.

    Her etken (başlık, değer metni, katkı) üçlüsüdür; çubuk uzunluğu katkının büyüklüğüdür.
    Etkenin adı çubuğun üstünde tam genişlikte yazılır, dar sütunda da okunsun diye.
    """
    from html import escape

    satirlar = sorted(artiranlar + azaltanlar, key=lambda s: s[2], reverse=True)
    if not satirlar:
        st.caption("Bu rezervasyon ortalama bir rezervasyona çok benziyor; öne çıkan bir etken yok.")
        return
    sinir = max(abs(k) for _, _, k in satirlar)

    ogeler = []
    for baslik, deger, katki in satirlar:
        genislik = abs(katki) / sinir * 50
        if katki > 0:
            yer, renk, yon = "left:50%", KOBALT, "riski artırır"
        else:
            yer, renk, yon = f"left:{50 - genislik:.1f}%", TAS_GRISI, "riski azaltır"
        ogeler.append(f"""
  <li style="margin-top:1rem;list-style:none">
    <div style="font-size:.95rem;line-height:1.35">{escape(baslik)}
      <span style="color:{TAS_GRISI}">{escape(deger)}</span></div>
    <div aria-label="{yon}" style="position:relative;height:10px;margin-top:.4rem">
      <div style="position:absolute;{yer};width:{genislik:.1f}%;height:100%;background:{renk};
                  border-radius:1px"></div>
      <div style="position:absolute;left:50%;top:-4px;width:1px;height:18px;background:{MUREKKEP}"></div>
    </div>
  </li>""")

    st.html(f"""
<div style="color:{MUREKKEP}">
  <div style="display:flex;justify-content:space-between;font-size:.85rem;color:{TAS_GRISI}">
    <span>← riski azaltır</span><span>riski artırır →</span></div>
  <ul style="margin:0;padding:0">{''.join(ogeler)}</ul>
</div>""")