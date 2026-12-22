# RotaPlan Yol Haritası

Proje 3 hafta (6 faz) sürecek şekilde planlanmıştır. Her faz ayrı bir dosyadadır (`fazlar/faz-N.md`) ve yapay zekâ asistanında **ayrı bir sohbette** çalıştırılır. Bu sayede bağlam şişmez, token tüketimi düşük kalır.

## Teknolojiler ve Sürümler

| Teknoloji | Sürüm | Amaç |
|---|---|---|
| Python | 3.11 | Ana dil |
| Google OR-Tools | 9.x | CVRPTW çözümü |
| pandas | 2.x | Veri işleme |
| openpyxl | 3.x | Excel okuma |
| Streamlit | 1.x | Web arayüzü |
| Folium | 0.x | Harita |
| streamlit-folium | 0.x | Harita entegrasyonu |
| requests | 2.x | Geocoding / mesafe servisleri |
| SQLite | 3 (Python yerleşik) | Plan geçmişi |
| pytest | 8.x | Testler |
| Git / GitHub | güncel | Sürüm kontrolü |

Kesin sürümler Faz 1'de kurulumdan sonra `pip freeze` çıktısıyla `requirements.txt` içine sabitlenir.

## Fazlar

| Faz | Hafta | Konu | Dosya |
|---|---|---|---|
| 1 | 1 | Proje iskeleti, ortam, örnek veri, Excel okuma ve doğrulama | `fazlar/faz-1.md` |
| 2 | 1-2 | Mesafe matrisi ve OR-Tools CVRPTW çözücü | `fazlar/faz-2.md` |
| 3 | 2 | Streamlit arayüzü ve harita | `fazlar/faz-3.md` |
| 4 | 2-3 | Karşılaştırma raporu, SQLite geçmiş, testler | `fazlar/faz-4.md` |
| 5 | 3 | Güvenlik, performans, UX ve tasarım cilası; production hazırlığı | `fazlar/faz-5.md` |
| 6 | 3 | Sunucuya yükleme, SSL, alan adı | `fazlar/faz-6.md` |

## Çalışma Kuralları

1. Her faz yeni bir sohbette başlatılır. Sohbete yalnızca ilgili `faz-N.md` ve `.cursor/rules` verilir.
2. Bir faz bitmeden sonrakine geçilmez. Kabul kriterleri işaretlenir.
3. Her fazın sonunda sistem yerelde hatasız çalıştırılır, uç durumlar denenir.
4. Her faz GitHub'a düzenli commit ile yüklenir (`faz-N: kısa açıklama`).
5. Gizli bilgiler (`.env`, anahtarlar) asla GitHub'a gönderilmez.

## Dört Temel İlke

Ayrıntıları `.cursor/rules/` altındadır ve her fazda uygulanır:

1. **Güvenlik:** `guvenlik.mdc`
2. **Performans ve Hız:** `performans.mdc`
3. **Kullanıcı Deneyimi (UX):** `ux.mdc`
4. **Front-End Tasarım Kalitesi:** `frontend-tasarim.mdc`

## Hedef Klasör Yapısı

```
RotaPlan/
├── .cursor/rules/
├── fazlar/
├── data/
├── src/
├── tests/
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── PROJE_MAKALESI.md
└── YOL_HARITASI.md
```
