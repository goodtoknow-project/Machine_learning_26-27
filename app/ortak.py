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
SIMGE_YOLU = APP / "gorsel" / "simge.svg"   # tarayıcı sekmesindeki simge (logo_simge ile aynı çizim)


def sayfa_ayari(baslik: str | None = None) -> None:
    """Her sayfanın ilk Streamlit çağrısı: sekme başlığı, simge ve geniş düzen."""
    st.set_page_config(
        page_title=f"{baslik} – {UYGULAMA_ADI}" if baslik else UYGULAMA_ADI,
        page_icon=str(SIMGE_YOLU),
        layout="wide",
    )


def _bolum_basligi(metin: str, yer=None) -> None:
    (yer or st.sidebar).html(f'<div style="margin:.6rem 0 -.4rem;font-size:.75rem;font-weight:600;'
                    f'letter-spacing:.08em;text-transform:uppercase;color:{TAS_GRISI}">{metin}</div>')


def kenar_cubugu() -> None:
    """Kenar çubuğu: logo, tahmin sayfaları ve en altta bilgi sayfaları.

    Streamlit'in kendi sayfa listesi kapalı (.streamlit/config.toml, showSidebarNavigation);
    menü burada kuruluyor. Otel seçimi kenar çubuğunda değil, işe yaradığı sayfaların içinde
    (otel_secimi)."""
    st.sidebar.html(logo_html(yazi_rem=1.75, hareketli=True))
    _bolum_basligi("Tahmin")
    st.sidebar.page_link("Ana_Sayfa.py", label="Ana Sayfa", icon=":material/home:")
    st.sidebar.page_link("pages/1_Tek_Rezervasyon.py", label="Tek Rezervasyon", icon=":material/person:")
    st.sidebar.page_link("pages/3_Toplu_Tahmin.py", label="Toplu Tahmin", icon=":material/table_view:")

    # Bilgi sayfaları kenar çubuğunun en altında: kenar çubuğu ekran boyunda bir sütun yapılıyor,
    # bu kutunun sarmalayıcısı (stLayoutWrapper) da sütunun dibine itiliyor.
    st.sidebar.html("""<style>
[data-testid="stSidebarUserContent"] { display:flex; flex-direction:column; min-height:calc(100vh - 6.5rem); padding-bottom:1.5rem; }
[data-testid="stSidebarUserContent"] > div { flex:1; display:flex; flex-direction:column; }
[data-testid="stSidebarUserContent"] > div > [data-testid="stVerticalBlock"] { flex:1; }
[data-testid="stLayoutWrapper"]:has(> .st-key-bilgi_menusu) { margin-top:auto; }
</style>""")
    with st.sidebar.container(key="bilgi_menusu"):
        _bolum_basligi("Bilgi", st)
        st.page_link("pages/2_Analiz.py", label="Analiz", icon=":material/bar_chart:")
        st.page_link("pages/4_Model.py", label="Model", icon=":material/insights:")


def otel_secimi(anahtar: str) -> str:
    """Sayfanın içinde "Şehir oteli | Tatil oteli" seçimi. Seçim sayfalar arasında korunur:
    son seçilen otel st.session_state["otel_secimi"]'nde tutulur, her sayfa kendi düğmesini
    (anahtar) o değerle açar."""
    secenekler = list(OTEL)
    mevcut = st.session_state.get("otel_secimi", secenekler[0])
    secim = st.segmented_control("Otel", secenekler, default=mevcut, format_func=OTEL.get,
                                 key=f"otel_{anahtar}", label_visibility="collapsed")
    if secim is None:          # aynı düğmeye tekrar basılınca seçim boşalır; son oteli koru
        secim = mevcut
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

# --- Logo ve sayfa altı ---------------------------------------------------------

