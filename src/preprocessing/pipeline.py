"""
Ortak veri hazırlama fonksiyonu: herkes temiz veriyi buradan alır.

    from src.preprocessing.pipeline import build_dataset
    df = build_dataset()

Bölme (train / validation / test) burada yapılmaz, model tarafının bölme kodunda yapılır.
"""
import pandas as pd

from src.data import load_raw
from src.preprocessing.data_quality import clean_invalid_records
from src.preprocessing.leakage import drop_leakage_columns
from src.preprocessing.missing import handle_missing
from src.preprocessing.group_features import (
    group_duplicates,
    add_has_company
)
from src.preprocessing.features import (
    birlestir_nadir_kategoriler,
    add_tatil_konaklama,
    add_hafta_sonu_gelis,
    add_toplam_gece,
    add_toplam_misafir,
    add_adr_kisi_basi,
    add_segment_lead,
    add_segment_gece,
    add_kanal_fiyat,
    add_adr_oran,
)

# Yeni özellik sütunları (ozellikler=False ile çıkarılanlar)
# adr_oran build_dataset() içinde üretilmez: bölmeden sonra yalnızca eğitimden öğrenilir
# (features.adr_ortalamalarini_ogren / add_adr_oran). Özelliksiz sürümde X_y() onu da atsın diye listede.
YENI_OZELLIKLER = [
    "tatil_konaklama",
    "hafta_sonu_gelis",
    "toplam_gece",
    "toplam_misafir",
    "adr_kisi_basi",
    "segment_lead",
    "segment_gece",
    "kanal_fiyat",
    "adr_oran",
    "has_company",
]

# Veride bulunan ama modele girdi olarak VERİLMEMESİ gereken sütunlar
# grup_buyuklugu: satırın kaç aynı rezervasyonu temsil ettiği. Rezervasyon anında
# bilinmez ve büyük gruplar topluca iptal edildiği için iptali ele verebilir.
# İstenirse örnek ağırlığı (sample_weight) olarak kullanılabilir.
# arrival_date_year: yalnızca yil=True ile gelir, zaman bölmesi içindir. Sızıntı değil ama
# gelecek yıllara genellenmediği için modele verilmez (bkz. 03, test 2.8).
MODEL_DISI = ["grup_buyuklugu", "arrival_date_year"]

# Özellik seçiminde elenen sütunlar (bkz. 12_ozellik_secimi): veride kalıyor, modele girdi olarak verilmiyor.
# toplam_gece ve toplam_misafir mevcut sütunları tekrar ediyor (stays_in_week_nights 0,90, adults 0,84),
# adr_kisi_basi hiçbir modelde katkı vermedi. toplam_gece, segment_gece hesabında kullanılmaya devam ediyor.
SECILMEYEN_OZELLIKLER = ["toplam_gece", "toplam_misafir", "adr_kisi_basi"]


