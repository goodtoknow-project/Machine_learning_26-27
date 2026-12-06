import pandas as pd


def group_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    """
    Aynı özelliklere ve hedef değerine sahip kayıtları
    tek satırda birleştirir.
    Her satırın temsil ettiği rezervasyon sayısını
    grup_buyuklugu sütununda saklar.
    """

    df = df.copy()

    grouped_df = (
        df.groupby(list(df.columns), dropna=False)
        .size()
        .reset_index(name="grup_buyuklugu")
    )

    return grouped_df


def add_has_company(df: pd.DataFrame) -> pd.DataFrame:
    """
    Şirket bilgisinin varlığını gösteren
    has_company bayrak sütununu oluşturur.
    """

    df = df.copy()

    df["has_company"] = df["company"].notna().astype(int)

    return df