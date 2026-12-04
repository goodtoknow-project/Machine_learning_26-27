import pandas as pd


def add_toplam_gece(df: pd.DataFrame) -> pd.DataFrame:
    """
    Konaklamanın toplam gece sayısını ekler (hafta sonu + hafta içi).
    Orijinal veri setini değiştirmez.
    """
    df = df.copy()
    df["toplam_gece"] = df["stays_in_weekend_nights"] + df["stays_in_week_nights"]
    return df

def add_toplam_misafir(df: pd.DataFrame) -> pd.DataFrame:
    """
    Rezervasyondaki toplam kişi sayısını ekler (yetişkin + çocuk + bebek).
    Orijinal veri setini değiştirmez.
    """
    df = df.copy()
    df["toplam_misafir"] = df["adults"] + df["children"] + df["babies"]
    return df

def add_adr_kisi_basi(df: pd.DataFrame) -> pd.DataFrame:
    """
    Kişi başı gecelik fiyatı ekler (adr / toplam misafir).
    Sıfır misafirli kayıtlar temizlikte silindiği için sıfıra bölme olmaz.
    Orijinal veri setini değiştirmez.
    """
    df = df.copy()
    toplam_misafir = df["adults"] + df["children"] + df["babies"]
    df["adr_kisi_basi"] = df["adr"] / toplam_misafir
    return df


# Az kayıtlı segmentler, anlamca benzer büyük segmente katılıyor
SEGMENT_BIRLESTIR = {
    "Aviation": "Corporate",      # ikisi de iş amaçlı konaklama
    "Complementary": "Direct",    # ikisi de otelle doğrudan ilişki
}

# lead_time aralıkları: 1 hafta, 1 ay, 3 ay, 6 ay
LEAD_SINIRLAR = [-1, 7, 30, 90, 180, float("inf")]
LEAD_ETIKETLER = ["0-7", "8-30", "31-90", "91-180", "180+"]

def add_segment_lead(df: pd.DataFrame) -> pd.DataFrame:
    """
    Pazar segmenti ile rezervasyonun ne kadar önce yapıldığını birleştirir.
    Örnek değer: "Online TA | 31-90"
    - Aviation -> Corporate, Complementary -> Direct (az kayıtlı segmentler)
    - lead_time sabit aralıklara bölünür (0-7 / 8-30 / 31-90 / 91-180 / 180+ gün)
    Sınırlar sabit olduğu için veriden öğrenilmez, train/test sızıntısı olmaz.
    Orijinal veri setini değiştirmez.
    """
    df = df.copy()
    segment = df["market_segment"].replace(SEGMENT_BIRLESTIR)
    lead = pd.cut(df["lead_time"], LEAD_SINIRLAR, labels=LEAD_ETIKETLER)
    df["segment_lead"] = segment + " | " + lead.astype(str)
    return df


# toplam_gece aralıkları: gündüz kullanımı / tek gece / kısa kalış / bir haftaya kadar / uzun kalış
GECE_SINIRLAR = [-1, 0, 1, 3, 7, float("inf")]
GECE_ETIKETLER = ["0", "1", "2-3", "4-7", "8+"]

def add_segment_gece(df: pd.DataFrame) -> pd.DataFrame:
    """
    Pazar segmenti ile toplam kalış süresini birleştirir.
    Örnek değer: "Groups | 1"
    - Segment birleştirmesi add_segment_lead ile aynı (SEGMENT_BIRLESTIR)
    - toplam_gece sabit aralıklara bölünür (0 / 1 / 2-3 / 4-7 / 8+ gece)
    toplam_gece sütunu yoksa add_toplam_gece ile önce oluşturulmalıdır.
    Orijinal veri setini değiştirmez.
    """
    df = df.copy()
    segment = df["market_segment"].replace(SEGMENT_BIRLESTIR)
    gece = pd.cut(df["toplam_gece"], GECE_SINIRLAR, labels=GECE_ETIKETLER)
    df["segment_gece"] = segment + " | " + gece.astype(str)
    return df