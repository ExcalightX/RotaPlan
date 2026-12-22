"""Zaman pencereli çözücü testleri."""

from pathlib import Path

import numpy as np
import pytest

from src.cozucu import CozumHatasi, coz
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
# 1 km = 1 dakika varsayımı; süre matrisi mesafe ile aynı sayılar.
BILINEN_SURE = BILINEN_MATRIS.copy()
BILINEN_TALEPLER = [0, 1, 1, 1]


def _dakika(saat: object) -> int:
    metin = str(saat).strip()
    parca = metin.split(":")
    return int(parca[0]) * 60 + int(parca[1])


def _ornek_zaman_girdileri() -> tuple:
    df = oku_siparisler(ORNEK)
    mesafe, sure = mesafe_ve_sure_matrisi(
        df["enlem"].tolist(), df["boylam"].tolist()
    )
    return df, mesafe, sure


def _musteri_varislari(sonuc: dict) -> list[tuple[int, int]]:
    kayitlar: list[tuple[int, int]] = []
    for arac in sonuc["araclar"]:
        for dugum, dakika in zip(arac["duraklar"], arac["varis_dakika"]):
            if dugum != 0:
                kayitlar.append((int(dugum), int(dakika)))
    return kayitlar


def test_ornek_veride_pencere_ihlali_yok() -> None:
    df, mesafe, sure = _ornek_zaman_girdileri()
    sonuc = coz(
        mesafe,
        df["talep"].tolist(),
        arac_sayisi=3,
        kapasite=100,
        sure_matrisi=sure,
        pencere_baslangic=df["pencere_baslangic"].tolist(),
        pencere_bitis=df["pencere_bitis"].tolist(),
        servis_sureleri=df["servis_dk"].tolist(),
        calisma_baslangic="07:00",
        sure_siniri_sn=10,
    )

    bas = [_dakika(s) for s in df["pencere_baslangic"]]
    bit = [_dakika(s) for s in df["pencere_bitis"]]
    atanan = []
    for dugum, dakika in _musteri_varislari(sonuc):
        atanan.append(dugum)
        assert bas[dugum] <= dakika <= bit[dugum]
    assert sorted(atanan) == list(range(1, len(df)))

    for arac in sonuc["araclar"]:
        assert arac["yuk"] <= 100
        assert len(arac["varis_saatleri"]) == len(arac["duraklar"])
        assert arac["duraklar"][0] == 0
        assert arac["duraklar"][-1] == 0
        for saat in arac["varis_saatleri"]:
            assert len(saat) == 5 and saat[2] == ":"


def test_imkansiz_kapasite_nedenini_soyler() -> None:
    with pytest.raises(CozumHatasi, match="kapasite"):
        coz(BILINEN_MATRIS, [0, 6, 6, 6], arac_sayisi=1, kapasite=10)


def test_imkansiz_pencere_nedenini_soyler() -> None:
    # Depodan 1. müşteriye 1 dk; çalışma 08:00, pencere 08:00-08:00 olamaz
    # (veri katmanı başlangıç < bitiş ister). 30 dk yol, pencere 08:00-08:10.
    sure = np.array(
        [
            [0.0, 30.0, 5.0],
            [30.0, 0.0, 30.0],
            [5.0, 30.0, 0.0],
        ],
        dtype=float,
    )
    mesafe = sure.copy()
    with pytest.raises(CozumHatasi, match="zaman penceresi imkânsız"):
        coz(
            mesafe,
            [0, 1, 1],
            arac_sayisi=1,
            kapasite=10,
            sure_matrisi=sure,
            pencere_baslangic=["08:00", "08:00", "08:00"],
            pencere_bitis=["18:00", "08:10", "17:00"],
            servis_sureleri=[0, 5, 5],
            calisma_baslangic="08:00",
        )


def test_bilinen_ornekte_varis_pencere_icinde() -> None:
    sonuc = coz(
        BILINEN_MATRIS,
        BILINEN_TALEPLER,
        arac_sayisi=1,
        kapasite=10,
        sure_matrisi=BILINEN_SURE,
        pencere_baslangic=[0, 0, 0, 0],
        pencere_bitis=[100, 100, 100, 100],
        servis_sureleri=[0, 1, 1, 1],
        calisma_baslangic=0,
    )
    arac = sonuc["araclar"][0]
    assert "varis_saatleri" in arac
    for dugum, dakika in zip(arac["duraklar"], arac["varis_dakika"]):
        if dugum != 0:
            assert 0 <= dakika <= 100
