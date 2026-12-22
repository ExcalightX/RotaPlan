"""Karşılaştırma modülü: elle hesaplanmış küçük rota örneği."""

import math

import numpy as np
import pytest

from src.cozucu import coz
from src.karsilastirma import (
    AYLIK_IS_GUNU,
    KarsilastirmaHatasi,
    karsilastir,
    mevcut_durak_sirasi,
    mevcut_rota_ozeti,
    rapor_excel_baytlari,
    rota_mesafe_km,
    tasarruf_ozeti,
    yakit_maliyeti_tl,
)
from src.mesafe import mesafe_ve_sure_matrisi

# 4 nokta. Mesafeler km; elle toplamak için tam sayılar seçildi.
#     0  1  2  3
# 0   0  2  5  4
# 1   2  0  3  6
# 2   5  3  0  2
# 3   4  6  2  0
ELLE_MATRIS = np.array(
    [
        [0.0, 2.0, 5.0, 4.0],
        [2.0, 0.0, 3.0, 6.0],
        [5.0, 3.0, 0.0, 2.0],
        [4.0, 6.0, 2.0, 0.0],
    ],
    dtype=float,
)
# 1 km = 1 dakika: süre toplamı da elle kontrol edilir.
ELLE_SURE = ELLE_MATRIS.copy()
SERVIS = [0.0, 5.0, 5.0, 5.0]
TALEPLER = [0, 1, 1, 1]
# Depo 0; ziyaret sırası müşteri 2, sonra 3, sonra 1.
# Durak indeksleri: 0 -> 2 -> 3 -> 1 -> 0
MEVCUT_SIRA = [0, 3, 1, 2]
BIRIM_TL_KM = 10.0

# Elle hesap:
# Mevcut rota 0-2-3-1-0: 5 + 2 + 6 + 2 = 15 km
# Süre: 15 dk yol + 3 müşteri * 5 dk servis = 30 dk
# Yakıt: 15 km * 10 TL/km = 150 TL
MEVCUT_KM = 15.0
MEVCUT_DK = 30.0
MEVCUT_TL = 150.0

# En kısa tur 0-1-2-3-0 veya tersi 0-3-2-1-0: 2+3+2+4 = 11 km
# Süre: 11 dk yol + 15 dk servis = 26 dk
# Yakıt: 11 km * 10 TL/km = 110 TL
OPTIMIZE_KM = 11.0
OPTIMIZE_DK = 26.0
OPTIMIZE_TL = 110.0

# Tasarruf: 4 km, % (4/15)*100, 40 TL/gün, 40*22 = 880 TL/ay
TASARRUF_KM = 4.0
TASARRUF_YUZDE = 4.0 / 15.0 * 100.0
TASARRUF_TL = 40.0
TASARRUF_AYLIK = 40.0 * AYLIK_IS_GUNU


def test_mevcut_sira_ziyaret_sirasini_uretir() -> None:
    assert mevcut_durak_sirasi(MEVCUT_SIRA) == [0, 2, 3, 1, 0]


def test_elle_dogrulanmis_mevcut_ve_optimize_mesafe() -> None:
    mevcut_duraklar = mevcut_durak_sirasi(MEVCUT_SIRA)
    assert rota_mesafe_km(mevcut_duraklar, ELLE_MATRIS) == MEVCUT_KM
    assert rota_mesafe_km([0, 1, 2, 3, 0], ELLE_MATRIS) == OPTIMIZE_KM
    assert rota_mesafe_km([0, 3, 2, 1, 0], ELLE_MATRIS) == OPTIMIZE_KM

    mevcut = mevcut_rota_ozeti(
        MEVCUT_SIRA, ELLE_MATRIS, ELLE_SURE, SERVIS, BIRIM_TL_KM
    )
    assert mevcut["duraklar"] == [0, 2, 3, 1, 0]
    assert mevcut["mesafe_km"] == MEVCUT_KM
    assert mevcut["sure_dk"] == MEVCUT_DK
    assert mevcut["yakit_tl"] == MEVCUT_TL

    sonuc = coz(ELLE_MATRIS, TALEPLER, arac_sayisi=1, kapasite=10, sure_siniri_sn=5)
    paket = karsilastir(
        MEVCUT_SIRA,
        ELLE_MATRIS,
        ELLE_SURE,
        SERVIS,
        sonuc,
        BIRIM_TL_KM,
    )
    assert math.isclose(paket["optimize"]["mesafe_km"], OPTIMIZE_KM, rel_tol=1e-9)
    assert math.isclose(paket["optimize"]["sure_dk"], OPTIMIZE_DK, rel_tol=1e-9)
    assert math.isclose(paket["optimize"]["yakit_tl"], OPTIMIZE_TL, rel_tol=1e-9)

    tasarruf = paket["tasarruf"]
    assert math.isclose(tasarruf["mesafe_fark_km"], TASARRUF_KM, rel_tol=1e-9)
    assert math.isclose(tasarruf["mesafe_yuzde"], TASARRUF_YUZDE, rel_tol=1e-9)
    assert math.isclose(tasarruf["yakit_fark_tl"], TASARRUF_TL, rel_tol=1e-9)
    assert math.isclose(tasarruf["aylik_tasarruf_tl"], TASARRUF_AYLIK, rel_tol=1e-9)
    assert math.isclose(tasarruf["sure_fark_dk"], MEVCUT_DK - OPTIMIZE_DK, rel_tol=1e-9)


