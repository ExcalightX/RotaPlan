"""Uç durumlar: uygulama çökmeden Türkçe ve açıklayıcı mesaj vermeli."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path

import pandas as pd
import pytest

from app import _depo_kontrol
from src.cozucu import CozumHatasi, coz
from src.mesafe import mesafe_ve_sure_matrisi
from src.veri import VeriHatasi, oku_siparisler

SUTUNLAR = [
    "musteri",
    "enlem",
    "boylam",
    "talep",
    "pencere_baslangic",
    "pencere_bitis",
    "servis_dk",
    "mevcut_sira",
]
DEPO = {
    "musteri": "Merkez Depo",
    "enlem": 41.6344,
    "boylam": 32.3375,
    "talep": 0,
    "pencere_baslangic": "07:00",
    "pencere_bitis": "18:00",
    "servis_dk": 0,
    "mevcut_sira": 0,
}


def _yaz(df: pd.DataFrame, yol: Path) -> Path:
    df.to_excel(yol, index=False)
    return yol


def _coz_df(df: pd.DataFrame, arac_sayisi: int, kapasite: float, sure_siniri_sn: float = 5):
    mesafe, sure = mesafe_ve_sure_matrisi(df["enlem"].tolist(), df["boylam"].tolist())
    return coz(
        mesafe,
        df["talep"].tolist(),
        arac_sayisi=arac_sayisi,
        kapasite=kapasite,
        sure_siniri_sn=sure_siniri_sn,
        sure_matrisi=sure,
        pencere_baslangic=df["pencere_baslangic"].tolist(),
        pencere_bitis=df["pencere_bitis"].tolist(),
        servis_sureleri=df["servis_dk"].tolist(),
        calisma_baslangic="08:00",
    )


def _musteriler(sonuc: dict) -> list[int]:
    atanan: list[int] = []
    for arac in sonuc["araclar"]:
        atanan.extend(d for d in arac["duraklar"] if d != 0)
    return atanan


def _turkce_aciklayici(mesaj: str) -> None:
    assert mesaj.strip()
    assert any(harf in mesaj for harf in "çğıöşüÇĞİÖŞÜ")
    assert "Traceback" not in mesaj
    assert "Error" not in mesaj


def test_tek_durak_turkce_mesaj_verir(tmp_path: Path) -> None:
    yol = _yaz(pd.DataFrame([DEPO]), tmp_path / "tek_durak.xlsx")
    df = oku_siparisler(yol)
    assert len(df) == 1

    mesaj = _depo_kontrol(df)
    assert mesaj is not None
    _turkce_aciklayici(mesaj)
    assert "depo" in mesaj.lower()
    assert "müşteri" in mesaj.lower()

    mesafe, sure = mesafe_ve_sure_matrisi(df["enlem"].tolist(), df["boylam"].tolist())
    with pytest.raises(ValueError, match="depo ve bir müşteri") as yakalanan:
        coz(
            mesafe,
            df["talep"].tolist(),
            arac_sayisi=1,
            kapasite=100,
            sure_matrisi=sure,
            pencere_baslangic=df["pencere_baslangic"].tolist(),
            pencere_bitis=df["pencere_bitis"].tolist(),
            servis_sureleri=df["servis_dk"].tolist(),
            calisma_baslangic="08:00",
        )
    _turkce_aciklayici(str(yakalanan.value))


def test_yuz_durak_cokmeden_cozulur(tmp_path: Path) -> None:
    satirlar = [DEPO]
    for i in range(1, 100):
        satirlar.append(
            {
                "musteri": f"Müşteri {i}",
                "enlem": 41.60 + (i % 20) * 0.004,
                "boylam": 32.30 + (i // 20) * 0.008,
                "talep": 4,
                "pencere_baslangic": "08:00",
                "pencere_bitis": "18:00",
                "servis_dk": 5,
                "mevcut_sira": i,
            }
        )
    yol = _yaz(pd.DataFrame(satirlar), tmp_path / "yuz_durak.xlsx")
    df = oku_siparisler(yol)
    assert len(df) == 100

    sonuc = _coz_df(df, arac_sayisi=6, kapasite=100, sure_siniri_sn=10)
    assert sorted(_musteriler(sonuc)) == list(range(1, 100))
    for arac in sonuc["araclar"]:
        assert arac["yuk"] <= 100
        assert arac["duraklar"][0] == 0
        assert arac["duraklar"][-1] == 0
    assert sonuc["toplam_mesafe"] > 0


def test_ayni_koordinatli_noktalar_cozulur(tmp_path: Path) -> None:
    satirlar = [
        DEPO,
        {
            "musteri": "Aynı Nokta A",
            "enlem": 41.6281,
            "boylam": 32.3184,
            "talep": 10,
            "pencere_baslangic": "08:00",
            "pencere_bitis": "17:00",
            "servis_dk": 5,
            "mevcut_sira": 1,
        },
        {
            "musteri": "Aynı Nokta B",
            "enlem": 41.6281,
            "boylam": 32.3184,
            "talep": 10,
            "pencere_baslangic": "08:00",
            "pencere_bitis": "17:00",
            "servis_dk": 5,
            "mevcut_sira": 2,
        },
        {
            "musteri": "Aynı Nokta C",
            "enlem": 41.6281,
            "boylam": 32.3184,
            "talep": 10,
            "pencere_baslangic": "08:00",
            "pencere_bitis": "17:00",
            "servis_dk": 5,
            "mevcut_sira": 3,
        },
    ]
    yol = _yaz(pd.DataFrame(satirlar), tmp_path / "ayni_koordinat.xlsx")
    df = oku_siparisler(yol)
    mesafe, _sure = mesafe_ve_sure_matrisi(df["enlem"].tolist(), df["boylam"].tolist())
    assert float(mesafe[1, 2]) == 0.0
    assert float(mesafe[2, 3]) == 0.0

    sonuc = _coz_df(df, arac_sayisi=2, kapasite=100, sure_siniri_sn=5)
    assert sorted(_musteriler(sonuc)) == [1, 2, 3]
    assert sonuc["toplam_mesafe"] > 0


def test_kapasiteyi_asan_talep_turkce_mesaj_verir(tmp_path: Path) -> None:
    satirlar = [
        DEPO,
        {
            "musteri": "Büyük Sipariş",
            "enlem": 41.6281,
            "boylam": 32.3184,
            "talep": 150,
            "pencere_baslangic": "08:00",
            "pencere_bitis": "17:00",
            "servis_dk": 8,
            "mevcut_sira": 1,
        },
    ]
    yol = _yaz(pd.DataFrame(satirlar), tmp_path / "asan_talep.xlsx")
    df = oku_siparisler(yol)
    with pytest.raises(CozumHatasi, match="kapasitesini aşıyor") as yakalanan:
        _coz_df(df, arac_sayisi=3, kapasite=100)
    mesaj = str(yakalanan.value)
    _turkce_aciklayici(mesaj)
    assert "Kapasiteyi artırın" in mesaj


def test_bos_dosya_turkce_mesaj_verir(tmp_path: Path) -> None:
    yol = _yaz(pd.DataFrame(columns=SUTUNLAR), tmp_path / "bos.xlsx")
    with pytest.raises(VeriHatasi, match="durak satırı yok") as yakalanan:
        oku_siparisler(yol)
    mesaj = str(yakalanan.value)
    _turkce_aciklayici(mesaj)
    assert "Lütfen" in mesaj


def test_bozuk_excel_olmayan_dosya_turkce_mesaj_verir(tmp_path: Path) -> None:
    yol = tmp_path / "bozuk.xlsx"
    yol.write_text("bu bir excel dosyası değil, düz metin", encoding="utf-8")
    with pytest.raises(VeriHatasi, match="Excel dosyası okunamadı") as yakalanan:
        oku_siparisler(yol)
    mesaj = str(yakalanan.value)
    _turkce_aciklayici(mesaj)
    assert ".xlsx" in mesaj


def test_sifir_bayt_dosya_turkce_mesaj_verir(tmp_path: Path) -> None:
    yol = tmp_path / "sifir.xlsx"
    yol.write_bytes(b"")
    with pytest.raises(VeriHatasi) as yakalanan:
        oku_siparisler(yol)
    _turkce_aciklayici(str(yakalanan.value))


def test_bellekteki_bozuk_dosya_turkce_mesaj_verir() -> None:
    tampon = BytesIO(b"xlsx-degil")
    tampon.name = "yuklenen.xlsx"
    with pytest.raises(VeriHatasi, match="Excel dosyası okunamadı") as yakalanan:
        oku_siparisler(tampon)
    _turkce_aciklayici(str(yakalanan.value))
