"""Mesafe ve süre matrisi testleri."""

import math

import numpy as np

from src.mesafe import (
    DUNYA_YARI_CAP_KM,
    VARSAYILAN_HIZ_KM_SA,
    YOL_KATSAYISI,
    mesafe_ve_sure_matrisi,
    yol_mesafesi_km,
)

# Ekvatorda 1 boylam derecesi: Dünya çevresinin 360'ta 1'i
EKVATOR_1_DERECE_KM = DUNYA_YARI_CAP_KM * math.pi / 180.0


def test_bilinen_iki_nokta() -> None:
    yol_km = yol_mesafesi_km(0.0, 0.0, 0.0, 1.0)
    beklenen = EKVATOR_1_DERECE_KM * YOL_KATSAYISI
    assert math.isclose(yol_km, beklenen, rel_tol=1e-9)

    mesafe, sure = mesafe_ve_sure_matrisi([0.0, 0.0], [0.0, 1.0])
    assert math.isclose(float(mesafe[0, 1]), beklenen, rel_tol=1e-9)
    beklenen_dk = beklenen / VARSAYILAN_HIZ_KM_SA * 60.0
    assert math.isclose(float(sure[0, 1]), beklenen_dk, rel_tol=1e-9)


def test_matris_simetrik() -> None:
    enlemler = [41.015, 41.042, 40.990]
    boylamlar = [28.980, 29.008, 29.030]
    mesafe, sure = mesafe_ve_sure_matrisi(enlemler, boylamlar)
    assert np.allclose(mesafe, mesafe.T)
    assert np.allclose(sure, sure.T)


def test_kosegen_sifir() -> None:
    enlemler = [41.015, 41.042, 40.990]
    boylamlar = [28.980, 29.008, 29.030]
    mesafe, sure = mesafe_ve_sure_matrisi(enlemler, boylamlar)
    assert np.allclose(np.diag(mesafe), 0.0)
    assert np.allclose(np.diag(sure), 0.0)
