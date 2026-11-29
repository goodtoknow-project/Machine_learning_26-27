"""Eksik değerler ve kategorik temizlik"""
from src.data import load_raw


def missing_report(df):
    """Her sütundaki eksik değer sayısını ve yüzdesini döndürür."""
    counts = df.isna().sum()
    counts = counts[counts > 0].sort_values(ascending=False)
    percent = (counts / len(df) * 100).round(2)
    return counts.to_frame("eksik").assign(yuzde=percent)


if __name__ == "__main__":
    df = load_raw()
    print(missing_report(df))