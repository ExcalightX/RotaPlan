# RotaPlan Kullanım Kılavuzu

RotaPlan, günlük teslimat siparişlerinizi bir Excel dosyasından okuyup araçlarınız için en kısa ve uygun rotaları hazırlar. Planı haritada görür, elle yaptığınız planla karşılaştırır, kuryeye telefonundan açılacak yol tarifi gönderebilirsiniz.

## 1. Uygulamayı açma

Kurulumdan sonra proje klasöründe şu komutla açılır:

```bash
venv\Scripts\activate
streamlit run app.py
```

Tarayıcıda `http://localhost:8501` adresi açılır. Canlı sunucuda ise size verilen `https://` adresini açmanız yeterlidir.

## 2. Sipariş dosyasını hazırlama

Sipariş listenizi **.xlsx** formatında hazırlayın (en fazla 5 MB). En kolayı, uygulamadaki **"Örnek dosyayı indir"** düğmesiyle örneği indirip kendi bilgilerinizi yazmaktır.

Dosyada şu sütunlar bulunur (sütun adlarını değiştirmeyin):

| Sütun | Anlamı |
|---|---|
| `musteri` | Müşteri veya nokta adı |
| `enlem` | Enlem koordinatı (örnek: 41.6344) |
| `boylam` | Boylam koordinatı (örnek: 32.3375) |
| `talep` | Teslim edilecek miktar (0 veya daha büyük bir sayı) |
| `pencere_baslangic` | Teslimatın başlayabileceği saat (örnek: 08:00) |
| `pencere_bitis` | Teslimatın bitmesi gereken saat (örnek: 12:00) |
| `servis_dk` | Müşteride geçirilen süre (dakika) |
| `mevcut_sira` | Şu an elle uyguladığınız durak sırası (karşılaştırma için) |

**Önemli:**
- Örnek dosyada olduğu gibi **ilk satır deponuzdur** (talep 0).
- Başlangıç saati bitiş saatinden önce olmalıdır.
- Koordinatları Google Maps'te noktaya sağ tıklayarak öğrenebilirsiniz.

## 3. Ayarları yapma

Sol taraftaki **Ayarlar** bölümünde:

| Ayar | Ne işe yarar |
|---|---|
| Araç sayısı | Kullanabileceğiniz araç adedi |
| Araç kapasitesi | Bir aracın taşıyabileceği toplam miktar |
| Başlangıç saati | Araçların depodan çıkış saati |
| Çözüm süresi (saniye) | Programın en iyi rotayı arama süresi. Uzun olursa sonuç biraz daha iyi olabilir |
| Yakıt birim maliyeti (TL/km) | Yakıt hesabı için kilometre başına maliyet. Varsayılan değer örnektir, **kendi maliyetinizle değiştirin** |

## 4. Rotaları hesaplama

1. **Dosya seç** ile Excel dosyanızı yükleyin.
2. "Durak yüklendi" mesajını ve **Yüklenen duraklar** tablosunu kontrol edin.
3. **Rotaları Hesapla** düğmesine basın.

Hesaplama birkaç saniye sürer. Bir hata olursa ekranda hangi satırda ne sorun olduğu yazar, dosyayı düzeltip tekrar yükleyin.

## 5. Sonuçları okuma

**Harita:** Siyah işaret depodur. Renkli daireler araçların rotalarıdır, içindeki sayı o aracın durak sırasını gösterir. Bir durağa tıklayınca müşteri adını görürsünüz.

**Araç özetleri:** Her araç için durak sayısı, toplam mesafe, süre ve taşınan yük gösterilir. **"Araç N rotasını telefonda aç"** düğmesi, rotayı kuryenin telefonunda yol tarifi olarak açar.

**Rotayı kuryenin telefonuna gönderme:** RotaPlan telefona bildirim ya da mesaj göndermez. Bunun yerine her araç için bir Google Haritalar bağlantısı üretir. Kuryeye iletmenin yolları:

1. Bağlantıyı kopyalayıp **WhatsApp veya SMS** ile kuryeye gönderin. Kurye telefonunda bağlantıya dokununca Google Haritalar rotayı açar.
2. Uygulamayı doğrudan kuryenin telefonunda açıp **"Araç N rotasını telefonda aç"** düğmesine basın.
3. Bilgisayarda bağlantıyı açtığınızda Google Haritalar "Yol tariflerini [telefon adı] cihazına gönderin" seçeneğini gösterebilir. Buradaki telefon, **Google Haritalar'a giriş yaptığınız Google hesabına bağlı cihazdır**. Rotayı başka bir telefona göndermek için o telefonda aynı Google hesabıyla oturum açık olmalı ya da 1. yol kullanılmalıdır. Bu, RotaPlan'ın değil Google hesabınızın ayarıdır.

**Elle plan ile karşılaştırma:** Excel'deki `mevcut_sira` sütununa göre elle yaptığınız plan ile RotaPlan'ın önerdiği plan yan yana verilir: mesafe, süre ve yakıt maliyeti. Aylık tahmini kazanç, günlük yakıt farkının 22 iş günüyle çarpılmasıyla bulunur.

> Süre değerinde dikkat: Yeni planda tüm araçların süreleri toplanır ve zaman pencerelerini beklemek de süreye eklenir. Bu yüzden yeni plan daha kısa mesafeli olsa da toplam süre daha uzun görünebilir.

**İndirme:** Rota listesini ve karşılaştırma raporunu Excel olarak indirebilirsiniz.

## 6. Geçmiş planlar

Ekranın altında önceki hesaplamaların özeti (tarih, ayarlar, mesafe, tasarruf) tutulur. **Müşteri adı ve adresi kaydedilmez.** Sunucu yeniden başlarsa bu kayıtlar silinebilir.

## 7. Sık karşılaşılan sorunlar

| Sorun | Çözüm |
|---|---|
| "Yalnızca .xlsx kabul edilir" | Dosyayı Excel'de **Farklı Kaydet** ile `.xlsx` olarak kaydedin |
| Satır numaralı hata mesajı | O satırdaki boş, negatif ya da hatalı değeri düzeltin |
| "Çözüm bulunamadı" | Araç sayısını veya kapasiteyi artırın ya da zaman penceresini genişletin |
| Rotalar beklediğinizden uzun | Koordinatları kontrol edin, doğru olduğundan emin olun |
| Sayfa açılmıyor | Terminalde `streamlit run app.py` çalışıyor mu ve adres doğru mu kontrol edin |
| Kuryenin telefonuna rota gelmiyor | Bağlantıyı kopyalayıp WhatsApp ya da SMS ile gönderin, Google hesabı ayarına gerek kalmaz |

## 8. Gizlilik

Yüklediğiniz dosyadaki müşteri adı ve adresleri sistem kalıcı olarak saklamaz. Yalnızca plan tarihi, ayarlar ve sonuç özeti tutulur.
