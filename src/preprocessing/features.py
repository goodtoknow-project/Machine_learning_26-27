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