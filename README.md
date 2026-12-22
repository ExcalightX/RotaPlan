# RotaPlan

**Zaman Pencereli ve Kapasiteli Araç Rotalama Problemi için Karar Destek Sistemi**

Yerel dağıtım işletmeleri için Excel'den yüklenen siparişleri, araç kapasitesi ve zaman pencerelerine göre optimize edip en kısa rotaları haritada gösteren karar destek sistemi.

## Teknolojiler

- Python 3.13
- Google OR-Tools
- pandas, openpyxl
- Streamlit
- Folium, OpenStreetMap
- SQLite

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

![Mobil görünüm](docs/ekran-mobil.png)
