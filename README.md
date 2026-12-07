# RotaPlan

**Zaman Pencereli ve Kapasiteli Araç Rotalama Problemi için Karar Destek Sistemi**

RotaPlan, yerel dağıtım işletmeleri (su bayileri, tüp dağıtımcıları, pastane ve market servisleri, e-ticaret satıcıları) için geliştirilen, zaman pencereli ve kapasiteli araç rotalama problemini (CVRPTW) çözen bir karar destek sistemidir. Kullanıcı; müşteri adreslerini, talep miktarlarını, teslimat zaman aralıklarını ve araç kapasitelerini içeren bir Excel dosyasını yükler. Sistem, Python ve Google OR-Tools ile en kısa mesafeli ve en düşük maliyetli rotaları hesaplar, sonuçları interaktif bir harita üzerinde gösterir. Elle planlanan rotalarla algoritmanın ürettiği rotalar mesafe, süre ve yakıt maliyeti açısından karşılaştırılır.

## Teknolojiler

Python, Google OR-Tools, pandas, Streamlit, Folium

## Kurulum

```bash
git clone https://github.com/KULLANICI_ADIN/RotaPlan.git
cd RotaPlan
pip install -r requirements.txt
streamlit run app.py
```
