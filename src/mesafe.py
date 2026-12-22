"""Noktalar arası yol mesafesi (km) ve süre (dakika) matrisi."""

from __future__ import annotations

from functools import lru_cache
from typing import Sequence

import numpy as np

YOL_KATSAYISI = 1.3
VARSAYILAN_HIZ_KM_SA = 40.0
DUNYA_YARI_CAP_KM = 6371.0
_KOORDINAT_YUVARLAMA = 6


def haversine_km(
    enlem1: float, boylam1: float, enlem2: float, boylam2: float
) -> float:
    """İki nokta arasındaki kuş uçuşu mesafeyi kilometre olarak döner."""
    matris = _haversine_matris(
        np.array([enlem1, enlem2], dtype=float),
        np.array([boylam1, boylam2], dtype=float),
    )
    return float(matris[0, 1])


def yol_mesafesi_km(
    enlem1: float, boylam1: float, enlem2: float, boylam2: float
) -> float:
    """Haversine mesafesini yol katsayısı (1.3) ile çarpar."""
    return haversine_km(enlem1, boylam1, enlem2, boylam2) * YOL_KATSAYISI


def sure_dakika(mesafe_km: float, hiz_km_sa: float = VARSAYILAN_HIZ_KM_SA) -> float:
    """Mesafeyi verilen ortalama hıza göre dakikaya çevirir."""
    if hiz_km_sa <= 0:
        raise ValueError("Ortalama hız 0'dan büyük olmalıdır.")
    return (mesafe_km / hiz_km_sa) * 60.0


def mesafe_ve_sure_matrisi(
    enlemler: Sequence[float],
    boylamlar: Sequence[float],
    hiz_km_sa: float = VARSAYILAN_HIZ_KM_SA,
) -> tuple[np.ndarray, np.ndarray]:
    """Yol mesafesi (km) ve süre (dk) matrislerini döner.

    Aynı koordinat ve hız için sonuç önbellekten alınır.
    """
    if hiz_km_sa <= 0:
        raise ValueError("Ortalama hız 0'dan büyük olmalıdır.")
    if len(enlemler) != len(boylamlar):
        raise ValueError("Enlem ve boylam sayıları eşit olmalıdır.")

    anahtar_enlem = tuple(
        round(float(deger), _KOORDINAT_YUVARLAMA) for deger in enlemler
    )
    anahtar_boylam = tuple(
        round(float(deger), _KOORDINAT_YUVARLAMA) for deger in boylamlar
    )
    mesafe, sure = _matris_onbellekten(
        anahtar_enlem, anahtar_boylam, round(float(hiz_km_sa), 4)
    )
    return mesafe.copy(), sure.copy()


@lru_cache(maxsize=32)
def _matris_onbellekten(
    enlemler: tuple[float, ...],
    boylamlar: tuple[float, ...],
    hiz_km_sa: float,
) -> tuple[np.ndarray, np.ndarray]:
    enlem_dizi = np.asarray(enlemler, dtype=float)
    boylam_dizi = np.asarray(boylamlar, dtype=float)
    mesafe = _haversine_matris(enlem_dizi, boylam_dizi) * YOL_KATSAYISI
    np.fill_diagonal(mesafe, 0.0)
    sure = mesafe / hiz_km_sa * 60.0
    return mesafe, sure


def _haversine_matris(enlemler: np.ndarray, boylamlar: np.ndarray) -> np.ndarray:
    enlem_radyan = np.radians(enlemler)
    boylam_radyan = np.radians(boylamlar)
    d_enlem = enlem_radyan[:, None] - enlem_radyan[None, :]
    d_boylam = boylam_radyan[:, None] - boylam_radyan[None, :]
    a = (
        np.sin(d_enlem / 2.0) ** 2
        + np.cos(enlem_radyan)[:, None]
        * np.cos(enlem_radyan)[None, :]
        * np.sin(d_boylam / 2.0) ** 2
    )
    a = np.clip(a, 0.0, 1.0)
    aci = 2.0 * np.arcsin(np.sqrt(a))
    return DUNYA_YARI_CAP_KM * aci
