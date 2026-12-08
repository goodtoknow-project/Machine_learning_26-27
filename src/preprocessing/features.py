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

# Eğitim setinde çok az görülen ve anlamca birleştirilebileceği başka bir kategorisi olmayan değerler
# "Diğer" kategorisine alınıyor (künye 3.4, bkz. 08 bölüm 5). Sabit eşleme, veriden öğrenilmez.
NADIR_KATEGORILER = {
    "reserved_room_type": {"L": "Diğer"},   # tüm veride 6 satır, doğrulama ve testte hiç yok
}


def birlestir_nadir_kategoriler(df: pd.DataFrame) -> pd.DataFrame:
    """
    NADIR_KATEGORILER'deki nadir değerleri "Diğer" kategorisine alır.
    Şu an yalnızca reserved_room_type'taki L oda tipi (6 satır) birleşiyor.
    Diğer az görülen kategoriler (Refundable, Corporate | 91+, Corporate | 8+) anlamları farklı
    ya da zaten birleştirilmiş dilimler olduğu için olduğu gibi kalıyor (bkz. 08 bölüm 5).
    Orijinal veri setini değiştirmez.
    """
    df = df.copy()
    for sutun, esleme in NADIR_KATEGORILER.items():
        if sutun in df.columns:
            df[sutun] = df[sutun].replace(esleme)
    return df

# Az kayıtlı segmentler, anlamca benzer büyük segmente katılıyor
SEGMENT_BIRLESTIR = {
    "Aviation": "Corporate",      # ikisi de iş amaçlı konaklama
    "Complementary": "Direct",    # ikisi de otelle doğrudan ilişki
}

# lead_time aralıkları: 1 hafta, 1 ay, 3 ay, 6 ay
LEAD_SINIRLAR = [-1, 7, 30, 90, 180, float("inf")]
LEAD_ETIKETLER = ["0-7", "8-30", "31-90", "91-180", "180+"]

# Gruplanmış veride 100 satırın altında kalan dilimler komşusuyla birleşiyor
SEGMENT_LEAD_BIRLESTIR = {
    "Corporate | 91-180": "Corporate | 91+",   # 58 satır
    "Corporate | 180+": "Corporate | 91+",     # 33 satır
}

def add_segment_lead(df: pd.DataFrame) -> pd.DataFrame:
    """
    Pazar segmenti ile rezervasyonun ne kadar önce yapıldığını birleştirir.
    Örnek değer: "Online TA | 31-90"
    - Aviation -> Corporate, Complementary -> Direct (az kayıtlı segmentler)
    - lead_time sabit aralıklara bölünür (0-7 / 8-30 / 31-90 / 91-180 / 180+ gün)
    - Corporate'in 91 gün üstü iki dilimi çok az kayıtlı, "Corporate | 91+" olarak birleşir
    Sınırlar sabit olduğu için veriden öğrenilmez, train/test sızıntısı olmaz.
    Orijinal veri setini değiştirmez.
    """
    df = df.copy()
    segment = df["market_segment"].replace(SEGMENT_BIRLESTIR)
    lead = pd.cut(df["lead_time"], LEAD_SINIRLAR, labels=LEAD_ETIKETLER)
    df["segment_lead"] = (segment + " | " + lead.astype(str)).replace(SEGMENT_LEAD_BIRLESTIR)
    return df


# toplam_gece aralıkları: gündüz kullanımı / tek gece / kısa kalış / bir haftaya kadar / uzun kalış
GECE_SINIRLAR = [-1, 0, 1, 3, 7, float("inf")]
GECE_ETIKETLER = ["0", "1", "2-3", "4-7", "8+"]

