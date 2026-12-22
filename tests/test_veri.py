"""Excel okuma ve doğrulama testleri."""

from pathlib import Path

import pandas as pd
import pytest

from src.veri import VeriHatasi, oku_siparisler

KOK = Path(__file__).resolve().parents[1]
ORNEK = KOK / "data" / "ornek_siparisler.xlsx"


def _ornek_kopyasi() -> pd.DataFrame:
    return pd.read_excel(ORNEK, engine="openpyxl")


def _yaz(df: pd.DataFrame, yol: Path) -> Path:
    df.to_excel(yol, index=False)
    return yol


def test_gecerli_ornek_dosya_okunur() -> None:
    df = oku_siparisler(ORNEK)
    assert len(df) == 26
    assert list(df.columns) == [
        "musteri",
        "enlem",
        "boylam",
        "talep",
        "pencere_baslangic",
        "pencere_bitis",
        "servis_dk",
        "mevcut_sira",
    ]
    assert df["talep"].min() >= 0


def test_eksik_sutun_hata_verir(tmp_path: Path) -> None:
    df = _ornek_kopyasi().drop(columns=["talep"])
    yol = _yaz(df, tmp_path / "eksik_sutun.xlsx")
    with pytest.raises(VeriHatasi, match="sütunlar eksik: talep"):
        oku_siparisler(yol)


def test_negatif_talep_satir_numarasi_soyler(tmp_path: Path) -> None:
    df = _ornek_kopyasi()
    # İlk veri satırı Excel'de 2. satır (başlık 1)
    df.loc[0, "talep"] = -5
    yol = _yaz(df, tmp_path / "negatif_talep.xlsx")
    with pytest.raises(VeriHatasi, match=r"2\. satırda talep negatif"):
        oku_siparisler(yol)
