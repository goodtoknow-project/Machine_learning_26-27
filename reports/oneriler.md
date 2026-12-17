# Otel yönetimi için öneriler

Bu dosya, modelin ve analizlerin bulgularını otel için uygulanabilir önerilere çeviriyor. Her öneride üç parça var:
**ne yapılmalı**, **dayanak** (hangi bulgu, hangi notebook) ve **sınır** (önerinin neyi kanıtlamadığı).

Önerilerdeki sayılar doğrulama setinden ya da veri analizinden geliyor. Final model test setinde bir kez ölçüldü: F1 0,674 (City Hotel 0,719, Resort Hotel 0,567), ROC-AUC 0,837 (23).
Veri Portekiz'deki iki otelin 2015–2017 rezervasyonlarından geliyor (bkz. künye 7.2).

---

## 1. Risk seviyesini kullanma şekli

### 1.1 "Yüksek risk" etiketine düşük maliyetli önlemle karşılık vermek
**Ne yapılmalı:** Yüksek riskli tek rezervasyonlarda geri dönüşü zor önlemler (ör. o rezervasyona güvenip odayı başkasına satmak) yerine
düşük maliyetli önlemler kullanmak: teyit istemek, gelişten önce hatırlatma göndermek.
Aynı özellikte birden fazla rezervasyonun birlikte yapıldığı durumlarda (veride tekrarlı satırlar) daha güçlü önlemler (depozito, toplu teyit) düşünülebilir.

**Dayanak:** Model tek rezervasyonlarda "iptal" dediğinin %47,9'unda haklı; tekrarlı (grup) satırlarda %85,1'inde (22, bölüm 2).
Yanlış alarmlar yakalanan iptallere neredeyse tıpatıp benziyor (22, bölüm 4); yani tek rezervasyonda etiket yarı yarıya doğru.
Yanlış alarmın maliyeti, önlem ucuzsa küçük kalır.

**Sınır:** Teyit ya da hatırlatmanın iptali gerçekten azalttığı bu veride test edilmedi.

### 1.2 Overbooking miktarını tek tek etiketlerle değil, olasılıkların toplamıyla belirlemek
**Ne yapılmalı:** Bir gün için kaç oda fazla satılacağına karar verirken "yüksek risk" etiketli rezervasyonları saymak yerine,
o güne gelecek rezervasyonların arayüzde gösterilen iptal olasılıklarını toplamak. Toplam, beklenen iptal sayısını verir.
Arayüzdeki toplu tahmin ekranında yüklenen rezervasyonların olasılık toplamı gösterilerek bu hesap kolaylaştırılabilir.

**Dayanak:** Ekrandaki olasılıklar kalibre edilmiş (20). Risk seviyelerindeki gerçek iptal oranları ekrandaki aralıklarla uyumlu:
City Hotel'de Düşük %13,8, Orta %29,3, Yüksek %70,2; Resort Hotel'de %5,7, %18,4, %57,4 (18, bölüm 7).
Tek tek etiketlerin yaklaşık yarısı yanlış olsa da, çok sayıda rezervasyonun olasılıkları toplandığında hatalar birbirini dengeler.

**Sınır:** Kalibrasyon doğrulama setinde, rezervasyon düzeyinde kontrol edildi; gün bazında toplamların ne kadar isabetli olduğu ölçülmedi.

### 1.3 City Hotel'de "orta risk" seviyesini de izlemek
**Ne yapılmalı:** City Hotel'de yalnızca yüksek riskli değil, orta riskli rezervasyonlara da hafif bir önlem (ör. hatırlatma) uygulamak.

**Dayanak:** City Hotel'de tek rezervasyonlardaki iptallerin %42,2'si "yüksek risk" eşiğinin altında kalıyor (22, bölüm 3).
Orta ve yüksek seviye birlikte City Hotel'deki iptallerin %89,8'ini kapsıyor (18, bölüm 7).

**Sınır:** Orta seviyede gerçek iptal oranı %29,3; bu rezervasyonların çoğu iptal edilmiyor. Önlem bu yüzden hafif olmalı.

