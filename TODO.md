# RotaPlan TODO

Ana kontrol listesi. Ayrıntı için ilgili `fazlar/faz-N.md` dosyasına bak. Her faz **yeni bir sohbette** çalıştırılır; sohbete yalnızca o faz dosyası ve `.cursor/rules/` verilir.

## Sabit Kurallar (her fazda geçerli)

- [ ] **Güvenlik** (`guvenlik.mdc`): gizli bilgi koda yazılmaz, yükleme doğrulanır, kişisel veri saklanmaz
- [ ] **Performans** (`performans.mdc`): önbellek, çözücü süre sınırı, dış servis zaman aşımı
- [ ] **UX** (`ux.mdc`): sade Türkçe, açıklayıcı hata, 3 tıkta ana akış
- [ ] **Tasarım** (`frontend-tasarim.mdc`): tutarlı palet, okunabilirlik, mobil uyum

**Faz bitirme kuralı:** Kabul kriterleri tamam, `pytest` geçiyor, `streamlit run app.py` hatasız, commit atıldı. Bitmeden sonraki faza geçilmez.

---

## Hazırlık (Cursor dışı)

- [x] Proje seçildi: RotaPlan
- [x] GitHub reposu açıldı
- [x] Künye (PDF 1. sayfa) dolduruldu
- [x] `PROJE_MAKALESI.md` hazır
- [x] `YOL_HARITASI.md`, `fazlar/`, `.cursor/rules/` hazır
- [ ] Dosyalar Cursor'da proje klasörüne yerleştirildi
- [ ] Cursor Settings > Rules içinde 4 kural görünüyor
- [ ] İlk GitHub yüklemesi (commit + push)

---

## Faz 1: İskelet ve Veri (Hafta 1) | `fazlar/faz-1.md`

- [ ] Python 3.11 sanal ortam
- [ ] Klasörler: `src/`, `data/`, `tests/`
- [ ] `requirements.txt`, `.gitignore`, `.env.example`
- [ ] `data/ornek_siparisler.xlsx` (müşteri, enlem, boylam, talep, zaman penceresi, servis süresi)
- [ ] `src/veri.py`: Excel okuma ve doğrulama (Türkçe, satır numaralı hata)
- [ ] `app.py` test sayfası
- [ ] 3 pytest testi
- [ ] Commit: `faz-1: proje iskeleti, örnek veri ve excel doğrulama`

## Faz 2: Çözücü (Hafta 1-2) | `fazlar/faz-2.md`

- [ ] `src/mesafe.py`: Haversine yedek, sonra OSRM
- [ ] Geocoding önbellekli (adres varsa)
- [ ] `src/cozucu.py`: OR-Tools CVRPTW (kapasite, zaman penceresi, servis süresi)
- [ ] Çözüm süresi sınırı ve "çözüm yok" nedeni mesajı
- [ ] Çıktı: araç başına sıra, varış saati, yük, mesafe
- [ ] Testler: bilinen örnek, imkânsız kapasite, tek/çok araç
- [ ] 30-50 durak 30 sn içinde çözülüyor
- [ ] Commit: `faz-2: mesafe matrisi ve cvrptw çözücü`

## Faz 3: Arayüz ve Harita (Hafta 2) | `fazlar/faz-3.md`

- [ ] Sayfa düzeni: başlık, yan menü ayarlar, ana alan sonuçlar
- [ ] Excel yükleme, örnek dosya indirme, önizleme
- [ ] Ayarlar: araç sayısı, kapasite, depo, başlangıç saati
- [ ] "Rotaları Hesapla" + ilerleme göstergesi
- [ ] Folium haritası (araç başına renk, durak sırası)
- [ ] Araç özet kartları
- [ ] Rota Excel çıktısı ve Google Maps bağlantısı
- [ ] Boş / hata / yükleniyor ekranları
- [ ] Tema (`.streamlit/config.toml`), mobil kontrol
- [ ] Commit: `faz-3: streamlit arayüzü ve harita`

## Faz 4: Rapor ve Testler (Hafta 2-3) | `fazlar/faz-4.md`

- [ ] "Mevcut rota" girişi
- [ ] `src/karsilastirma.py`: mesafe, süre, yakıt maliyeti
- [ ] Tasarruf özeti (% ve TL) ve önce/sonra grafiği
- [ ] İndirilebilir rapor (PDF veya Excel)
- [ ] SQLite plan geçmişi (kişisel veri yok)
- [ ] Uç durum testleri (tek durak, 100 durak, boş dosya, aşan talep)
- [ ] Gerçekçi senaryo çalıştır, sonuçları not et
- [ ] Duyarlılık tablosu (araç sayısı / kapasite)
- [ ] Commit: `faz-4: karşılaştırma raporu, geçmiş ve testler`

## Faz 5: Cila ve Production (Hafta 3) | `fazlar/faz-5.md`

- [ ] Güvenlik taraması (gizli bilgi, yükleme sınırı, hata mesajı sızıntısı)
- [ ] Performans ölçümü (50 durak süresi not edildi)
- [ ] UX kontrolü: bir kişiye denettir
- [ ] Tasarım kontrolü: kontrast, mobil, tutarlılık
- [ ] Temiz ortamda sıfırdan kurulum testi
- [ ] `requirements.txt` sürümleri sabit
- [ ] README güncel, künye ile birebir aynı, ekran görüntüleri var
- [ ] `PROJE_MAKALESI.md` Sonuç bölümü gerçek rakamlarla güncellendi
- [ ] Commit: `faz-5: güvenlik, performans, ux ve production hazırlığı`

## Faz 6: Yayın (Hafta 3) | `fazlar/faz-6.md`

- [ ] Hocaya sor: özel alan adı şart mı?
- [ ] Yayın yolu seçildi (Streamlit Cloud veya Docker + VPS)
- [ ] Yayına alındı, `https://` açılıyor
- [ ] Canlıda tüm akış denendi
- [ ] Canlı URL README ve künyeye yazıldı
- [ ] Commit: `faz-6: canlı yayın ve demo bağlantısı`

---

## Teslim Öncesi Son Kontrol (PDF A-F)

- [ ] A: Kapak, klasör yapısı, GitHub bağlantıları tamam
- [ ] B: `PROJE_MAKALESI.md` problem, mimari, hedef kitle, kazanım içeriyor
- [ ] C: Yol haritası fazlı, sürümler net, 4 ilke kurallarda, GitHub düzenli
- [ ] D: Her faz ayrı sohbette, sistem yerelde hatasız, testler yapıldı
- [ ] E: Production build hatasız, `.env` tamam, veritabanı sorunsuz
- [ ] F: Canlı sunucuda SSL aktif, tüm fonksiyonlar çalışıyor
