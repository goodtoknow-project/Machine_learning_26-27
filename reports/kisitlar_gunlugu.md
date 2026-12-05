# Kısıtlar Günlüğü

Projede karşılaşılan sorunlar ve alınan kararlar. Sonuç raporunun "Kısıtlar ve Aşma Yöntemleri" bölümü buradan hazırlanacak.

| Tarih | Aşama | Kısıt / sorun | Etkisi | Nasıl aşıldı | Yazan |
| --- | --- | --- | --- | --- | --- |
| 2026-11-26 | Veri sızıntısı | `reservation_status`, `reservation_status_date` iptal sonucunu içeriyor | Model cevabı kopyalar, doğruluk yapay olarak yükselir | Girdilerden çıkarıldı (2026-11-30). Bkz. `03_veri_sizintisi.ipynb` | Elif |
| 2026-11-26 | Veri sızıntısı | `is_canceled` hedef değişken, girdi olarak kullanılırsa model cevabı kopyalar | Doğruluk yapay olarak yükselir | Yalnızca hedef olarak kullanılıyor, sözlükte "Hedef" olarak işaretlendi (2026-11-30) | Elif |
| 2026-11-26 | Tahmin anı | Tahmin anı belirsiz (rezervasyon anı mı, giriş öncesi mi) | Hangi sütunların kullanılabileceği değişir | Tahmin anı rezervasyon anı olarak belirlendi (2026-11-28). Gerekçe: "Alınan kararlar" tablosu | Elif |
| 2026-11-26 | Temizlik | Veri setinde 31.994 tekrarlanan satır var (yaklaşık %27). Veri setinde rezervasyon kimliği olmadığı için bunların gerçek tekrar mı yoksa ayrı rezervasyon mu olduğu bilinmiyor | Veri şişer, aynı rezervasyon birden fazla kez sayılabilir | Silme kararı ekip onayı bekliyor | |
| 2026-11-26 | Temizlik | 180 rezervasyonda misafir sayısı (yetişkin + çocuk + bebek) 0 | Mantıksız kayıtlar, modeli bozabilir | Silinmesi öneriliyor, ekip onayı bekleniyor | |
| 2026-11-26 | Temizlik | `adr` (ortalama günlük oda ücreti) bir satırda negatif | Oda ücreti negatif olamaz, muhtemelen iade ya da veri hatası | Satır incelenecek | |
| 2026-11-26 | Temizlik | `adr` bir satırda 5.000'in üzerinde (uç değer) | Tek bir satır ortalamaları ve modeli etkileyebilir | Satır incelenecek | |
| 2026-11-30 | Keşifsel analiz | `deposit_type` "Non Refund" grubunda iptal oranı %99,36 (14.587 kayıt). Beklenenin tersi: iade edilmeyen depozito iptali caydırması beklenirdi | Gerçek davranış mı, kayıt sorunu mu (örn. iptalden sonra etiketlenmiş olabilir) veriden ayırt edilemiyor. Model bu sütunu ezberleyebilir | Ekip kararı bekleniyor. Bkz. `01_eda_temizlik.ipynb`, `reports/figures/deposit_iptal.png` | |
| 2026-11-26 | Veri sızıntısı | `booking_changes` veri setinde son hal sayılmış, tahmin anından sonraki değişiklikleri içeriyor olabilir | Model gelecekteki bilgiyi görür | Test edildi: rezervasyon anında her zaman 0, sonradan artıyor. Girdilerden çıkarıldı (2026-11-30, notebook 2.2) | Elif |
| 2026-11-30 | Veri sızıntısı | `assigned_room_type`: oda değişen rezervasyonlarda iptal oranı %5,4, değişmeyenlerde %41,6. Oda genelde misafir geldiğinde değiştiriliyor | Sütun "misafir otele geldi" bilgisini taşıyor | Girdilerden çıkarıldı (notebook 2.1) | Elif |
| 2026-11-30 | Veri sızıntısı | `required_car_parking_spaces`: otopark isteyen 7 binden fazla rezervasyonda iptal oranı %0 | Bilgi büyük ihtimalle misafir geldiğinde kaydediliyor, sonucu ele veriyor | Girdilerden çıkarıldı (notebook 2.3) | Elif |
| 2026-11-30 | Veri sızıntısı | `country`: Portekiz'de iptal oranı %56,6, diğer ülkelerde %17–37. Makaleye göre uyruk çoğu zaman check-in'de kesinleşiyor | Ülke bilgisi iptallerde düzeltilmemiş olabilir, gerçek davranış ile kayıt sorunu ayırt edilemiyor | Ekip kararıyla girdilerden çıkarıldı. Modelin başarısı biraz düşebilir (notebook 2.4) | Elif |
| 2026-11-30 | Veri sızıntısı | `total_of_special_requests`: veri setindeki değer gelişten bir gün önceki son hal, sonradan eklenen istekleri de içeriyor | İptal edenin sayısı erken donuyor, sayı kısmen "misafir tatile sadık kaldı" bilgisini taşıyor | Ekip kararıyla girdilerden çıkarıldı, `booking_changes` ile tutarlı olmak için (notebook 2.5) | Elif |
| 2026-11-30 | Veri sızıntısı | `arrival_date_year`: sızıntı değil, ama model 2015–2017 verisiyle eğitilip gelecek yıllarda kullanılacak | Model görmediği yıllara genellenemez | Girdilerden çıkarıldı. Ay ve hafta bilgileri kalıyor (notebook 2.8) | Elif |
| 2026-11-30 | Veri sızıntısı | `deposit_type`: "Non Refund" (iade edilmeyen depozito) rezervasyonlarda iptal oranı %99,4, beklenenin tam tersi | Kayıt sorunu varsa model "Non Refund ise kesin iptal" diye ezberleyebilir | Test edildi: bu rezervasyonların %97'si grup ya da acente kanalından geliyor. Depozito türü rezervasyon anında bilindiği için sızıntı değil, girdilerde kalıyor (notebook 2.9) | Elif |
| 2026-12-05 | Veri sızıntısı | `previous_cancellations`: otelde hiç kalmamış ve bir önceki iptali görünen 5.358 rezervasyonun %98,9'u iptal; önceki iptali olanların iptal oranı 2015'te %99, 2017'de %17 | Sayı müşterinin gerçek geçmişini değil, aynı anda yapılıp birlikte iptal edilen grup rezervasyonlarını sayıyor; rezervasyon anında bilinmiyor | Kardeş rezervasyon testiyle doğrulandı (önceki iptallerin %92'si aynı bloktaki iptallerle açıklanıyor). Girdilerden çıkarıldı. `previous_bookings_not_canceled` test edildi, sızıntı yok, kalıyor (notebook 2.10) | Elif |
| | | | | | |