### 1.4 Resort Hotel'de erken yapılmış online acente rezervasyonlarında etikete tek başına güvenmemek
**Ne yapılmalı:** Resort Hotel'de 16 günden önce yapılmış Online TA rezervasyonlarında "yüksek risk" etiketini rezervasyonlar arasında ayrım için kullanmamak;
bu grubu bütün olarak planlamak (ör. 1.2'deki gibi olasılık toplamıyla).

**Dayanak:** Bu gruptaki gelen misafirlerin %81,3'üne yanlış alarm veriliyor (22, bölüm 6). Model bu grubun neredeyse tamamını yüksek riskli sayıyor.

**Sınır:** Bulgu hata ağacından geliyor; keşif niteliğinde (22, bölüm 7).

---

## 2. Rezervasyon politikaları

### 2.1 Son dakika rezervasyonları için modelden bağımsız bir kural
**Ne yapılmalı:** Geliş tarihine 7 gün ya da daha az kala yapılan rezervasyonlarda modelin "düşük risk" demesine güvenmemek;
bunlar için genel bir kural uygulamak (ör. kredi kartıyla garanti, geliş günü teyidi).

**Dayanak:** 0–7 günde yapılan tek rezervasyonlardaki iptallerin %93,1'ini model kaçırıyor (22, bölüm 3).
Bu iptallerin önemli bir kısmı no-show: ham veride aynı gün yapılan rezervasyonlardaki iptallerin %26,3'ü, 1–7 gündekilerin %15,9'u (22, bölüm 5).
Misafirin haber vermeden gelmemesi rezervasyon anındaki bilgilerle tahmin edilemiyor, ama garantiye alınabilir.

**Sınır:** Bu rezervasyonlarda iptal oranı düşük (%7,8, 22 bölüm 3). Kuralın maliyeti (ör. misafirin vazgeçmesi) ile faydası tartılmalı.

### 2.2 Düşük riskli misafirlere esnek koşullar
**Ne yapılmalı:** Doğrudan ya da kurumsal kanaldan, geliş tarihine yakın yapılan rezervasyonlara ve daha önce gelmiş misafirlere esnek iptal koşulları sunmak (künye, bölüm 1).

**Dayanak:**
- Etiket kullanılmadan bulunan iki müşteri kümesinden doğrudan / kurumsal ağırlıklı olanın iptal oranı %20,0, acente ağırlıklı olanın %40,3 (doğrulama; 21, bölüm 5).
- Daha önce gelmiş misafirlerin tek rezervasyonlarında iptal oranı %6,2 (22, bölüm 3).
- Düşük risk seviyesinde gerçek iptal oranı City Hotel'de %13,8, Resort Hotel'de %5,7 (18, bölüm 7).

**Sınır:** Esnek koşulların bu misafirlerin iptal davranışını değiştirip değiştirmeyeceği bilinmiyor.

### 2.3 Erken ve online acente rezervasyonlarında teyit
**Ne yapılmalı:** Online acente üzerinden ve geliş tarihinden çok önce yapılan rezervasyonlarda gelişe yakın bir teyit adımı eklemek.

**Dayanak:** Final modelde iptali en çok etkileyen sütunlar arasında depozito türünden sonra lead_time ve müşteri / segment bilgisi geliyor (16, final model öznitelik önemi).
Acente ağırlıklı kümede iptal oranı diğer kümenin yaklaşık iki katı (21). Yanlış alarmların %90'ı 16 günden önce yapılmış Online TA rezervasyonlarından geliyor (22, bölüm 6):
bu grupta iptal yüksek ama kimin iptal edeceği önceden ayırt edilemiyor; gelişe yakın teyit bu belirsizliği azaltır.

**Sınır:** Öznitelik önemi bir sütunun modele katkısını ölçer, iptale neden olduğunu göstermez.

---

## 3. Veri kaydı

### 3.1 Misafirin ülkesini rezervasyon anında kaydetmek
**Ne yapılmalı:** Ülke bilgisini check-in'de değil rezervasyon sırasında almak ve sonradan değiştirmemek.

**Dayanak:** Veride ülke bilgisi büyük ölçüde check-in sırasında giriliyor gibi görünüyor; gelmeyen misafirlerin kaydı çoğunlukla "PRT" kalıyor.
Bu yüzden ülke sütunu modelden çıkarıldı (07). Gruplanmış verideki 991 Non Refund satırının 940'ı Portekiz kaydı ve bunların %97,1'i iptal;
depozito türünün yüksek önemi de kısmen bu veri sorunundan etkilenmiş olabilir (07, 16).
Ülke doğru kaydedilirse ileride modelde kullanılabilir.

**Sınır:** "Bilinmeyen ülke PRT olarak girilir" kaynaklarda açıkça geçmiyor; verideki desene dayanan bir çıkarım (07).

### 3.2 İptal ile no-show'u ayrı tutmak
**Ne yapılmalı:** Modelin hedefinde iptal ve no-show'u ayırmak; ikisi için ayrı tahmin ya da ayrı önlem düşünmek.

**Dayanak:** Veride "iptal" sütunu ikisini birlikte kapsıyor. Son dakika iptallerinin önemli bir kısmı no-show (22, bölüm 5)
ve bunlara karşı önlem (garanti) iptale karşı önlemden (teyit, esnek koşul) farklı.

**Sınır:** Bu projede ayrı bir model denenmedi.

---

## 4. Modeli kullanırken bilinmesi gerekenler
- Model tek rezervasyonlarda yaklaşık yarı yarıya isabetli; tekrarlı (grup) rezervasyonlarda çok daha güvenilir (22).
- Son dakika rezervasyonlarındaki iptalleri ve no-show'u neredeyse hiç göremiyor (22).
- Veri iki Portekiz otelinden ve pandemi öncesi döneme ait; başka otellerde doğrudan kullanılmadan önce o otelin verisiyle yeniden değerlendirilmeli.
- Rezervasyon davranışı zamanla değişir; model yeni verilerle düzenli olarak yeniden eğitilmeli (künye 7.2).
