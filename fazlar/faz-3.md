# Faz 3: Excel Okuma ve Doğrulama

**Hafta 1** | Ön koşul: Faz 2

## Hedef
Excel'i güvenle okuyup hatalıysa anlaşılır Türkçe mesaj vermek.

## TODO
- [x] `src/veri.py`: `oku_siparisler(dosya)` fonksiyonu
- [x] Kontroller: zorunlu sütunlar, boş değer, negatif talep, koordinat aralığı, pencere başlangıç < bitiş
- [x] Yükleme sınırları: yalnızca `.xlsx`, en fazla 5 MB, en fazla 200 satır
- [x] Hata mesajı satır numarası söylesin
- [x] `tests/test_veri.py`: geçerli dosya, eksik sütun, negatif talep

## Kabul
- [x] `pytest` geçiyor
- [x] Örnek dosya hatasız okunuyor

## Commit
`faz-3: excel okuma ve doğrulama`
