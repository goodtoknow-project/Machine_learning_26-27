# Good to Know
### Makine Öğrenmesi ile Otel Rezervasyonu İptal Tahmini

Otellerde rezervasyonların yaklaşık üçte biri iptal ediliyor. Son dakikada boşalan oda yeniden satılamıyor ve otel gelir kaybediyor. Oteller bu yüzden kapasiteden fazla rezervasyon alıyor (overbooking). Bu sefer de beklenenden az iptal olursa gelen misafire oda verilemiyor.

Bu projede, bir rezervasyonun iptal edilip edilmeyeceğini **rezervasyon yapıldığı anda bilinen bilgilerle** tahmin eden bir makine öğrenmesi modeli ve bu modeli kullanan bir web arayüzü geliştirdik. Model her rezervasyon için bir iptal olasılığı hesaplar ve rezervasyonu düşük, orta ya da yüksek risk olarak sınıflandırır.

## Sonuçlar

Final model ayarlı **LightGBM**'dir. Test seti hiçbir seçimde kullanılmadı ve yalnızca en sonda bir kez açıldı.

| Ölçü | Doğrulama | Test |
|---|---|---|
| F1 | 0,694 | **0,674** |
| Precision | 0,659 | 0,626 |
| Recall | 0,733 | 0,731 |
| ROC-AUC | 0,841 | 0,837 |

- Model hiç görmediği rezervasyonlarda **iptallerin %73'ünü** yakalıyor.
- 2015–2016 ile eğitilip 2017'de denendiğinde de benzer sonuç verdi (F1 0,677).
- Ekranda gösterilen yüzdeler kalibre edildi: testte ortalama tahmin %36,4, gerçek iptal oranı %36,4.
- Skorlar rezervasyon başınadır: birebir aynı satırlar gruplandı ve her satır temsil ettiği rezervasyon sayısı kadar sayıldı.

## Model Neye Bakıyor?

Model yalnızca rezervasyon yapıldığı anda bilinen bilgileri kullanır. Bunlardan bazıları:

- Rezervasyonun gelişten kaç gün önce yapıldığı (`lead_time`)
- Depozito türü
- Rezervasyon kanalı ve müşteri segmenti (acente, grup, şirket, doğrudan)
- Gecelik fiyat ve fiyatın o otel ve ayın ortalamasına göre durumu
- Konaklama süresi ve misafir sayısı
- Misafirin otelde daha önce kalıp kalmadığı
- Konaklamanın Portekiz resmi tatiline, girişin hafta sonuna denk gelip gelmediği

Rezervasyondan sonra oluşan ya da değişen 9 sütun (örneğin verilen oda, otopark talebi, misafirin ülkesi) testlerle bulunup çıkarıldı. Bu sütunlarla model cevabı doğrudan okurdu ama gerçek kullanımda çalışmazdı.

## Otel Bu Tahminle Ne Yapar?

- **Yüksek risk:** Misafiri arayıp teyit alır ya da depozito ister.
- **Orta risk:** Giriş tarihi yaklaşınca misafirden teyit alır.
- **Düşük risk:** Ek işlem gerekmez; esnek iptal koşulları sunabilir.
- **Overbooking:** Kaç fazla rezervasyon alacağını, o günün iptal olasılıklarını toplayarak belirler.

## Arayüz

Arayüz Streamlit ile hazırlandı ve dört sayfadan oluşur:

- **Tek Rezervasyon:** Form doldurulur; iptal olasılığı, risk seviyesi, riski en çok artıran ve azaltan etkenler ve bir öneri gösterilir.
- **Toplu Tahmin:** CSV dosyası yüklenir; her rezervasyonun riski en riskliden başlayarak sıralanır ve sonuç indirilebilir.
- **Analiz:** İptal oranlarının aya, rezervasyon süresine, depozito türüne ve kanala göre grafikleri.
- **Model:** Modelin başarısı, öznitelik önemi ve modellerin karşılaştırması.

## Kurulum ve Çalıştırma

**Gerekenler:** Python 3.13 ve Git. Veri seti repoda hazır, ayrıca indirmeye gerek yok.

```
git clone https://github.com/goodtoknow-project/Machine_learning_26-27.git
cd Machine_learning_26-27
python -m pip install -r requirements.txt
```

Kurulumu kontrol edin. Çıktıda 119,390 satır ve yaklaşık 0.370 iptal oranı görünmelidir:

```
python -m src.data
```

Final modeli eğitip kaydedin (`models/final_model.joblib`, yaklaşık bir dakika sürer):

```
python -m src.models.final_model
```

Arayüzü başlatın. Tarayıcıda `http://localhost:8501` adresinde açılır:

```
python -m streamlit run app/Ana_Sayfa.py
```

Model dosyası koddan yeniden üretilebildiği için GitHub'a yüklenmedi. Model yoksa arayüzdeki **Modeli oluştur** düğmesiyle de oluşturulabilir.

## Proje Yapısı

