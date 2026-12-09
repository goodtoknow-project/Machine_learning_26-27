"""Arayüzde gösterilen alanlar: Türkçe etiketler, seçenekler ve varsayılanlar.

Sözlüklerin anahtarları verideki kodlardır (modelin beklediği değerler), değerleri
çalışana gösterilen Türkçe metinlerdir.
"""

OTEL = {
    "City Hotel": "Şehir oteli",
    "Resort Hotel": "Tatil oteli",
}

PANSIYON = {
    "BB": "Oda + kahvaltı",
    "HB": "Yarım pansiyon",
    "FB": "Tam pansiyon",
    "SC": "Sadece oda",
}

# Çalışana tek soru sorulur: "Rezervasyon nereden geldi?" Her cevap arka planda modelin
# beklediği dört değere çevrilir: (market_segment, distribution_channel, has_agent, has_company).
# Değerler, verideki o kaynak için en yaygın kombinasyondur. Tek istisna "Doğrudan":
# veride doğrudan rezervasyonların yaklaşık yarısında da acente kodu var; anlamı belirsiz
# olduğu için acentesiz (0) alındı. has_company yalnızca kurumsal ve havayolu kaynaklarında 1:
# veride bu kaynakların %85–90'ında şirket kaydı var, diğerlerinde neredeyse hiç yok.
KAYNAK = {
    "online_acente": ("Online acente (Booking, Expedia vb.)", ("Online TA", "TA/TO", 1, 0)),
    "acente": ("Seyahat acentesi / tur operatörü", ("Offline TA/TO", "TA/TO", 1, 0)),
    "dogrudan": ("Doğrudan otel (telefon, web sitesi, resepsiyon)", ("Direct", "Direct", 0, 0)),
    "kurumsal": ("Kurumsal anlaşma", ("Corporate", "Corporate", 0, 1)),
    "grup": ("Grup rezervasyonu", ("Groups", "TA/TO", 1, 0)),
    "gds": ("Küresel dağıtım sistemi (GDS)", ("Online TA", "GDS", 1, 0)),
    "havayolu": ("Havayolu ekibi", ("Aviation", "Corporate", 0, 1)),
    "ucretsiz": ("Ücretsiz konaklama", ("Complementary", "Direct", 0, 0)),
}

DEPOZITO = {
    "No Deposit": "Depozito yok",
    "Non Refund": "İade edilmez depozito",
    "Refundable": "İade edilebilir depozito",
}

MUSTERI_TURU = {
    "Transient": "Bireysel",
    "Transient-Party": "Bireysel (bağlı rezervasyon)",
    "Contract": "Sözleşmeli",
    "Group": "Grup",
}

# Veri setinde oda tipleri gizlenmiş (A–L). Otel kendi oda adlarını burada eşleştirir.
ODA_TIPI = {
    "A": "Oda tipi A",
    "B": "Oda tipi B",
    "C": "Oda tipi C",
    "D": "Oda tipi D",
    "E": "Oda tipi E",
    "F": "Oda tipi F",
    "G": "Oda tipi G",
    "H": "Oda tipi H",
    "L": "Oda tipi L",
}

AYLAR_EN = ["January", "February", "March", "April", "May", "June", "July",
            "August", "September", "October", "November", "December"]

# Formun varsayılanları (seçimlik alanlar)
VARSAYILAN = {
    "pansiyon": "BB",
    "kaynak": "online_acente",
    "depozito": "No Deposit",
    "musteri_turu": "Transient",
    "oda_tipi": "A",
    "yetiskin": 2,
    "cocuk": 0,
    "bebek": 0,
    "daha_once_kaldi": False,
    "onceki_iptal": 0,
    "onceki_iptal_olmayan": 0,
    "bekleme_gunu": 0,
}

# Gerekçede model sütunları bu başlıklar altında toplanır.
GEREKCE_GRUBU = {
    "hotel": "Otel türü",
    "lead_time": "Rezervasyonun ne kadar önceden yapıldığı",
    "arrival_date_month": "Giriş dönemi",
    "arrival_date_week_number": "Giriş dönemi",
    "arrival_date_day_of_month": "Giriş dönemi",
    "stays_in_weekend_nights": "Konaklama süresi",
    "stays_in_week_nights": "Konaklama süresi",
    "adults": "Kişi sayısı",
    "children": "Kişi sayısı",
    "babies": "Kişi sayısı",
    "meal": "Pansiyon",
    "market_segment": "Rezervasyon kaynağı",
    "distribution_channel": "Rezervasyon kaynağı",
    "has_agent": "Rezervasyon kaynağı",
    "is_repeated_guest": "Müşteri geçmişi",
    "previous_bookings_not_canceled": "Müşteri geçmişi",
    "reserved_room_type": "Oda tipi",
    "deposit_type": "Depozito",
    "days_in_waiting_list": "Bekleme listesi",
    "customer_type": "Müşteri türü",
    "adr": "Gecelik fiyat",
    # Yeni özellikler. Birleşim sütunları (kaynak × başka bilgi) ait oldukları konunun başlığına katılır,
    # tek başına yeni bilgi taşıyanların kendi başlığı var.
    "segment_lead": "Rezervasyonun ne kadar önceden yapıldığı",
    "segment_gece": "Konaklama süresi",
    "kanal_fiyat": "Gecelik fiyat",
    "has_company": "Rezervasyon kaynağı",
    "adr_oran": "Fiyatın dönem ortalamasına göre durumu",
    "tatil_konaklama": "Resmi tatile denk gelmesi",
    "hafta_sonu_gelis": "Hafta sonu gelişi",
}