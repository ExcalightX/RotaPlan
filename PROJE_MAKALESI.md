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

RotaPlan, küçük dağıtım işletmelerinin rota planlamasını bilimsel bir yöntemle, Türkçe ve sade bir arayüzle erişilebilir hale getirmeyi hedefler. Proje tamamlandığında, gerçek veya gerçekçi verilerle elde edilen karşılaştırma sonuçları bu belgeye eklenecektir.
