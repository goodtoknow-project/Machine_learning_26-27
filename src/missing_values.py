"""Eksik değerler ve kategorik temizlik"""
from src.data import load_raw


def missing_report(df):
    """Her sütundaki eksik değer sayısını ve yüzdesini döndürür."""
    counts = df.isna().sum()
    counts = counts[counts > 0].sort_values(ascending=False)
    percent = (counts / len(df) * 100).round(2)
    return counts.to_frame("eksik").assign(yuzde=percent)

def fill_children(df):
    """children sütunundaki boşlukları 0 ile doldurur."""
    df = df.copy()
    df["children"] = df["children"].fillna(0).astype(int)
    return df

if __name__ == "__main__":
    df = load_raw()
    print(missing_report(df))