def test_yakit_birim_maliyetle_carpilir() -> None:
    assert yakit_maliyeti_tl(15.0, 10.0) == 150.0
    assert yakit_maliyeti_tl(11.0, 8.0) == 88.0


def test_tekrarli_mevcut_sira_hata_verir() -> None:
    with pytest.raises(KarsilastirmaHatasi, match="eksik veya tekrarlı"):
        mevcut_durak_sirasi([0, 1, 1, 2])


def test_koordinatli_uc_durakta_mesafe_elle_dogrulanir() -> None:
    """Ekvator üzerinde 1'er boylam derecesi: yol = derece * yarıçap * pi/180 * 1.3."""
    from src.mesafe import DUNYA_YARI_CAP_KM, YOL_KATSAYISI

    bir_derece = DUNYA_YARI_CAP_KM * math.pi / 180.0 * YOL_KATSAYISI
    # Depo 0°, müşteri A 1°, müşteri B 2°. Mevcut sıra depoyu B'ye önce götürür.
    enlemler = [0.0, 0.0, 0.0]
    boylamlar = [0.0, 1.0, 2.0]
    mesafe, sure = mesafe_ve_sure_matrisi(enlemler, boylamlar)
    mevcut_sira = [0, 2, 1]  # 0 -> B -> A -> 0
    duraklar = mevcut_durak_sirasi(mevcut_sira)
    assert duraklar == [0, 2, 1, 0]

    # 0-2: 2 derece, 2-1: 1 derece, 1-0: 1 derece → 4 * bir_derece
    beklenen_km = 4.0 * bir_derece
    assert math.isclose(rota_mesafe_km(duraklar, mesafe), beklenen_km, rel_tol=1e-9)

    kisa_km = 2.0 * bir_derece + 1.0 * bir_derece + 1.0 * bir_derece
    # Kısa tur 0-A-B-0 da 4 derece eder; bu yerleşimde iki sıra eşit uzunluktadır.
    assert math.isclose(rota_mesafe_km([0, 1, 2, 0], mesafe), kisa_km, rel_tol=1e-9)

    servis = [0.0, 4.0, 6.0]
    ozet = mevcut_rota_ozeti(mevcut_sira, mesafe, sure, servis, 8.0)
    beklenen_dk = beklenen_km / 40.0 * 60.0 + 10.0
    assert math.isclose(ozet["sure_dk"], beklenen_dk, rel_tol=1e-9)
    assert math.isclose(ozet["yakit_tl"], beklenen_km * 8.0, rel_tol=1e-9)


def test_rapor_excel_ozet_sayilari_yazar() -> None:
    import pandas as pd
    from io import BytesIO

    df = pd.DataFrame(
        {
            "musteri": ["Depo", "A", "B", "C"],
            "talep": [0, 1, 1, 1],
            "mevcut_sira": MEVCUT_SIRA,
        }
    )
    sonuc = coz(ELLE_MATRIS, TALEPLER, arac_sayisi=1, kapasite=10, sure_siniri_sn=5)
    paket = karsilastir(
        MEVCUT_SIRA, ELLE_MATRIS, ELLE_SURE, SERVIS, sonuc, BIRIM_TL_KM
    )
    bayt = rapor_excel_baytlari(df, paket, sonuc)
    ozet = pd.read_excel(BytesIO(bayt), sheet_name="Ozet", engine="openpyxl")
    mesafe_satir = ozet.loc[ozet["Kalem"] == "Mesafe (km)"].iloc[0]
    assert math.isclose(float(mesafe_satir["Elle plan"]), MEVCUT_KM, rel_tol=1e-9)
    assert math.isclose(float(mesafe_satir["Yeni plan"]), OPTIMIZE_KM, rel_tol=1e-6)
    assert math.isclose(float(mesafe_satir["Fark"]), TASARRUF_KM, rel_tol=1e-6)


def test_tasarruf_optimize_daha_uzunsa_negatif() -> None:
    mevcut = {"mesafe_km": 10.0, "sure_dk": 20.0, "yakit_tl": 80.0}
    optimize = {"mesafe_km": 12.0, "sure_dk": 22.0, "yakit_tl": 96.0}
    ozet = tasarruf_ozeti(mevcut, optimize)
    assert ozet["mesafe_fark_km"] == -2.0
    assert ozet["mesafe_yuzde"] == -20.0
    assert ozet["gunluk_tasarruf_tl"] == -16.0
