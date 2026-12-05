import pandas as pd


# Veri sızıntısı incelemesi sonucunda modelden çıkarılan sütunlar.
# Her birinin testi ve gerekçesi: notebooks/03_veri_sizintisi.ipynb
LEAKAGE_DROP_COLS = [
    # Rezervasyonun sonucunu doğrudan veriyor
    "reservation_status",
    "reservation_status_date",
    # Misafir otele geldiğinde oluşuyor ya da değişiyor
    "assigned_room_type",           # 2.1
    "booking_changes",              # 2.2
    "required_car_parking_spaces",  # 2.3
    # Rezervasyon anında güvenilir değil (ekip kararı)
    "country",                      # 2.4
    "total_of_special_requests",    # 2.5
    # Rezervasyondan sonra güncellenmiş (grup iptalleri önceki iptal sayılmış)
    "previous_cancellations",       # 2.10
    # Sızıntı değil, gelecek yıllara genellenmiyor
    "arrival_date_year",            # 2.8
]


def drop_leakage_columns(df: pd.DataFrame) -> pd.DataFrame:
    """
    Rezervasyon anında bilinmeyen ya da sonucu ele veren sütunları veri setinden çıkarır.
    Orijinal veri setini değiştirmez.
    """
    return df.drop(columns=LEAKAGE_DROP_COLS).copy()