def build_dataset(grupla: bool = True, ozellikler: bool = True, yil: bool = False) -> pd.DataFrame:
    """
    Ham veriden modele hazır, bölünmemiş temiz veri setini üretir.

    Adımlar (sıra önemli):
    1. load_raw                 – ham veri
    2. clean_invalid_records    – hatalı kayıtlar
    3. add_tatil_konaklama,
       add_hafta_sonu_gelis     – arrival_date_year'a ihtiyaç duydukları için sızıntı adımından ÖNCE
    4. drop_leakage_columns     – sızıntılı sütunlar (yıl dahil) çıkarılır
    5. handle_missing           – eksik değerler, has_agent, company silinir
       birlestir_nadir_kategoriler – nadir kategoriler "Diğer"e alınır (L oda tipi, bkz. 08 bölüm 5)
    6. group_duplicates         – tekrarlı satırlar tek satıra iner, grup_buyuklugu eklenir (grupla=True ise)
    7. diğer yeni özellikler    – toplam_gece, toplam_misafir, adr_kisi_basi, segment_lead, segment_gece, kanal_fiyat

    Parametreler
    - grupla: False ise tekrarlı satırlar olduğu gibi kalır (grup_buyuklugu sütunu olmaz).
    - ozellikler: False ise yeni özellik sütunları çıkarılır (özellikli / özelliksiz F1 karşılaştırması için).
      Satırlar iki durumda da aynıdır, yalnızca sütunlar değişir.
    - yil: True ise arrival_date_year sütunu da döner (zaman bölmesi deneyi için: 2015-16 eğitim, 2017 test).
      Yıl gruplamayı değiştirmez (farklı yılları birleştiren grup yok), satırlar yil=False ile aynıdır.

    Notlar
    - MODEL_DISI listesindeki sütunlar (grup_buyuklugu, arrival_date_year) modele girdi olarak verilmemelidir.
    - SECILMEYEN_OZELLIKLER (toplam_gece, toplam_misafir, adr_kisi_basi) veride kalır ama X_y() onları modele vermez (bkz. 12).
    - adr_oran gibi veriden öğrenen özellikler burada yoktur; bölmeden sonra yalnızca train'den hesaplanmalıdır.
    """
    df = load_raw()
    df = clean_invalid_records(df)
    df = add_tatil_konaklama(df)
    df = add_hafta_sonu_gelis(df)
    yil_sutunu = df["arrival_date_year"]   # sızıntı adımında silinmeden önce saklanır
    df = drop_leakage_columns(df)
    df = add_has_company(df)
    df = handle_missing(df)
    df = birlestir_nadir_kategoriler(df)
    if yil:
        df["arrival_date_year"] = yil_sutunu.loc[df.index]
    if grupla:
        df = group_duplicates(df)

    df = add_toplam_gece(df)
    df = add_toplam_misafir(df)
    df = add_adr_kisi_basi(df)
    df = add_segment_lead(df)
    df = add_segment_gece(df)
    df = add_kanal_fiyat(df)

    if not ozellikler:
        df = df.drop(columns=YENI_OZELLIKLER, errors="ignore")   # adr_oran burada henüz yok

    return df.reset_index(drop=True)


def ozellikleri_ekle(df: pd.DataFrame, adr_ortalamalari: dict | None = None) -> pd.DataFrame:
    """
    Temizlenmiş ham satırlara modelin kullandığı yeni özellikleri ekler (arayüz için).

    Arayüzde formdan gelen rezervasyon bu fonksiyondan geçirilir; böylece özellikler eğitimdeki
    ile aynı fonksiyonlarla hesaplanır. build_dataset() ile aynı sonucu verdiği notebook 19'da kontrol ediliyor.

    Girdi: ham veri sütunları (sızıntılı sütunlar ve previous_cancellations olmadan) ve
    - arrival_date_year: tatil ve hafta sonu gelişi için gerekli, modele verilmez
    - has_agent, has_company: 0/1
    adr_ortalamalari: final model paketindeki "adr_ortalamalari". Verilirse adr_oran da eklenir.

    Adımlar build_dataset() ile aynı sırada: tatil_konaklama, hafta_sonu_gelis,
    birlestir_nadir_kategoriler (L -> Diğer), toplam_gece, toplam_misafir, adr_kisi_basi,
    segment_lead, segment_gece, kanal_fiyat, (adr_oran).
    Modele girecek sütunları seçmek çağıranın işidir (paket["ozellikler"]).
    Orijinal veri setini değiştirmez.
    """
    df = add_tatil_konaklama(df)
    df = add_hafta_sonu_gelis(df)
    df = birlestir_nadir_kategoriler(df)
    df = add_toplam_gece(df)
    df = add_toplam_misafir(df)
    df = add_adr_kisi_basi(df)
    df = add_segment_lead(df)
    df = add_segment_gece(df)
    df = add_kanal_fiyat(df)
    if adr_ortalamalari is not None:
        df = add_adr_oran(df, adr_ortalamalari)
    return df