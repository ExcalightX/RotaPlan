# RotaPlan: Zaman Pencereli ve Kapasiteli Araç Rotalama Problemi için Karar Destek Sistemi

## 1. Özet

RotaPlan, yerel dağıtım işletmeleri için Excel'den yüklenen siparişleri, araç kapasitesi ve teslimat zaman pencerelerine göre optimize edip en kısa rotaları haritada gösteren bir karar destek sistemidir. Sistem, elle planlanan rotalarla algoritmanın ürettiği rotaları mesafe, süre ve yakıt maliyeti açısından karşılaştırarak tasarrufu somut rakamlarla ortaya koyar.

## 2. Problem Tanımı

Su bayileri, tüp dağıtımcıları, pastane ve market servisleri ile e-ticaret satıcıları gibi küçük ve orta ölçekli dağıtım işletmeleri, günlük teslimat rotalarını çoğunlukla elle veya sürücünün tecrübesine dayanarak planlar. Bu yöntem şu sorunlara yol açar:

- Gereksiz kilometre ve yakıt harcaması
- Teslimat saatlerinin kaçırılması ve müşteri memnuniyetsizliği
- Araç kapasitesinin verimsiz kullanılması
- Planlamaya harcanan zaman ve plancının kişisel bilgisine bağımlılık

Piyasadaki hazır rota yazılımlarının önemli bir kısmı yabancı menşeli, dolar bazlı abonelikli ve İngilizce arayüzlüdür. Bu durum küçük işletmeler için erişimi zorlaştırır.

Akademik olarak problem, **Zaman Pencereli ve Kapasiteli Araç Rotalama Problemi (CVRPTW)** olarak tanımlanır: Tek bir depodan çıkan, kapasitesi sınırlı araçların, her müşteriyi belirli bir zaman aralığında ziyaret ederek toplam mesafeyi veya maliyeti en aza indirecek şekilde rotalandırılması. Problem NP-zor sınıfındadır; bu nedenle sezgisel ve meta-sezgisel yöntemlerle çözülür.

## 3. Amaç

Küçük işletmelerin Excel ile hazırladığı sipariş listesinden, eğitim gerektirmeden ve hızlıca uygulanabilir dağıtım rotaları üretmek; elde edilen kazancı elle planlanan rotayla kıyaslayarak ölçülebilir hale getirmek.

## 4. Çözüm Mimarisi

Sistem dört katmandan oluşur:

1. **Veri katmanı:** Kullanıcı; müşteri adı, adres veya koordinat, talep miktarı ve zaman penceresi içeren Excel dosyasını yükler. `pandas` ile okunur ve doğrulanır.
2. **Mesafe katmanı:** Noktalar arası mesafe ve süre matrisi, OpenStreetMap tabanlı verilerle hesaplanır.
3. **Optimizasyon katmanı:** Google OR-Tools ile CVRPTW modeli kurulur. Kısıtlar: araç kapasitesi, zaman pencereleri, araç sayısı. Amaç: toplam mesafe ve maliyetin en aza indirilmesi.
4. **Sunum katmanı:** Streamlit arayüzü üzerinden sonuçlar sunulur. Rotalar Folium ile interaktif haritada gösterilir; elle planlanan rota ile optimize rota arasında mesafe, süre ve yakıt maliyeti karşılaştırması yapılır.

**Akış:** Excel yükle → veriyi doğrula → mesafe matrisini oluştur → OR-Tools ile optimize et → haritada göster → tasarruf raporunu üret.

## 5. Kullanılan Teknolojiler

| Teknoloji | Kullanım Amacı |
|---|---|
| Python | Ana programlama dili |
| Google OR-Tools | Rota optimizasyonu (CVRPTW) |
| pandas, openpyxl | Excel okuma ve veri işleme |
| Folium, OpenStreetMap | Harita ve rota görselleştirme |
| Streamlit | Web arayüzü |
| GitHub | Sürüm kontrolü |
| Cursor | Yapay zekâ destekli geliştirme |

## 6. Hedef Kitle

- 3-15 araçlı yerel dağıtım işletmeleri (su, tüp, ekmek, pastane, market, mobilya teslimatı)
- E-ticaret satıcıları ve küçük kurye firmaları
- Lojistik planlamayı elle yapan, ancak pahalı yazılıma bütçe ayıramayan işletme sahipleri
- Akademik kullanım: operasyonel araştırma ve lojistik derslerinde örnek uygulama

## 7. Kapsam ve Sınırlar

- Tek depo, sınırlı sayıda durak (yaklaşık 30-50) ve birkaç araç
- Statik mesafe/süre hesabı; gerçek zamanlı trafik kapsam dışıdır
- Müşteri verileri kişisel veri niteliği taşıdığından KVKK'ya uygun şekilde işlenir ve saklanmaz

## 8. Kazanımlar

**İşletme açısından:**
- Daha az kilometre ve yakıt maliyeti
- Zaman pencerelerine uyum ve müşteri memnuniyeti
- Dakikalar içinde rota planlama
- Tasarrufun rakamla görülebilmesi

**Akademik ve bireysel açıdan:**
- Operasyonel araştırma yöntemlerinin gerçek probleme uygulanması
- Yapay zekâ destekli, fazlara ayrılmış yazılım geliştirme deneyimi
- Güvenlik, performans, kullanıcı deneyimi ve ön yüz tasarım kalitesi ilkeleriyle bütünleşik bir ürün geliştirme
- Portfolyoda gösterilebilir, canlı yayında bir proje