def _goz(hareketli: bool = False, renk: str = KOBALT) -> str:
    """Logodaki tek göz: halka ve sağa, yani geleceğe bakan göz bebeği.
    hareketli=True: 5 saniyelik döngüde göz bebeği önce sola (geçmişe) bakar, sonra sağa döner,
    ardından üstten bir göz kapağı inip kalkar. Hepsi SVG'nin içinde, aynı saatle çalışır;
    "hareketi azalt" ayarı açıksa durur. Yalnızca kenar çubuğundaki logoda kullanılıyor."""
    stil = kapak = ""
    if hareketli:
        stil = ('<style>.p{animation:bak 5s infinite}.k{animation:kapak 5s infinite}'
                '@keyframes bak{0%,15%{transform:translateX(0)}25%,45%{transform:translateX(-10px)}55%,100%{transform:translateX(0)}}'
                '@keyframes kapak{0%,80%,100%{transform:translateY(-42px)}84%,85%{transform:translateY(0)}}'
                '@media (prefers-reduced-motion:reduce){.p,.k{animation:none}}</style>'
                '<defs><clipPath id="ic"><circle cx="20" cy="20" r="18"/></clipPath></defs>')
        kapak = f'<g clip-path="url(#ic)"><rect class="k" x="0" y="0" width="40" height="40" fill="{renk}" transform="translate(0 -42)"/></g>'
    return (f'<svg viewBox="0 0 40 40" xmlns="http://www.w3.org/2000/svg">{stil}'
            f'<circle cx="20" cy="20" r="16.5" fill="#FFFFFF" stroke="{renk}" stroke-width="7"/>'
            f'<circle class="p" cx="25" cy="21" r="7.5" fill="{renk}"/>{kapak}</svg>')


def logo_simge() -> str:
    """Tarayıcı sekmesindeki simge: logodaki iki göz yan yana (gorsel/simge.svg bundan üretildi)."""
    return ('<svg viewBox="0 0 120 120" xmlns="http://www.w3.org/2000/svg">'
            f'<circle cx="31" cy="60" r="24" fill="#FFFFFF" stroke="{KOBALT}" stroke-width="10"/>'
            f'<circle cx="38" cy="61" r="11" fill="{KOBALT}"/>'
            f'<circle cx="89" cy="60" r="24" fill="#FFFFFF" stroke="{KOBALT}" stroke-width="10"/>'
            f'<circle cx="96" cy="61" r="11" fill="{KOBALT}"/></svg>')


def logo_html(yazi_rem: float, hareketli: bool = False) -> str:
    """Logo: "Good to Know" yazısında "Good"un iki "o"su sağa, yani geleceğe bakan iki göz.
    Gözler yazıyla birlikte büyüyüp küçülür (em). hareketli=True ise gözler etrafa bakıp kırpılır
    (bkz. _goz). st.html SVG etiketlerini temizlediği için gözler resim (data URI) olarak gömülür."""
    import base64
    kaynak = "data:image/svg+xml;base64," + base64.b64encode(_goz(hareketli).encode()).decode()
    goz = f'<img src="{kaynak}" alt="" style="width:.62em;height:.62em;margin:0 .02em;vertical-align:baseline">'
    return (f'<span role="img" aria-label="{UYGULAMA_ADI}" style="font-size:{yazi_rem}rem;font-weight:700;'
            f'letter-spacing:-.03em;color:{KOBALT};white-space:nowrap;line-height:1.1">G{goz}{goz}d to Know</span>')


def dur() -> None:
    """Sayfayı erken bitirir (st.stop), ama önce sayfa altını çizer; böylece her sayfada görünür.
    Bir sütunun içinden değil, sayfanın ana akışından çağrılmalı."""
    sayfa_alti()
    st.stop()


def sayfa_alti() -> None:
    """Her sayfanın en altındaki bölüm: logo, kısa açıklama ve bilgi sayfaları."""
    st.divider()
    sol, sag = st.columns([3, 1], gap="large")
    with sol:
        st.html(logo_html(yazi_rem=1.1))
        st.caption("Oteller için iptal tahmini: riskli rezervasyonu önceden görün.")
    with sag:
        st.caption("BİLGİ")
        st.page_link("pages/2_Analiz.py", label="Analiz")
        st.page_link("pages/4_Model.py", label="Model")