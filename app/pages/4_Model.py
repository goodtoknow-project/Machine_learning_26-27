"""Modelin başarısını gösteren sayfa (künye 6.1: metrik karşılaştırma, karmaşıklık matrisi, öznitelik önemi).

Sayılar ve grafikler 16_degerlendirme_grafikleri.ipynb'nin kaydettiği dosyalardan okunur
(reports/model_skorlari.csv, reports/model_onem_final.csv, reports/figures/model_*_final*.png).
Hepsi doğrulama setinde ve rezervasyon başına; test seti kullanılmadı.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import altair as alt
import pandas as pd
import streamlit as st

import ortak
import tahmin
from alanlar import GEREKCE_GRUBU, OTEL

ortak.sayfa_ayari("Model")

ortak.kenar_cubugu()
paket = ortak.model_getir()
if paket is None:
    ortak.dur()

RAPOR = tahmin.ROOT / "reports"
SKORLAR = RAPOR / "model_skorlari.csv"
ONEM = RAPOR / "model_onem_final.csv"
KARISIKLIK = RAPOR / "figures" / "model_karisiklik_final_lightgbm.png"
EGRILER = RAPOR / "figures" / "model_roc_pr_karsilastirma_final.png"
FINAL_AD = "LightGBM (ayarlı, final)"


def ondalik(x: float, basamak: int = 3) -> str:
    return f"{x:.{basamak}f}".replace(".", ",")


st.title("Model")

eksik = [p.name for p in (SKORLAR, ONEM, KARISIKLIK, EGRILER) if not p.exists()]
if eksik:
    st.write("Bu sayfanın tabloları ve grafikleri henüz oluşturulmamış: "
             "notebooks/16_degerlendirme_grafikleri.ipynb çalıştırılınca oluşur.")
    st.caption("Eksik: " + ", ".join(eksik))
    ortak.dur()

skor = paket["dogrulama_skoru"]
esik = paket["esikler"]
st.write(
    f"Uygulama, hiperparametreleri 5 katlı çapraz doğrulamayla ayarlanmış bir LightGBM modeli kullanıyor. "
    f"Model yalnızca eğitim verisiyle eğitildi; aşağıdaki sonuçlar modelin hiç görmediği doğrulama "
    f"rezervasyonlarında ölçüldü. Her otelin kendi karar eşiği var "
    f"({OTEL['City Hotel'].lower()} {ondalik(esik['City Hotel'], 2)}, "
    f"{OTEL['Resort Hotel'].lower()} {ondalik(esik['Resort Hotel'], 2)}). "
    f"F1 {ondalik(skor['Genel'])}: {OTEL['City Hotel'].lower()} {ondalik(skor['City Hotel'])}, "
    f"{OTEL['Resort Hotel'].lower()} {ondalik(skor['Resort Hotel'])}."
)

# --- Modellerin karşılaştırması ------------------------------------------------
st.subheader("Modellerin karşılaştırması")
t = pd.read_csv(SKORLAR)
SUTUNLAR = [("f1", "F1"), ("f1_tek", "F1 (tek rezervasyon)"), ("precision", "Precision"),
            ("recall", "Recall"), ("roc_auc", "ROC-AUC"), ("pr_auc", "PR-AUC")]


def satir(r) -> str:
    final = r["model"] == FINAL_AD
    stil = f"border-left:3px solid {ortak.KOBALT};padding-left:.6rem" if final else "padding-left:.6rem"
    hucreler = "".join(f'<td style="padding:.45rem .6rem;text-align:right">{ondalik(r[k])}</td>' for k, _ in SUTUNLAR)
    esik_metin = "otele göre" if final else ondalik(float(r["esik"]), 2)
    return (f'<tr style="border-top:1px solid #D6DCE4;{"font-weight:600" if final else ""}">'
            f'<td style="padding:.45rem 0;{stil}">{r["model"]}</td>'
            f'<td style="padding:.45rem .6rem;text-align:right">{esik_metin}</td>{hucreler}</tr>')


baslik = "".join(f'<th style="font-weight:400;padding:.3rem .6rem;text-align:right">{ad}</th>' for _, ad in SUTUNLAR)
st.html(f"""
<table style="border-collapse:collapse;width:100%;color:{ortak.MUREKKEP};font-variant-numeric:tabular-nums">
  <thead><tr style="font-size:.85rem;color:{ortak.TAS_GRISI}">
    <th style="font-weight:400;padding:.3rem 0;text-align:left">Model</th>
    <th style="font-weight:400;padding:.3rem .6rem;text-align:right">Eşik</th>{baslik}</tr></thead>
  <tbody>{''.join(satir(r) for _, r in t.iterrows())}</tbody>