## 9. Sonuç

RotaPlan, küçük dağıtım işletmelerinin rota planlamasını bilimsel bir yöntemle, Türkçe ve sade bir arayüzle erişilebilir hale getirmeyi hedefler.

Aşağıdaki rakamlar **tek bir senaryonun** `data/ornek_siparisler.xlsx` örnek verisiyle elde edilen sonuçlarıdır. Bu dosya 1 depo ve Bartın çevresinde 25 uydurma müşteri içerir; **gerçek bir işletme verisi değildir**. Mesafe, kuş uçuşu mesafenin 1,3 yol katsayısıyla çarpılmasıyla hesaplanmıştır. Yakıt tutarı, arayüzdeki örnek birim maliyet olan **8,00 TL/km** ile bulunmuştur; gerçek piyasa fiyatı değildir. Aylık tutar, günlük yakıt farkının 22 iş günü ile çarpımıdır. Çözücü her koşuda en fazla 10 saniye çalışmıştır.

### Örnek senaryo: elle plan ve optimize plan

Ayarlar: 3 araç, araç kapasitesi 100, depodan çıkış 08:00. Toplam talep 281’dir. Elle plan, Excel’deki `mevcut_sira` sırasına göre tek bir turun 25 müşteriyi sırayla ziyaret etmesidir.

| Ölçüt | Elle plan | Optimize plan | Fark |
|---|---:|---:|---:|
| Mesafe (km) | 79,63 | 51,44 | 28,19 km daha kısa |
| Mesafe tasarrufu | — | — | %35,40 |
| Süre (dk) | 399,96 | 466,00 | 66,04 dk daha uzun |
| Yakıt (TL) | 637,07 | 411,55 | 225,52 TL günlük tasarruf |
| Aylık tahmini kazanç (TL) | — | — | 4.961,42 |

Optimize planda 3 araç kullanılmıştır. Araç yükleri 94, 100 ve 87; araç mesafeleri 14,18 km, 25,94 km ve 11,33 km’dir. Süre karşılaştırmasında optimize planın süresi, kullanılan araçların sürelerinin toplamıdır. Bu senaryoda mesafe ve yakıt azalırken toplam süre artmıştır; nedeni, tek turluk elle plan ile üç aracın sürelerinin toplanması ve zaman pencerelerinde beklemelerdir.

### Duyarlılık: araç sayısı ve kapasite

Aynı örnek veri, aynı başlangıç saati (08:00) ve aynı 10 saniyelik çözüm süresiyle araç sayısı ve kapasite değiştirilmiştir. Elle plan mesafesi tüm satırlarda 79,63 km’dir.

| Araç sayısı | Kapasite | Durum | Kullanılan araç | Mesafe (km) | Süre (dk) | Yakıt (TL) | Mesafe tasarrufu (%) | Aylık kazanç (TL) |
|---:|---:|---|---:|---:|---:|---:|---:|---:|
| 2 | 80 | Çözüm yok | — | — | — | — | — | — |
| 2 | 100 | Çözüm yok | — | — | — | — | — | — |
| 2 | 120 | Çözüm yok | — | — | — | — | — | — |
| 2 | 150 | Çözüldü | 2 | 45,41 | 350 | 363,30 | 42,97 | 6.022,86 |
| 3 | 80 | Çözüm yok | — | — | — | — | — | — |
| 3 | 100 | Çözüldü | 3 | 51,44 | 466 | 411,55 | 35,40 | 4.961,42 |
| 3 | 120 | Çözüldü | 3 | 49,16 | 541 | 393,26 | 38,27 | 5.363,77 |
| 3 | 150 | Çözüldü | 2 | 45,41 | 350 | 363,30 | 42,97 | 6.022,86 |
| 4 | 80 | Çözüldü | 4 | 54,78 | 570 | 438,27 | 31,21 | 4.373,67 |
| 4 | 100 | Çözüldü | 3 | 51,44 | 512 | 411,55 | 35,40 | 4.961,42 |
| 4 | 120 | Çözüldü | 3 | 49,16 | 462 | 393,26 | 38,27 | 5.363,77 |
| 4 | 150 | Çözüldü | 2 | 45,41 | 350 | 363,30 | 42,97 | 6.022,86 |
| 5 | 80 | Çözüldü | 4 | 54,78 | 526 | 438,27 | 31,21 | 4.373,67 |
| 5 | 100 | Çözüldü | 3 | 51,44 | 512 | 411,55 | 35,40 | 4.961,42 |
| 5 | 120 | Çözüldü | 3 | 49,16 | 462 | 393,26 | 38,27 | 5.363,77 |
| 5 | 150 | Çözüldü | 2 | 45,41 | 350 | 363,30 | 42,97 | 6.022,86 |

Çözüm bulunamayan satırlarda toplam talep (281), araçların toplam kapasitesini aşmıştır. Bu örnek veride kapasite 150 olduğunda 2 araç yeterli olmuş ve ölçülen en kısa mesafe 45,41 km çıkmıştır. Kapasite 80 ve 4–5 araçta mesafe 54,78 km’ye yükselmiştir. Çözücü mesafeyi küçültmeyi hedefler; aynı mesafede süre satırdan satıra değişebilir, çünkü varış ve bekleme süreleri rotaya göre farklılaşır.

Bu tablo tek örnek dosyaya aittir. Başka bir sipariş listesinde tasarruf oranı ve uygun araç sayısı değişebilir.
