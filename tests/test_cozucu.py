"""Kapasiteli çözücü testleri."""

from pathlib import Path

import numpy as np

from src.cozucu import coz
from src.mesafe import mesafe_ve_sure_matrisi
from src.veri import oku_siparisler

KOK = Path(__file__).resolve().parents[1]
ORNEK = KOK / "data" / "ornek_siparisler.xlsx"

# Depo (0) ve üç müşteri bir doğru üzerinde: 0 --1-- 1 --1-- 2 --1-- 3
BILINEN_MATRIS = np.array(
    [
        [0.0, 1.0, 2.0, 3.0],
        [1.0, 0.0, 1.0, 2.0],
        [2.0, 1.0, 0.0, 1.0],
        [3.0, 2.0, 1.0, 0.0],
    ],
    dtype=float,
)
BILINEN_TALEPLER = [0, 1, 1, 1]


def _musteriler(sonuc: dict) -> list[int]:
    atanan: list[int] = []
    for arac in sonuc["araclar"]:
        atanan.extend(d for d in arac["duraklar"] if d != 0)
    return atanan


def test_kucuk_bilinen_ornek() -> None:
    sonuc = coz(BILINEN_MATRIS, BILINEN_TALEPLER, arac_sayisi=1, kapasite=10)
    assert sorted(_musteriler(sonuc)) == [1, 2, 3]
    # Gidiş-dönüş en kısa tur: 0-1-2-3-0 veya tersi, mesafe 6
    assert abs(sonuc["toplam_mesafe"] - 6.0) < 1e-9
    assert sonuc["araclar"][0]["yuk"] == 3
    assert sonuc["araclar"][0]["duraklar"][0] == 0
    assert sonuc["araclar"][0]["duraklar"][-1] == 0


def test_tek_arac_tum_musterileri_alir() -> None:
    sonuc = coz(BILINEN_MATRIS, BILINEN_TALEPLER, arac_sayisi=1, kapasite=10)
    kullanilan = [a for a in sonuc["araclar"] if any(d != 0 for d in a["duraklar"])]
    assert len(kullanilan) == 1
    assert sorted(_musteriler(sonuc)) == [1, 2, 3]
    assert kullanilan[0]["yuk"] <= 10


def test_cok_arac_kapasiteyi_asmaz() -> None:
    # Her müşteri talebi 6, kapasite 10: tek araç yetmez, en az iki araç gerekir
    talepler = [0, 6, 6, 6]
    sonuc = coz(BILINEN_MATRIS, talepler, arac_sayisi=3, kapasite=10, sure_siniri_sn=5)
    assert sorted(_musteriler(sonuc)) == [1, 2, 3]
    kullanilan = [a for a in sonuc["araclar"] if any(d != 0 for d in a["duraklar"])]
    assert len(kullanilan) >= 2
    for arac in sonuc["araclar"]:
        assert arac["yuk"] <= 10
        assert arac["mesafe"] >= 0


def test_ornek_veride_kapasite_ve_atama() -> None:
    df = oku_siparisler(ORNEK)
    mesafe, _sure = mesafe_ve_sure_matrisi(
        df["enlem"].tolist(), df["boylam"].tolist()
    )
    talepler = df["talep"].tolist()
    kapasite = 100
    arac_sayisi = 3
    sonuc = coz(mesafe, talepler, arac_sayisi=arac_sayisi, kapasite=kapasite)

    musteri_indeksleri = list(range(1, len(df)))
    assert sorted(_musteriler(sonuc)) == musteri_indeksleri
    for arac in sonuc["araclar"]:
        assert arac["yuk"] <= kapasite
        assert arac["duraklar"][0] == 0
        assert arac["duraklar"][-1] == 0