**Aşama örnekleri:** Keşifsel analiz, Temizlik, Kayıp veri, Veri sızıntısı, Öznitelik çıkarımı, Boyut azaltma, Modelleme, Optimizasyon, Değerlendirme, Arayüz

## Alınan kararlar

| Tarih | Karar | Gerekçe |
| --- | --- | --- |
| 2026-11-28 | Tahmin anı rezervasyon anıdır. Model yalnızca rezervasyon alınırken bilinen bilgileri kullanır | Veri setinde değişikliklerin tarihi yok, bu yüzden "giriş öncesi" bir an veriden dürüstçe kurulamaz. Künyede de tahmin anı rezervasyon anı olarak tanımlı. Depozito isteme ve esnek iptal sunma gibi aksiyonlar da rezervasyon anında yapılır |
| 2026-11-28 | "Rezervasyon anı", otelin rezervasyonu onayladığı an olarak kabul edilir | Bekleme listesi gibi onaydan önce yaşanan süreçler bu anda bilinir. Bu yüzden `days_in_waiting_list` tahmin anında bilinen bilgi sayılır |
| 2026-11-30 | 8 sütun girdilerden çıkarıldı: `reservation_status`, `reservation_status_date`, `assigned_room_type`, `booking_changes`, `required_car_parking_spaces`, `country`, `total_of_special_requests`, `arrival_date_year` | Sonucu ele veriyorlar, rezervasyon anında bilinmiyorlar ya da gelecek yıllara genellenmiyorlar. Her birinin testi ve gerekçesi `03_veri_sizintisi.ipynb` içinde |
| 2026-11-30 | `days_in_waiting_list`, `adr` ve `deposit_type` girdilerde kalıyor | Şüpheli olarak test edildiler, sızıntı bulunmadı. Bekleme onaydan önce oluşuyor, ücret onay anında misafire söyleniyor. Depozito türü rezervasyon anında belirleniyor; Non Refund'daki yüksek iptal oranı grup ve acente rezervasyonlarından geliyor |
| 2026-12-05 | `previous_cancellations` girdilerden çıkarıldı (toplam 9 sütun). `previous_bookings_not_canceled` kalıyor | Grup iptalleri birbirini "önceki iptal" olarak saymış, bu bilgi rezervasyon anında yok. Test ve gerekçe `03_veri_sizintisi.ipynb` 2.10'da |