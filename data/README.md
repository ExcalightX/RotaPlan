# Örnek sipariş dosyası

Bu klasördeki `ornek_siparisler.xlsx` dosyası 1 depo ve Bartın çevresindeki 25 uydurma müşteriyi içerir. Gerçek kişi bilgisi yoktur.

Varsayılan araç kapasitesi **100 birim** kabul edilir. Toplam talep **281** olduğu için en az **3 araç** gerekir; hiçbir tek sipariş kapasiteyi aşmaz.

## Sütunlar

| Sütun | Açıklama |
| --- | --- |
| `musteri` | Durak adı (depo veya müşteri). |
| `enlem` | WGS84 enlem (derece). |
| `boylam` | WGS84 boylam (derece). |
| `talep` | Teslim edilecek miktar (depo için 0). |
| `pencere_baslangic` | Teslimatın en erken saati (`SS:DD`). |
| `pencere_bitis` | Teslimatın en geç saati (`SS:DD`). |
| `servis_dk` | Durakta geçen servis süresi (dakika). |
| `mevcut_sira` | Elle planlanmış ziyaret sırası (depo 0; karşılaştırma için). |