```
├── data/raw/hotel_bookings.csv   ham veri (hiç değiştirilmez)
├── notebooks/01–23               analiz ve deneyler (sırayla okunur)
├── src/preprocessing/            temizlik, sızıntı, eksik değer, gruplama, özellikler, build_dataset()
├── src/models/                   bölme, ölçüm, eşik, kalibrasyon, zaman deneyi, final model
├── app/                          Streamlit arayüzü (Ana Sayfa + 4 sayfa)
├── reports/                      rapor, sunum, kısıtlar günlüğü, öneriler, skor tabloları, grafikler
└── requirements.txt
```

Temiz veri tek bir fonksiyondan alınır: `build_dataset()` (`src/preprocessing/pipeline.py`). Eğitim ve arayüz aynı özellik fonksiyonlarını kullanır.

## Notebook'lar

| Konu | Notebook |
|---|---|
| Keşifsel analiz, hatalı kayıtlar, eksik değerler | 01, 02, 04 |
| Veri sızıntısı ve Portekiz testi | 03, 07 |
| Yeni öznitelikler, gruplama, öznitelik seçimi | 05, 06, 08, 10, 12 |
| Veri bölme ve temel model | 09, 11 |
| Ağaç modelleri, değerlendirme, hiperparametre araması | 14, 16, 17 |
| Otel tipi, eşik ve kalibrasyon | 15, 18, 20 |
| Arayüz tutarlılık kontrolü | 19 |
| Zaman deneyi (2015–16 → 2017) | 13 |
| PCA ve K-Means, hata analizi | 21, 22 |
| Test setinde final ölçüm | 23 |

## Kullanılan Teknolojiler

Python, Jupyter Notebook, pandas, NumPy, scikit-learn, LightGBM, XGBoost, Matplotlib, Seaborn, Altair, Streamlit, joblib, Git / GitHub

## Veri

Projede **Hotel Booking Demand** veri seti kullanılıyor.

- **Kaynak:** Portekiz'deki bir şehir oteli (City Hotel) ve bir tatil oteli (Resort Hotel)
- **Dönem:** Temmuz 2015 – Ağustos 2017 arası gelişler
- **Boyut:** 119.390 rezervasyon, 32 sütun

Veri seti, yazarları tarafından açık erişimli olarak ve **CC BY 4.0** lisansıyla yayımlanmıştır:

> Antonio, N., de Almeida, A., & Nunes, L. (2019). Hotel booking demand datasets. *Data in Brief*, 22, 41–49. https://doi.org/10.1016/j.dib.2018.11.126

Repodaki dosya, iki oteli tek dosyada birleştiren [Kaggle sürümüdür](https://www.kaggle.com/datasets/jessemostipak/hotel-booking-demand). Yazarlar veriyi yayımlamadan önce misafirleri ve otelleri tanımlayan tüm bilgileri silmiştir; veri seti hiçbir kişisel veri içermez.

## Ekip

Trakya Üniversitesi, Bilgisayar Mühendisliği Bölümü, BLM4501 Makine Öğrenmesine Giriş

- İpek İbrahimoğlu
- Elif Çağlan
- Rabia Çalmuk
- Ekin Can Algün

**Proje danışmanı:** Dr. Öğr. Üyesi Turgut Doğan

## Kaynaklar

1. Antonio, N., de Almeida, A., & Nunes, L. (2019). Hotel booking demand datasets. *Data in Brief*, 22, 41–49. https://doi.org/10.1016/j.dib.2018.11.126
2. Pedregosa, F., et al. (2011). Scikit-learn: Machine Learning in Python. *Journal of Machine Learning Research*, 12, 2825–2830.
3. Ke, G., et al. (2017). LightGBM: A Highly Efficient Gradient Boosting Decision Tree. *Advances in Neural Information Processing Systems (NeurIPS)*, 30.
4. Platt, J. (1999). Probabilistic outputs for support vector machines and comparisons to regularized likelihood methods. *Advances in Large Margin Classifiers*, MIT Press, 61–74.
5. Antonio, N., de Almeida, A., & Nunes, L. (2019). Big Data in Hotel Revenue Management: Exploring Cancellation Drivers to Gain Insights Into Booking Cancellation Behavior. *Cornell Hospitality Quarterly*, 60(4), 298–319. https://doi.org/10.1177/1938965519851466
6. Antonio, N., de Almeida, A., & Nunes, L. (2017). Predicting hotel booking cancellations to decrease uncertainty and increase revenue. *Tourism & Management Studies*, 13(2), 25–39. https://doi.org/10.18089/tms.2017.13203
7. Antonio, N., de Almeida, A., & Nunes, L. (2017). Predicting hotel bookings cancellation with a machine learning classification model. *16th IEEE International Conference on Machine Learning and Applications (ICMLA)*, 1049–1054. https://doi.org/10.1109/ICMLA.2017.00-11
8. Michta, M., & Wojciechowski, K. (2020). Hotel booking cancellation story: eXplainable predictions for booking cancellation. *XAI Stories: Case Studies for eXplainable Artificial Intelligence*. https://pbiecek.github.io/xai_stories/
