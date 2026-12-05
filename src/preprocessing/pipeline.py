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
from src.preprocessing.group_features import group_duplicates
from src.preprocessing.features import (
    add_tatil_konaklama,
    add_toplam_gece,
    add_toplam_misafir,
    add_adr_kisi_basi,
    add_segment_lead,
    add_segment_gece,
    add_kanal_fiyat,
)

# Yeni özellik sütunları (ozellikler=False ile çıkarılanlar)
YENI_OZELLIKLER = [
    "tatil_konaklama",
    "toplam_gece",
    "toplam_misafir",
    "adr_kisi_basi",
    "segment_lead",
    "segment_gece",
    "kanal_fiyat",
]

# Veride bulunan ama modele girdi olarak VERİLMEMESİ gereken sütunlar
# grup_buyuklugu: satırın kaç aynı rezervasyonu temsil ettiği. Rezervasyon anında
# bilinmez ve büyük gruplar topluca iptal edildiği için iptali ele verebilir.
# İstenirse örnek ağırlığı (sample_weight) olarak kullanılabilir.
MODEL_DISI = ["grup_buyuklugu"]


def build_dataset(grupla: bool = True, ozellikler: bool = True) -> pd.DataFrame:
    """
    Ham veriden modele hazır, bölünmemiş temiz veri setini üretir.

    Adımlar (sıra önemli):
    1. load_raw                 – ham veri
    2. clean_invalid_records    – hatalı kayıtlar
    3. add_tatil_konaklama      – arrival_date_year'a ihtiyaç duyduğu için sızıntı adımından ÖNCE
    4. drop_leakage_columns     – sızıntılı sütunlar (yıl dahil) çıkarılır
    5. handle_missing           – eksik değerler, has_agent, company silinir
    6. group_duplicates         – tekrarlı satırlar tek satıra iner, grup_buyuklugu eklenir (grupla=True ise)
    7. diğer yeni özellikler    – toplam_gece, toplam_misafir, adr_kisi_basi, segment_lead, segment_gece, kanal_fiyat

    Parametreler
    - grupla: False ise tekrarlı satırlar olduğu gibi kalır (grup_buyuklugu sütunu olmaz).
    - ozellikler: False ise yeni özellik sütunları çıkarılır (özellikli / özelliksiz F1 karşılaştırması için).
      Satırlar iki durumda da aynıdır, yalnızca sütunlar değişir.

    Notlar
    - MODEL_DISI listesindeki sütunlar (grup_buyuklugu) modele girdi olarak verilmemelidir.
    - adr_oran gibi veriden öğrenen özellikler burada yoktur; bölmeden sonra yalnızca train'den hesaplanmalıdır.
    """
    df = load_raw()
    df = clean_invalid_records(df)
    df = add_tatil_konaklama(df)
    df = drop_leakage_columns(df)
    df = handle_missing(df)
    if grupla:
        df = group_duplicates(df)

    df = add_toplam_gece(df)
    df = add_toplam_misafir(df)
    df = add_adr_kisi_basi(df)
    df = add_segment_lead(df)
    df = add_segment_gece(df)
    df = add_kanal_fiyat(df)

    if not ozellikler:
        df = df.drop(columns=YENI_OZELLIKLER)

    return df.reset_index(drop=True)