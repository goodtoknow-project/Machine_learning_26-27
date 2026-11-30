import pandas as pd


def clean_invalid_records(df: pd.DataFrame) -> pd.DataFrame:
    """
    Veri kalitesi analizleri sonucunda belirlenen hatalı ve şüpheli kayıtları veri setinden çıkarır.
    Orijinal veri setini değiştirmez.
    """

    df = df.copy()

    # 1. Sıfır misafirli rezervasyonlar
    # Eksik çocuk sayısı yalnızca bu hesaplamada
    # geçici olarak sıfır kabul edilir.
    total_guests = (
        df["adults"] +
        df["children"].fillna(0) +
        df["babies"]
    )

    df = df.loc[total_guests != 0]

    # 2. Negatif ADR değerleri
    df = df.loc[~(df["adr"] < 0)]

    # 3. Veri setinde tespit edilen izole ADR uç değeri
    df = df.loc[df["adr"] != 5400]

    # 4. Olağan dışı bebek sayıları
    df = df.loc[~df["babies"].isin([9, 10])]

    return df.copy()