"""Geçmiş rezervasyonlarda iptallerin nerede yoğunlaştığını gösteren analiz sayfası.

Modele bağlı değildir: ortak build_dataset() ile alınan temiz veriden çizilir.
Oranlar rezervasyon başınadır (her satır grup_buyuklugu kadar sayılır), ölçümle aynı mantık.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import altair as alt
import pandas as pd
import streamlit as st

import ortak
from alanlar import AYLAR_EN, DEPOZITO, OTEL

ortak.sayfa_ayari("Analiz")

otel = ortak.otel_ayari()

AYLAR_TR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz",
            "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
AY_ADI = dict(zip(AYLAR_EN, AYLAR_TR))

# EDA (01_eda_temizlik) ile aynı aralıklar
LEAD_SINIRLAR = [-1, 30, 90, 180, 365, float("inf")]
LEAD_ETIKETLER = ["0–30 gün", "31–90 gün", "91–180 gün", "181–365 gün", "365+ gün"]

SEGMENT = {
    "Online TA": "Online acente",
    "Offline TA/TO": "Seyahat acentesi / tur operatörü",
    "Groups": "Grup",
    "Direct": "Doğrudan otel",
    "Corporate": "Kurumsal",
    "Complementary": "Ücretsiz konaklama",
    "Aviation": "Havayolu ekibi",
}

AZ_KAYIT = 300          # bundan az rezervasyonu olan kategorinin oranı güvenilir sayılmaz
# Tek seri kobalt, ortalama çizgisi taş grisi (tema: app/.streamlit/config.toml)
RENK = {"seri": ortak.KOBALT, "ikincil": ortak.TAS_GRISI}


@st.cache_data(show_spinner="Veri yükleniyor...")
def veri_yukle() -> pd.DataFrame:
    from src.preprocessing.pipeline import build_dataset
    df = build_dataset(ozellikler=False)
    return df[["hotel", "is_canceled", "lead_time", "arrival_date_month",
               "deposit_type", "market_segment", "grup_buyuklugu"]]


def yuzde(oran: float) -> str:
    return "%" + f"{oran * 100:.1f}".replace(".", ",")


def sayi(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def oran_tablosu(df: pd.DataFrame, sutun: str, sira=None) -> pd.DataFrame:
    """Kategori başına rezervasyon sayısı ve iptal oranı (rezervasyon başına)."""
    w = df["grup_buyuklugu"]
    t = pd.DataFrame({
        "rezervasyon": w.groupby(df[sutun], observed=True).sum(),
        "iptal": (w * df["is_canceled"]).groupby(df[sutun], observed=True).sum(),
    })
    t["oran"] = t["iptal"] / t["rezervasyon"]
    t = t.reindex([k for k in sira if k in t.index]) if sira else t.sort_values("oran", ascending=False)
    t = t.reset_index().rename(columns={sutun: "kategori"})
    t["kategori"] = t["kategori"].astype(str)
    t["oran_metin"] = t["oran"].map(yuzde)
    t["rezervasyon_metin"] = t["rezervasyon"].astype(int).map(sayi)
    return t


def cubuk_grafik(t: pd.DataFrame, ortalama: float, yatay: bool, eksen_basligi: str) -> alt.LayerChart:
    """Tek renkli çubuklar + kesikli ortalama çizgisi. Üzerine gelince ayrıntı gösterir."""
    kategori = alt.X if not yatay else alt.Y
    deger = alt.Y if not yatay else alt.X
    ust_sinir = min(max(t["oran"].max(), ortalama) * 1.1, 1.0)
    renk = RENK
    eksen_orani = alt.Axis(title="İptal oranı", labelExpr="'%' + format(datum.value * 100, '.0f')",
                           grid=True, tickCount=5)

    cubuklar = alt.Chart(t).mark_bar(color=renk["seri"], cornerRadiusEnd=2).encode(
        kategori("kategori:N", sort=list(t["kategori"]), title=eksen_basligi,
                 scale=alt.Scale(paddingInner=0.3),
                 axis=alt.Axis(labelLimit=260, labelAngle=0, grid=False, labelOverlap=False,
                               # dikey grafikte çok kategori varsa (aylar) ilk üç harf: hepsi sığsın
                               labelExpr="substring(datum.label, 0, 3)" if not yatay and len(t) > 6
                               else "datum.label")),
        deger("oran:Q", axis=eksen_orani, scale=alt.Scale(domain=[0, ust_sinir])),
        tooltip=[alt.Tooltip("kategori:N", title=eksen_basligi),
                 alt.Tooltip("oran_metin:N", title="İptal oranı"),
                 alt.Tooltip("rezervasyon_metin:N", title="Rezervasyon")],
    )

    cizgi_veri = pd.DataFrame({"oran": [ortalama], "etiket": [f"Ortalama {yuzde(ortalama)}"]})
    cizgi = alt.Chart(cizgi_veri).mark_rule(color=renk["ikincil"], strokeDash=[4, 4], strokeWidth=1.5)
    etiket = alt.Chart(cizgi_veri).mark_text(
        color=renk["ikincil"], fontSize=11, align="left", dx=4, baseline="bottom", dy=-4,
    ).encode(text="etiket:N")
    if yatay:   # yazı çubukların üstüne binmesin diye çizim alanının üst kenarının dışında
        cizgi = cizgi.encode(x="oran:Q")
        etiket = etiket.encode(x="oran:Q", y=alt.value(0))
    else:
        cizgi = cizgi.encode(y="oran:Q")
        etiket = etiket.encode(y="oran:Q", x=alt.value(0))

    yukseklik = 40 * len(t) + 60 if yatay else 300
    return (cubuklar + cizgi + etiket).properties(height=yukseklik).configure_view(stroke=None)


def bolum(kap, baslik: str, soru: str, t: pd.DataFrame, ortalama: float, yatay: bool,
          eksen_basligi: str, yorum: str) -> None:
    with kap:
        _bolum(baslik, soru, t, ortalama, yatay, eksen_basligi, yorum)


def _bolum(baslik: str, soru: str, t: pd.DataFrame, ortalama: float, yatay: bool,
           eksen_basligi: str, yorum: str) -> None:
    st.subheader(baslik)
    st.caption(soru)
    st.altair_chart(cubuk_grafik(t, ortalama, yatay, eksen_basligi), width="stretch")
    st.write(yorum)
    az = t[t["rezervasyon"] < AZ_KAYIT]
    if len(az):
        liste = ", ".join(f"{k} ({n})" for k, n in zip(az["kategori"], az["rezervasyon_metin"]))
        st.caption(f"Az rezervasyon olduğu için oranı güvenilir değil: {liste}.")
    with st.expander("Tablo olarak göster"):
        st.dataframe(
            t[["kategori", "rezervasyon", "iptal", "oran"]].rename(columns={
                "kategori": eksen_basligi, "rezervasyon": "Rezervasyon",
                "iptal": "İptal", "oran": "İptal oranı"}),
            hide_index=True, width="stretch",
            column_config={"İptal oranı": st.column_config.NumberColumn(format="percent")},
        )


def en_yuksek_dusuk(t: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    guvenilir = t[t["rezervasyon"] >= AZ_KAYIT]
    return guvenilir.loc[guvenilir["oran"].idxmax()], guvenilir.loc[guvenilir["oran"].idxmin()]


# ---------------------------------------------------------------- sayfa
tum = veri_yukle()
df = tum[tum["hotel"] == otel]
w = df["grup_buyuklugu"]
ortalama = (w * df["is_canceled"]).sum() / w.sum()
diger_otel = tum[tum["hotel"] != otel]
diger_oran = (diger_otel["grup_buyuklugu"] * diger_otel["is_canceled"]).sum() / diger_otel["grup_buyuklugu"].sum()
diger_ad = OTEL[diger_otel["hotel"].iloc[0]].lower()

st.title("Analiz")
st.write(
    f"Veri setinde {OTEL[otel].lower()} için 2015–2017 arasında {sayi(int(w.sum()))} rezervasyon var; "
    f"bunların {sayi(int((w * df['is_canceled']).sum()))} tanesi iptal edilmiş "
    f"({yuzde(ortalama)}). Aşağıdaki grafikler iptallerin nerede yoğunlaştığını gösterir."
)
st.caption(f"Karşılaştırma için {diger_ad}nde iptal oranı {yuzde(diger_oran)}. "
           "Otel türünü sol menüden değiştirebilirsiniz.")

ust_sol, ust_sag = st.columns(2, gap="large")
alt_sol, alt_sag = st.columns(2, gap="large")

# Aylar
t_ay = oran_tablosu(df.assign(ay=df["arrival_date_month"].map(AY_ADI)), "ay", sira=AYLAR_TR)
yuksek, dusuk = en_yuksek_dusuk(t_ay)
bolum(ust_sol, "Aylara göre", "Giriş ayına göre iptal oranı: hangi dönemlerde daha dikkatli olmalı?",
      t_ay, ortalama, yatay=False, eksen_basligi="Giriş ayı",
      yorum=f"İptal en çok {yuksek['kategori']} ({yuksek['oran_metin']}), en az "
            f"{dusuk['kategori']} ({dusuk['oran_metin']}) girişli rezervasyonlarda.")

# Rezervasyonun ne kadar önceden yapıldığı
lead = pd.cut(df["lead_time"], LEAD_SINIRLAR, labels=LEAD_ETIKETLER)
t_lead = oran_tablosu(df.assign(lead=lead), "lead", sira=LEAD_ETIKETLER)
ilk, son = t_lead.iloc[0], t_lead.iloc[-1]
bolum(ust_sag, "Rezervasyonun ne kadar önceden yapıldığı",
      "Girişten kaç gün önce yapılan rezervasyonlar daha çok iptal ediliyor?",
      t_lead, ortalama, yatay=False, eksen_basligi="Girişe kalan süre",
      yorum=f"Girişe {ilk['kategori']} kala yapılan rezervasyonlarda iptal oranı "
            f"{ilk['oran_metin']}, {son['kategori']} önceden yapılanlarda {son['oran_metin']}. "
            "Girişten çok önce yapılan rezervasyonlar daha riskli.")

# Depozito
t_dep = oran_tablosu(df.assign(depozito=df["deposit_type"].map(DEPOZITO)), "depozito")
iade_yok = df[df["deposit_type"] == "Non Refund"]
iade_yok_oran = t_dep.loc[t_dep["kategori"] == DEPOZITO["Non Refund"], "oran_metin"].iloc[0]
grup_acente_payi = (iade_yok["grup_buyuklugu"]
                    * iade_yok["market_segment"].isin(["Groups", "Offline TA/TO"])).sum() / iade_yok["grup_buyuklugu"].sum()
bolum(alt_sol, "Depozito türüne göre", "Depozito türü iptal oranını nasıl değiştiriyor?",
      t_dep, ortalama, yatay=True, eksen_basligi="Depozito",
      yorum=f"İade edilmez depozitolu rezervasyonlarda iptal oranı {iade_yok_oran}. "
            "Depozitonun iptali azaltması beklenirdi, veride tersi görülüyor. Bu rezervasyonların "
            f"büyük kısmı ({yuzde(grup_acente_payi)}) grup ya da seyahat acentesi rezervasyonu.")

# Kaynak
t_seg = oran_tablosu(df.assign(kaynak=df["market_segment"].map(SEGMENT)), "kaynak")
yuksek, dusuk = en_yuksek_dusuk(t_seg)
bolum(alt_sag, "Rezervasyon kaynağına göre", "Rezervasyon nereden geldiğinde iptal daha sık?",
      t_seg, ortalama, yatay=True, eksen_basligi="Kaynak",
      yorum=f"İptal en çok {yuksek['kategori'].lower()} ({yuksek['oran_metin']}), en az "
            f"{dusuk['kategori'].lower()} ({dusuk['oran_metin']}) rezervasyonlarında.")

st.divider()
st.caption(
    "Kaynak: Hotel Booking Demand veri seti, ekibin ortak temizlik adımlarından geçmiş hali. "
    "Birebir aynı tekrarlanan kayıtlar tek satırda birleştirildiği için oranlar her "
    "rezervasyon bir kez sayılarak hesaplanır. Bu sayfa modelin tahminlerini değil, geçmiş "
    "verinin özetini gösterir."
)

ortak.sayfa_alti()
