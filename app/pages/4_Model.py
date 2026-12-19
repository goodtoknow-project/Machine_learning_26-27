"""Modelin başarısını gösteren sayfa (künye 6.1: metrik karşılaştırma, karmaşıklık matrisi, öznitelik önemi).

Sayılar ve grafikler 16_degerlendirme_grafikleri.ipynb'nin kaydettiği dosyalardan okunur
(reports/model_skorlari.csv, reports/model_onem_final.csv, reports/figures/model_*_final*.png).
Bunlar doğrulama setinde ve rezervasyon başına. Test seti model, eşik ve kalibrasyon seçiminde
kullanılmadı; final ölçüm için 23_final_degerlendirme.ipynb'de bir kez açıldı. O ölçümün sonucu
(reports/test_skoru.csv) teknik ayrıntılarda doğrulamanın yanında gösterilir.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import altair as alt
import pandas as pd
import streamlit as st

import ortak
import tahmin
from alanlar import OTEL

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
TEST = RAPOR / "test_skoru.csv"  # 23_final_degerlendirme.ipynb kaydeder
FINAL_AD = "LightGBM (ayarlı, final)"

# Öznitelik önemi grafiğinde her sütunun kendi adı. Tek Rezervasyon'daki gerekçe, benzer sütunları
# bir başlıkta toplar (alanlar.GEREKCE_GRUBU); burada ise her sütun ayrı bir çubuk olduğu için
# başlıklar tekrar etmesin diye her birinin ayrı adı var.
ONEM_ADI = {
    "hotel": "Otel türü",
    "lead_time": "Rezervasyonun ne kadar önceden yapıldığı",
    "arrival_date_month": "Giriş ayı",
    "arrival_date_week_number": "Giriş haftası",
    "arrival_date_day_of_month": "Girişin ayın kaçına denk geldiği",
    "stays_in_weekend_nights": "Hafta sonu gece sayısı",
    "stays_in_week_nights": "Hafta içi gece sayısı",
    "adults": "Yetişkin sayısı",
    "children": "Çocuk sayısı",
    "babies": "Bebek sayısı",
    "meal": "Pansiyon",
    "market_segment": "Rezervasyon kaynağı",
    "distribution_channel": "Dağıtım kanalı",
    "is_repeated_guest": "Misafir daha önce kalmış mı",
    "previous_bookings_not_canceled": "Önceki iptal edilmeyen rezervasyonlar",
    "reserved_room_type": "Oda tipi",
    "deposit_type": "Depozito",
    "days_in_waiting_list": "Bekleme listesinde geçen gün",
    "customer_type": "Müşteri türü",
    "adr": "Gecelik fiyat",
    "tatil_konaklama": "Resmi tatile denk gelmesi",
    "hafta_sonu_gelis": "Hafta sonu gelişi",
    "has_company": "Şirket kaydı var mı",
    "has_agent": "Acente kaydı var mı",
    "segment_lead": "Kaynak ve önceden yapılma süresi birlikte",
    "segment_gece": "Kaynak ve gece sayısı birlikte",
    "kanal_fiyat": "Kanal ve gecelik fiyat birlikte",
    "adr_oran": "Fiyatın dönem ortalamasına göre durumu",
}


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
t = pd.read_csv(SKORLAR)
final = t[t["model"] == FINAL_AD].iloc[0]


def kesir(oran: float) -> tuple[int, int]:
    """Oranı ona en yakın basit kesirle söyler (0,659 -> 2/3), sayfadaki sade cümleler için."""
    adaylar = [(1, 2), (2, 3), (3, 4), (4, 5), (1, 3), (1, 4), (3, 5)]
    return min(adaylar, key=lambda k: abs(k[0] / k[1] - oran))


# Sayılara gelen ekler (ünlü uyumu): 3'te, 2'sinde, 3'ünü ...
EK_DE = {2: "'de", 3: "'te", 4: "'te", 5: "'te"}
EK_SINDE = {1: "'inde", 2: "'sinde", 3: "'ünde", 4: "'ünde"}
EK_UNU = {1: "'ini", 2: "'sini", 3: "'ünü", 4: "'ünü"}


def kart(buyuk: str, cumle: str, alt_metin: str) -> str:
    return (f'<div style="height:100%;box-sizing:border-box;background:#FFFFFF;border:1px solid #D6DCE4;'
            f'border-radius:8px;padding:1.1rem 1.2rem;color:{ortak.MUREKKEP}">'
            f'<div style="font-size:2.3rem;font-weight:700;line-height:1.1;color:{ortak.KOBALT}">{buyuk}</div>'
            f'<div style="margin-top:.4rem;font-size:1rem">{cumle}</div>'
            f'<div style="margin-top:.5rem;font-size:.85rem;color:{ortak.TAS_GRISI}">{alt_metin}</div></div>')


st.write("Uygulamanın kullandığı modelin, eğitimde hiç görmediği rezervasyonlardaki başarısı.")

p_pay, p_payda = kesir(final["precision"])
r_pay, r_payda = kesir(final["recall"])
k1, k2, k3 = st.columns(3)
with k1:
    st.html(kart(f"{p_payda}{EK_DE[p_payda]} {p_pay}",
                 f'Model "iptal" dediğinde {p_payda} seferden {p_pay}{EK_SINDE[p_pay]} haklı çıkıyor.',
                 f"Precision {ondalik(final['precision'])}"))
with k2:
    st.html(kart(f"{r_payda}{EK_DE[r_payda]} {r_pay}", f"Her {r_payda} iptalden {r_pay}{EK_UNU[r_pay]} önceden yakalıyor.",
                 f"Recall {ondalik(final['recall'])}"))
with k3:
    st.html(kart(ondalik(skor["Genel"]), "İki otelde de çalışıyor: iptalleri yakalama ile doğru alarm "
                 "arasındaki denge (F1).",
                 f"{OTEL['City Hotel']} {ondalik(skor['City Hotel'])}, "
                 f"{OTEL['Resort Hotel'].lower()} {ondalik(skor['Resort Hotel'])}"))

# --- Öznitelik önemi ------------------------------------------------------------
st.subheader("Model en çok neye bakıyor?")
onem = pd.read_csv(ONEM).head(12)
onem["bilgi"] = [ONEM_ADI.get(s, s) for s in onem["sutun"]]
onem["onem_metin"] = onem["onem"].map(lambda x: ondalik(x))
ilk_uc = [ONEM_ADI.get(s, s).lower() for s in onem["sutun"].head(3)]
st.write(f"En önemli üç bilgi: {ilk_uc[0]}, {ilk_uc[1]} ve {ilk_uc[2]}.")
grafik = (alt.Chart(onem).mark_bar(color=ortak.KOBALT)
          .encode(x=alt.X("onem:Q", title="ROC-AUC düşüşü (bilgi karıştırılınca)",
                          axis=alt.Axis(tickCount=6, labelExpr="replace(format(datum.value, '.2f'), '.', ',')")),
                  y=alt.Y("bilgi:N", sort=None, title=None, axis=alt.Axis(labelLimit=320)),
                  tooltip=[alt.Tooltip("bilgi:N", title="Bilgi"), alt.Tooltip("sutun:N", title="Veri setindeki adı"),
                           alt.Tooltip("onem_metin:N", title="Düşüş")])
          .properties(height=alt.Step(26)))
st.altair_chart(grafik, width="stretch")
st.caption("Bir bilginin değerleri rezervasyonlar arasında karıştırılınca modelin başarısı ne kadar "
           "düşüyor: uzun çubuk, model için önemli bilgi demektir. En önemli 12 bilgi gösteriliyor. "
           "Birbirine benzeyen bilgiler (örneğin fiyat ve fiyatın dönem ortalamasına oranı) önemi "
           "paylaşır, bu yüzden tek başlarına olduğundan az önemli görünebilir. Çubuğun üzerine "
           "gelince bilginin veri setindeki adı görünür.")

# --- Teknik ayrıntılar (kapalı) ---------------------------------------------------
SUTUNLAR = [("f1", "F1"), ("f1_tek", "F1 (tek rezervasyon)"), ("precision", "Precision"),
            ("recall", "Recall"), ("roc_auc", "ROC-AUC"), ("pr_auc", "PR-AUC")]


def satir(r) -> str:
    son = r["model"] == FINAL_AD
    stil = f"border-left:3px solid {ortak.KOBALT};padding-left:.6rem" if son else "padding-left:.6rem"
    hucreler = "".join(f'<td style="padding:.45rem .6rem;text-align:right">{ondalik(r[k])}</td>' for k, _ in SUTUNLAR)
    esik_metin = "otele göre" if son else ondalik(float(r["esik"]), 2)
    return (f'<tr style="border-top:1px solid #D6DCE4;{"font-weight:600" if son else ""}">'
            f'<td style="padding:.45rem 0;{stil}">{r["model"]}</td>'
            f'<td style="padding:.45rem .6rem;text-align:right">{esik_metin}</td>{hucreler}</tr>')


baslik = "".join(f'<th style="font-weight:400;padding:.3rem .6rem;text-align:right">{ad}</th>' for _, ad in SUTUNLAR)

# Doğrulama ve test yan yana (final model). Doğrulama: skor tablosunun final satırı ve paketteki otel
# skorları; test: 23_final_degerlendirme.ipynb'nin kaydettiği tek ölçüm.
TEST_SATIRLARI = [("F1", "f1", "Genel"), (f"F1, {OTEL['City Hotel'].lower()}", "City Hotel", "City Hotel"),
                  (f"F1, {OTEL['Resort Hotel'].lower()}", "Resort Hotel", "Resort Hotel"),
                  ("F1 (tek rezervasyon)", "f1_tek", "f1_tek"), ("Precision", "precision", "precision"),
                  ("Recall", "recall", "recall"), ("ROC-AUC", "roc_auc", "roc_auc"), ("PR-AUC", "pr_auc", "pr_auc")]


def test_tablosu(test: pd.Series) -> str:
    dogrulama = {**final.to_dict(), "City Hotel": skor["City Hotel"], "Resort Hotel": skor["Resort Hotel"]}
    hucre = 'style="padding:.45rem .6rem;text-align:right"'
    satirlar = "".join(
        f'<tr style="border-top:1px solid #D6DCE4"><td style="padding:.45rem 0">{ad}</td>'
        f'<td {hucre}>{ondalik(float(dogrulama[d]))}</td><td {hucre}>{ondalik(float(test[t]))}</td></tr>'
        for ad, d, t in TEST_SATIRLARI)
    return f"""
    <table style="border-collapse:collapse;width:100%;max-width:34rem;color:{ortak.MUREKKEP};font-variant-numeric:tabular-nums">
      <thead><tr style="font-size:.85rem;color:{ortak.TAS_GRISI}">
        <th style="font-weight:400;padding:.3rem 0;text-align:left">Ölçü</th>
        <th style="font-weight:400;padding:.3rem .6rem;text-align:right">Doğrulama<br>(modeli bununla seçtik)</th>
        <th style="font-weight:400;padding:.3rem .6rem;text-align:right">Test<br>(en sonda bir kez ölçüldü)</th></tr></thead>
      <tbody>{satirlar}</tbody>
    </table>"""


with st.expander("Teknik ayrıntılar: model karşılaştırması, test sonucu, eğriler ve karmaşıklık matrisi"):
    st.write(
        f"Model, hiperparametreleri 5 katlı çapraz doğrulamayla ayarlanmış bir LightGBM. Yalnızca eğitim "
        f"verisiyle eğitildi; sonuçlar doğrulama verisinde, rezervasyon başına ölçüldü. Her otelin kendi "
        f"karar eşiği var ({OTEL['City Hotel'].lower()} {ondalik(esik['City Hotel'], 2)}, "
        f"{OTEL['Resort Hotel'].lower()} {ondalik(esik['Resort Hotel'], 2)})."
    )
    st.markdown("**Modellerin karşılaştırması**")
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
    st.markdown("**Doğrulama ve test**")
    if TEST.exists():
        st.html(test_tablosu(pd.read_csv(TEST, index_col="olcu")["deger"]))
        st.caption(
            "Modeli, ayarlarını ve eşikleri doğrulama verisine bakarak seçtik; bu yüzden oradaki skorlar biraz "
            "iyimser olabilir. Test verisi hiçbir seçimde kullanılmadı: en sonda bir kez ölçüldü ve sonuca bakıp "
            "hiçbir şey değiştirilmedi. Testte F1 biraz düşük, sıralama gücü (ROC-AUC) neredeyse aynı. "
            f"{OTEL['Resort Hotel']}nde fark daha büyük: orada veri daha az, skor da verinin hangi parçasına "
            "bakıldığına göre çok oynuyor."
        )
    else:
        st.caption("Test sonucu henüz kaydedilmemiş: notebooks/23_final_degerlendirme.ipynb çalıştırılınca oluşur.")
    st.markdown("**ROC ve precision-recall eğrileri**")
    st.image(str(EGRILER), width="stretch")
    st.caption("Sol: yakalanan iptal oranı ile yanlış alarm oranı (ROC). Sağ: yakalanan iptal oranı ile "
               "\"iptal\" denenlerin doğru çıkma oranı (precision-recall). Üstte kalan eğri daha iyi; "
               "noktalar modellerin eşikte durduğu yer.")

    st.markdown("**Karmaşıklık matrisi**")
    sol, _ = st.columns([2, 3])
    with sol:
        st.image(str(KARISIKLIK), width="stretch")
    st.caption("Doğrulamadaki rezervasyonlar, final modelin kararına göre. Sağ üst: gelecek misafire "
               "\"iptal edecek\" denen rezervasyonlar (yanlış alarm). Sol alt: modelin kaçırdığı iptaller.")

ortak.sayfa_alti()