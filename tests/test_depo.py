"""Plan geçmişi: kaydet, listele ve boş veritabanı."""

from datetime import datetime
from pathlib import Path

from src.depo import hazirla, plan_kaydet, planlari_listele

AYARLAR = {
    "arac_sayisi": 3,
    "kapasite": 100.0,
    "baslangic_saat": "08:00",
    "sure_siniri_sn": 10,
    "yakit_tl_km": 8.0,
}
OZET = {
    "durak_sayisi": 26,
    "kullanilan_arac": 3,
    "toplam_mesafe_km": 42.5,
    "mevcut_mesafe_km": 50.0,
    "mesafe_yuzde": 15.0,
    "gunluk_tasarruf_tl": 60.0,
    "aylik_tasarruf_tl": 1320.0,
}


def test_bos_veritabani_liste_bos(tmp_path: Path) -> None:
    yol = tmp_path / "bos.db"
    assert not yol.exists()
    hazirla(yol)
    assert yol.exists()
    assert planlari_listele(yol) == []


def test_plan_kaydedilir(tmp_path: Path) -> None:
    yol = tmp_path / "kayit.db"
    kayit_id = plan_kaydet(
        AYARLAR,
        OZET,
        yol=yol,
        tarih=datetime(2026, 12, 21, 14, 30, 0),
    )
    assert kayit_id == 1
    kayitlar = planlari_listele(yol)
    assert len(kayitlar) == 1
    kayit = kayitlar[0]
    assert kayit["tarih"] == "2026-12-21 14:30:00"
    assert kayit["arac_sayisi"] == 3
    assert kayit["kapasite"] == 100.0
    assert kayit["baslangic_saat"] == "08:00"
    assert kayit["toplam_mesafe_km"] == 42.5
    assert kayit["aylik_tasarruf_tl"] == 1320.0
    assert "musteri" not in kayit
    assert "adres" not in kayit


def test_planlar_listelenir(tmp_path: Path) -> None:
    yol = tmp_path / "liste.db"
    plan_kaydet(
        AYARLAR,
        OZET,
        yol=yol,
        tarih=datetime(2026, 12, 20, 9, 0, 0),
    )
    ikinci = dict(OZET)
    ikinci["toplam_mesafe_km"] = 40.0
    plan_kaydet(
        AYARLAR,
        ikinci,
        yol=yol,
        tarih=datetime(2026, 12, 21, 10, 0, 0),
    )
    kayitlar = planlari_listele(yol)
    assert len(kayitlar) == 2
    assert kayitlar[0]["tarih"] == "2026-12-21 10:00:00"
    assert kayitlar[0]["toplam_mesafe_km"] == 40.0
    assert kayitlar[1]["tarih"] == "2026-12-20 09:00:00"