# Gündüz kullanımı (0 gece) her segmentte az kayıtlı ve aynı davranıyor (iptal %1–6),
# bu yüzden beş dilim segmentten bağımsız tek dilimde birleşiyor
SEGMENT_GECE_BIRLESTIR = {
    "Corporate | 0": "Gündüz | 0",
    "Direct | 0": "Gündüz | 0",
    "Groups | 0": "Gündüz | 0",
    "Offline TA/TO | 0": "Gündüz | 0",
    "Online TA | 0": "Gündüz | 0",
}

def add_segment_gece(df: pd.DataFrame) -> pd.DataFrame:
    """
    Pazar segmenti ile toplam kalış süresini birleştirir.
    Örnek değer: "Groups | 1"
    - Segment birleştirmesi add_segment_lead ile aynı (SEGMENT_BIRLESTIR)
    - toplam_gece sabit aralıklara bölünür (0 / 1 / 2-3 / 4-7 / 8+ gece)
    - 0 gecelik (gündüz kullanımı) dilimler segmentten bağımsız "Gündüz | 0" olarak birleşir
    toplam_gece sütunu yoksa add_toplam_gece ile önce oluşturulmalıdır.
    Orijinal veri setini değiştirmez.
    """
    df = df.copy()
    segment = df["market_segment"].replace(SEGMENT_BIRLESTIR)
    gece = pd.cut(df["toplam_gece"], GECE_SINIRLAR, labels=GECE_ETIKETLER)
    df["segment_gece"] = (segment + " | " + gece.astype(str)).replace(SEGMENT_GECE_BIRLESTIR)
    return df


# GDS (küresel rezervasyon sistemleri) çok az kayıtlı; rezervasyonlarının neredeyse
# tamamı acente segmentinden geldiği için TA/TO ile birleştiriliyor
KANAL_BIRLESTIR = {"GDS": "TA/TO"}

# adr (gecelik fiyat, €) aralıkları: 50 altı / 50-100 / 100-150 / 150 üstü
FIYAT_SINIRLAR = [-1, 50, 100, 150, float("inf")]
FIYAT_ETIKETLER = ["0-50", "50-100", "100-150", "150+"]

# Gruplanmış veride 100 satırın altında kalan dilim komşusuyla birleşiyor
KANAL_FIYAT_BIRLESTIR = {
    "Corporate | 100-150": "Corporate | 100+",   # 557 satır
    "Corporate | 150+": "Corporate | 100+",      # 80 satır
}

def add_kanal_fiyat(df: pd.DataFrame) -> pd.DataFrame:
    """
    Rezervasyon kanalı ile gecelik fiyatı birleştirir.
    Örnek değer: "TA/TO | 100-150"
    - GDS -> TA/TO (az kayıtlı kanal)
    - adr sabit aralıklara bölünür (0-50 / 50-100 / 100-150 / 150+ €)
    - Corporate kanalının 100 € üstü iki dilimi çok az kayıtlı, "Corporate | 100+" olarak birleşir
    Ham adr kullanılır: fiyat mevsim bilgisini de taşıdığı için otel/ay ortalamasına
    göre göreli fiyattan daha güçlü çıktı.
    Sınırlar sabit olduğu için veriden öğrenilmez, train/test sızıntısı olmaz.
    Orijinal veri setini değiştirmez.
    """
    df = df.copy()
    kanal = df["distribution_channel"].replace(KANAL_BIRLESTIR)
    fiyat = pd.cut(df["adr"], FIYAT_SINIRLAR, labels=FIYAT_ETIKETLER)
    df["kanal_fiyat"] = (kanal + " | " + fiyat.astype(str)).replace(KANAL_FIYAT_BIRLESTIR)
    return df