</table>""")
st.caption(
    "F1: iptalleri yakalama (recall) ile \"iptal\" denenlerin doğru çıkması (precision) arasındaki denge; "
    "projenin ana ölçütü. F1 (tek rezervasyon): yalnızca tekrarı olmayan rezervasyonlarda F1. "
    "ROC-AUC ve PR-AUC eşikten bağımsızdır: model rezervasyonları iptal olasılığına göre ne kadar iyi sıralıyor. "
    "İlk beş model varsayılan ayarlarla eğitildi, eşikleri doğrulama verisinde seçildi; bu yüzden F1'leri "
    "biraz iyimserdir. Final modelin eşikleri eğitim verisinde seçildi ve doğrulamada değiştirilmedi."
)
st.image(str(EGRILER), width="stretch")
st.caption("Sol: yakalanan iptal oranı ile yanlış alarm oranı (ROC). Sağ: yakalanan iptal oranı ile "
           "\"iptal\" denenlerin doğru çıkma oranı (precision-recall). Üstte kalan eğri daha iyi; "
           "noktalar modellerin eşikte durduğu yer.")

# --- Karmaşıklık matrisi ve öznitelik önemi ---------------------------------------
sol, sag = st.columns([2, 3], gap="large")
with sol:
    st.subheader("Karmaşıklık matrisi")
    st.image(str(KARISIKLIK), width="stretch")
    st.caption("Doğrulamadaki rezervasyonlar, final modelin kararına göre. Sağ üst: gelecek misafire "
               "\"iptal edecek\" denen rezervasyonlar (yanlış alarm). Sol alt: modelin kaçırdığı iptaller.")

with sag:
    st.subheader("Öznitelik önemi")
    onem = pd.read_csv(ONEM).head(12)
    onem["bilgi"] = [f"{GEREKCE_GRUBU.get(s, s)} ({s})" for s in onem["sutun"]]
    onem["onem_metin"] = onem["onem"].map(lambda x: ondalik(x))
    grafik = (alt.Chart(onem).mark_bar(color=ortak.KOBALT)
              .encode(x=alt.X("onem:Q", title="ROC-AUC düşüşü (bilgi karıştırılınca)",
                              axis=alt.Axis(labelExpr="replace(format(datum.value, '.2f'), '.', ',')")),
                      y=alt.Y("bilgi:N", sort=None, title=None, axis=alt.Axis(labelLimit=320)),
                      tooltip=[alt.Tooltip("bilgi:N", title="Bilgi"), alt.Tooltip("onem_metin:N", title="Düşüş")])
              .properties(height=alt.Step(26)))
    st.altair_chart(grafik, width="stretch")
    st.caption("Bir bilginin değerleri rezervasyonlar arasında karıştırılınca modelin başarısı ne kadar "
               "düşüyor: uzun çubuk, model için önemli bilgi demektir. En önemli 12 bilgi gösteriliyor. "
               "Birbirine benzeyen bilgiler (örneğin fiyat ve fiyatın dönem ortalamasına oranı) önemi "
               "paylaşır, bu yüzden tek başlarına olduğundan az önemli görünebilir.")

ortak.sayfa_alti()