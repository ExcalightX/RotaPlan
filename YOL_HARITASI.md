# RotaPlan Yol Haritası

Proje 3 hafta, 13 küçük faz. Her faz ayrı dosyadır (`fazlar/faz-N.md`) ve **ayrı bir sohbette** çalıştırılır. Faz dosyaları kısa tutulur, böylece bağlam şişmez ve token tüketimi düşük kalır.

## Teknolojiler ve Sürümler

| Teknoloji | Sürüm | Amaç |
|---|---|---|
| Python | 3.13 | Ana dil |
| Google OR-Tools | 9.15 | CVRPTW çözümü |
| pandas / openpyxl | 3.1.2 / 3.1.5 | Veri işleme, Excel okuma |
| Streamlit | 1.68.0 | Web arayüzü |
| Folium / streamlit-folium | 1.0.0 / 0.28.1 | Harita |
| SQLite | 3 (Python yerleşik) | Plan geçmişi |
| pytest | 9.2.0 | Testler |
| Git / GitHub | güncel | Sürüm kontrolü |

Kesin sürümler Faz 1'de kurulumdan sonra `pip freeze` ile `requirements.txt` içine sabitlenir.

## Fazlar

| Faz | Hafta | Konu |
|---|---|---|
| 1 | 1 | Ortam ve iskelet |
| 2 | 1 | Örnek veri |
| 3 | 1 | Excel okuma ve doğrulama |
| 4 | 1 | Mesafe ve süre matrisi |
| 5 | 2 | Çözücü çekirdeği (kapasite) |
| 6 | 2 | Zaman penceresi ve çözüm hataları |
| 7 | 2 | Arayüz iskeleti |
| 8 | 2 | Hesapla ve harita |
| 9 | 3 | Karşılaştırma ve rapor |
| 10 | 3 | Veritabanı ve yapılandırma |
| 11 | 3 | Uç durum testleri ve senaryo |
| 12 | 3 | Cila ve production hazırlığı |
| 13 | 3 | Yayın |

## Çalışma Kuralları

1. Her faz yeni sohbette başlar. Sohbete yalnızca o faz dosyası verilir; kurallar `.cursor/rules` ile otomatik yüklenir.
2. Faz bitmeden sonrakine geçilmez. Kabul maddeleri işaretlenir.
3. Her faz sonunda `streamlit run app.py` ve `pytest` çalıştırılır.
4. Her faz ayrı commit ile GitHub'a gönderilir (`faz-N: açıklama`).
5. Gizli bilgi (`.env`, anahtar) GitHub'a gönderilmez.

## Dört Temel İlke

Ayrıntılı kurallar `.cursor/rules/` altındaki dosyalardadır ve `alwaysApply: true` olduğu için her yapay zekâ sohbetinde otomatik uygulanır. Özetleri:

**1. Güvenlik** (`guvenlik.mdc`)
- Gizli bilgi koda yazılmaz, `.env` kullanılır ve GitHub'a gönderilmez.
- Yüklenen dosya doğrulanır: uzantı, boyut (5 MB), satır sayısı (200), sütun ve veri türü.
- Kullanıcı girdisi HTML olarak basılmaz (harita açılır pencerelerinde metin kaçışı).
- SQL sorguları parametreli yazılır.
- Kişisel veri (müşteri adı, adres) kalıcı saklanmaz (KVKK).
- Hata mesajında dosya yolu ve iç yapı gösterilmez.

**2. Performans ve Hız** (`performans.mdc`)
- Mesafe matrisi ve çözücü sonuçları önbelleğe alınır.
- Çözücüye süre sınırı konur, süre dolunca en iyi çözüm gösterilir.
- Dış servis çağrılarında zaman aşımı vardır, servis yanıt vermezse yedek yönteme geçilir.
- Excel okunurken yalnızca gerekli sütunlar yüklenir.
- Uzun işlemlerde ilerleme göstergesi vardır, süreler ölçülüp not edilir.

**3. Kullanıcı Deneyimi (UX)** (`ux.mdc`)
- Hedef kullanıcı teknik bilgisi olmayan işletme sahibidir, ana akış 3 tıkta tamamlanır.
- Metinler sade Türkçe olur, teknik terim kullanılmaz.
- Hata mesajı sorunu ve çözümünü söyler, satır numarası belirtir.
- Boş, yükleniyor ve hata durumları için ayrı ekranlar bulunur.
- Sonuçlar rakamla verilir ("aylık yaklaşık X TL tasarruf"), kurye için Google Maps bağlantısı sunulur.

**4. Front-End Tasarım Kalitesi** (`frontend-tasarim.mdc`)
- Tutarlı renk paleti ve en fazla 2 yazı tipi kullanılır.
- Kontrast erişilebilir olur (en az WCAG AA, 4.5:1).
- Düzen masaüstü ve mobilde denenir, yatay kaydırma olmaz.
- Rota renkleri ayırt edilebilir, araç numarası da gösterilir.
- Tema `.streamlit/config.toml` ile ayarlanır, grafikler sade tutulur.

## GitHub

Kaynak kod ve tüm belgeler https://github.com/ExcalightX/RotaPlan adresindedir. Her faz ayrı commit ile gönderilir (`faz-N: açıklama`).

## Kapsam Dışı (süre kalırsa)

OSRM ile gerçek yol mesafesi, adresten koordinat bulma (geocoding), PDF rapor.
