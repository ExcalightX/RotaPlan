# RotaPlan

**Zaman Pencereli ve Kapasiteli Araç Rotalama Problemi için Karar Destek Sistemi**

Yerel dağıtım işletmeleri için Excel'den yüklenen siparişleri, araç kapasitesi ve zaman pencerelerine göre optimize edip en kısa rotaları haritada gösteren karar destek sistemi.

## Proje Künyesi

| Alan | Bilgi |
|---|---|
| Projenin Adı | RotaPlan |
| Projenin Konusu ve Amacı | Yerel dağıtım işletmeleri için Excel'den yüklenen siparişleri, araç kapasitesi ve zaman pencerelerine göre optimize edip en kısa rotaları haritada gösteren karar destek sistemi. |
| Kullanılan Temel Teknolojiler | Python 3.13, Google OR-Tools, pandas, openpyxl, Streamlit, Folium (OpenStreetMap), SQLite, GitHub, Cursor |
| Canlı Sunucu (Demo) URL | Yayın sonrası eklenecek |
| GitHub Kaynak Kod Linki | https://github.com/ExcalightX/RotaPlan |
| Öğrencinin Adı Soyadı | Göktuğ Vefa Uysal |
| Öğrenci Numarası / Program | 25019921058 |
| Dersin Adı ve Kodu | Yapay Zeka Ve Bulut Teknolojileri YZP203 |
| Danışman Öğretim Elemanı | Öğr. Gör. Celal DEMİR |
| Teslim Tarihi | ... |

## Teknolojiler

- Python 3.13
- Google OR-Tools 9.15
- pandas 3.1.2, openpyxl 3.1.5
- Streamlit 1.68.0
- Folium 1.0.0, OpenStreetMap
- SQLite 3

## Kurulum

Python 3.13 gerekir.

```bash
py -3.13 -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

macOS veya Linux için:

```bash
python3.13 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Çalıştırma

```bash
streamlit run app.py
```

Tarayıcıda açılan sayfada örnek dosyayı indirip yükleyebilir veya kendi `.xlsx` sipariş listenizi kullanabilirsiniz.

## Canlı demo

Yayın sonrası eklenecek.

## Ekran görüntüleri

<!-- Ekran görüntüsü: ana sayfa (dosya yükleme) -->

![Ana sayfa](docs/ekran-ana-sayfa.png)

<!-- Ekran görüntüsü: yüklenen duraklar ve hesaplama -->

![Yüklenen duraklar](docs/ekran-yukleme.png)

<!-- Ekran görüntüsü: harita ve araç özetleri -->

![Harita ve rota sonuçları](docs/ekran-harita.png)

<!-- Ekran görüntüsü: elle plan karşılaştırması -->

![Karşılaştırma](docs/ekran-karsilastirma.png)

<!-- Ekran görüntüsü: mobil görünüm -->

![Mobil görünüm](docs/docsekran-mobil.png)