# Portekiz ulusal resmi tatilleri (iki otel de Portekiz'de: Resort Algarve'de, City Lizbon'da)
# Her yıl için hesaplanır, böylece arayüze girilen yeni tarihli rezervasyonlarda da doğru çalışır.
# Paskalya'ya bağlı tatiller: Kutsal Cuma (Paskalya - 2 gün), Paskalya, Corpus Christi (Paskalya + 60 gün)
# 2013-2015 arasında kaldırılan 4 tatil (Corpus Christi, 5 Ekim, 1 Kasım, 1 Aralık) 2016'da geri geldi
HER_YIL_TATIL = ["01-01", "04-25", "05-01", "06-10", "08-15", "12-08", "12-25"]
KALDIRILAN_TATIL = ["10-05", "11-01", "12-01"]   # + Corpus Christi; 2013-2015'te tatil değil
KALDIRILAN_YILLAR = range(2013, 2016)
AY_NUMARASI = {
    "January": 1, "February": 2, "March": 3, "April": 4, "May": 5, "June": 6,
    "July": 7, "August": 8, "September": 9, "October": 10, "November": 11, "December": 12,
}


def paskalya(yil: int) -> pd.Timestamp:
    """Paskalya Pazarı tarihi (Gregoryen takvim, Meeus/Jones/Butcher yöntemi)."""
    a = yil % 19
    b, c = divmod(yil, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    ay, gun = divmod(h + l - 7 * m + 114, 31)
    return pd.Timestamp(year=yil, month=ay, day=gun + 1)


def portekiz_tatilleri(yillar=range(2015, 2018)) -> pd.DatetimeIndex:
    """Verilen yıllar için Portekiz ulusal resmi tatillerini sıralı tarih listesi olarak döndürür."""
    gunler = []
    for yil in yillar:
        p = paskalya(yil)
        gunler += [pd.Timestamp(f"{yil}-{g}") for g in HER_YIL_TATIL]
        gunler += [p - pd.Timedelta(days=2), p]
        if yil not in KALDIRILAN_YILLAR:
            gunler += [pd.Timestamp(f"{yil}-{g}") for g in KALDIRILAN_TATIL]
            gunler.append(p + pd.Timedelta(days=60))
    return pd.DatetimeIndex(sorted(gunler))


def add_tatil_konaklama(df: pd.DataFrame) -> pd.DataFrame:
    """
    Konaklama süresi bir Portekiz ulusal tatiline denk geliyorsa 1, gelmiyorsa 0.
    - Konaklama: geliş gününden ayrılış gününe kadar (ayrılış günü dahil; tatil günü dönüşü de tatil
      rezervasyonu gibi davranıyor). 0 gecelik gündüz kullanımında yalnızca geliş günü.
    - arrival_date_year kullandığı için drop_leakage_columns'tan ÖNCE çağrılmalıdır;
      model yılı görmez, yalnızca 0/1 bilgisini görür.
    Tatiller her yıl için kuralla hesaplanır (veriden öğrenilmez), train/test sızıntısı olmaz;
    yeni tarihli rezervasyonlarda da çalışır.
    Orijinal veri setini değiştirmez.
    """
    df = df.copy()
    # Ay adı sözlükle sayıya çevriliyor: "%B" formatı bilgisayarın dil ayarına bağlı çalıştığı için
    # dil ayarı değişirse (ör. Türkçe) hata verebilir
    gelis = pd.to_datetime(pd.DataFrame({
        "year": df["arrival_date_year"],
        "month": df["arrival_date_month"].map(AY_NUMARASI),
        "day": df["arrival_date_day_of_month"],
    }))
    gece = df["stays_in_weekend_nights"] + df["stays_in_week_nights"]
    ayrilis = gelis + pd.to_timedelta(gece, unit="D")

    # Verideki her yılın tatilleri (+1 yıl: yılbaşına taşan konaklamalar 1 Ocak'ı yakalasın)
    yillar = range(int(gelis.dt.year.min()), int(ayrilis.dt.year.max()) + 2)
    tatiller = portekiz_tatilleri(yillar)
    # Gelişten sonraki (ya da gelişe eşit) ilk tatil, ayrılış gününe kadar (dahil) düşüyorsa konaklama tatile denk geliyor
    sira = tatiller.searchsorted(gelis)
    ilk_tatil = tatiller[sira.clip(max=len(tatiller) - 1)]
    df["tatil_konaklama"] = ((sira < len(tatiller)) & (ilk_tatil <= ayrilis)).astype(int)
    return df


def add_hafta_sonu_gelis(df: pd.DataFrame) -> pd.DataFrame:
    """
    Geliş günü cuma ya da cumartesi ise 1, değilse 0 (hafta sonu kaçamağı).
    - Cuma ve cumartesi gelişlerinin iptal oranı diğer günlerden yüksek, pazar ise
      hafta içi gibi davranıyor (bkz. 05, hafta_sonu_gelis bölümü).
    - arrival_date_year kullandığı için drop_leakage_columns'tan ÖNCE çağrılmalıdır;
      model yılı görmez, yalnızca 0/1 bilgisini görür.
    Kuralla hesaplanır (veriden öğrenilmez), train/test sızıntısı olmaz.
    Orijinal veri setini değiştirmez.
    """
    df = df.copy()
    gelis = pd.to_datetime(pd.DataFrame({
        "year": df["arrival_date_year"],
        "month": df["arrival_date_month"].map(AY_NUMARASI),
        "day": df["arrival_date_day_of_month"],
    }))
    df["hafta_sonu_gelis"] = gelis.dt.day_of_week.isin([4, 5]).astype(int)   # 4 = Cuma, 5 = Cumartesi
    return df

# adr_oran: fiyatın, aynı otel tipi ve aynı aydaki ortalama fiyata oranı.
# Ortalama veriden öğrenildiği için build_dataset()'e girmez; bölmeden SONRA,
# yalnızca eğitim setinden öğrenilip üç parçaya aynen uygulanır.
ADR_ORAN_GRUPLARI = ["hotel", "arrival_date_month"]


def adr_ortalamalarini_ogren(egitim: pd.DataFrame) -> dict:
    """
    Eğitim setinden otel tipi + ay başına ortalama adr'yi öğrenir.
    Ortalama rezervasyon başına hesaplanır: grup_buyuklugu varsa ağırlık olarak kullanılır
    (F1'in rezervasyon başına ölçülmesiyle tutarlı).
    YALNIZCA eğitim setiyle çağrılmalıdır; doğrulama/test bilgisi ortalamaya karışmamalı.
    Döndürdüğü sözlük add_adr_oran'a verilir.
    """
    agirlik = egitim["grup_buyuklugu"] if "grup_buyuklugu" in egitim.columns else pd.Series(1, index=egitim.index)
    toplam = (egitim["adr"] * agirlik).groupby([egitim[c] for c in ADR_ORAN_GRUPLARI]).sum()
    adet = agirlik.groupby([egitim[c] for c in ADR_ORAN_GRUPLARI]).sum()
    return {
        "grup_ortalamasi": toplam / adet,
        "genel_ortalama": (egitim["adr"] * agirlik).sum() / agirlik.sum(),   # eğitimde olmayan grup için yedek
    }


def add_adr_oran(df: pd.DataFrame, ortalamalar: dict) -> pd.DataFrame:
    """
    adr_oran = adr / (aynı otel tipi ve aydaki eğitim ortalaması) ekler.
    1'den büyükse rezervasyon o dönem için pahalı, küçükse ucuz.
    ortalamalar: adr_ortalamalarini_ogren(egitim) çıktısı. Eğitim, doğrulama ve test için AYNI sözlük kullanılır.
    Orijinal veri setini değiştirmez.
    """
    df = df.copy()
    anahtar = pd.MultiIndex.from_frame(df[ADR_ORAN_GRUPLARI])
    ortalama = ortalamalar["grup_ortalamasi"].reindex(anahtar).to_numpy()
    ortalama = pd.Series(ortalama, index=df.index).fillna(ortalamalar["genel_ortalama"])
    df["adr_oran"] = df["adr"] / ortalama
    return df