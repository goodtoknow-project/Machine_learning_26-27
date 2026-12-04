import pandas as pd


def group_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    """
    Aynı özelliklere ve hedef değerine sahip kayıtları tek satırda birleştirir.
    Her satırın temsil ettiği rezervasyon sayısını grup_buyuklugu sütununda saklar.
    """

    df = df.copy()

    grouped_df = (
        df.groupby(list(df.columns), dropna=False)
        .size()
        .reset_index(name="grup_buyuklugu")
    )

    return grouped_df