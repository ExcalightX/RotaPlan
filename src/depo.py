"""Plan geçmişini SQLite'ta tutar. Müşteri adı ve adres kaydedilmez."""

from __future__ import annotations

import logging
import os
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

gunluk = logging.getLogger("rotaplan")

_KOK = Path(__file__).resolve().parent.parent
_VARSAYILAN_DB_ADI = "rotaplan.db"
_ENV_ANAHTAR_DB = "ROTAPLAN_DB_PATH"
_LISTE_LIMIT = 50

# Yalnızca tarih, ayarlar ve sonuç özeti. Kişisel sütun yok.
_TABLO_SQL = """
CREATE TABLE IF NOT EXISTS planlar (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tarih TEXT NOT NULL,
    arac_sayisi INTEGER NOT NULL,
    kapasite REAL NOT NULL,
    baslangic_saat TEXT NOT NULL,
    sure_siniri_sn INTEGER NOT NULL,
    yakit_tl_km REAL NOT NULL,
    durak_sayisi INTEGER NOT NULL,
    kullanilan_arac INTEGER NOT NULL,
    toplam_mesafe_km REAL NOT NULL,
    mevcut_mesafe_km REAL,
    mesafe_yuzde REAL,
    gunluk_tasarruf_tl REAL,
    aylik_tasarruf_tl REAL
)
"""

_EKLE_SQL = """
INSERT INTO planlar (
    tarih,
    arac_sayisi,
    kapasite,
    baslangic_saat,
    sure_siniri_sn,
    yakit_tl_km,
    durak_sayisi,
    kullanilan_arac,
    toplam_mesafe_km,
    mevcut_mesafe_km,
    mesafe_yuzde,
    gunluk_tasarruf_tl,
    aylik_tasarruf_tl
) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
"""

_LISTELE_SQL = """
SELECT
    id,
    tarih,
    arac_sayisi,
    kapasite,
    baslangic_saat,
    sure_siniri_sn,
    yakit_tl_km,
    durak_sayisi,
    kullanilan_arac,
    toplam_mesafe_km,
    mevcut_mesafe_km,
    mesafe_yuzde,
    gunluk_tasarruf_tl,
    aylik_tasarruf_tl
FROM planlar
ORDER BY tarih DESC, id DESC
LIMIT ?
"""

_KISISEL_ALANLAR = frozenset(
    {
        "musteri",
        "adres",
        "ad",
        "telefon",
        "enlem",
        "boylam",
        "isim",
        "unvan",
    }
)


class DepoHatasi(Exception):
    """Plan geçmişi okunamadığında veya yazılamadığında oluşur."""


def _env_dosyasini_yukle() -> None:
    """Proje kökündeki .env dosyasını okur. Mevcut ortam değişkenini ezmez."""
    yol = _KOK / ".env"
    if not yol.is_file():
        return
    try:
        metin = yol.read_text(encoding="utf-8")
    except OSError:
        gunluk.exception("Yapılandırma dosyası okunamadı")
        return
    for ham in metin.splitlines():
        satir = ham.strip()
        if not satir or satir.startswith("#"):
            continue
        if satir.lower().startswith("export "):
            satir = satir[7:].strip()
        if "=" not in satir:
            continue
        anahtar, deger = satir.split("=", 1)
        anahtar = anahtar.strip()
        if not anahtar or anahtar in os.environ:
            continue
        deger = deger.strip()
        if len(deger) >= 2 and deger[0] == deger[-1] and deger[0] in {'"', "'"}:
            deger = deger[1:-1]
        os.environ[anahtar] = deger


def veritabani_yolu(yol: str | Path | None = None) -> Path:
    """Veritabanı yolunu argüman, ortam değişkeni veya varsayılandan seçer."""
    if yol is not None:
        secilen = Path(yol)
        if not secilen.is_absolute():
            secilen = _KOK / secilen
        return secilen

    _env_dosyasini_yukle()
    ham = os.environ.get(_ENV_ANAHTAR_DB, "").strip()
    if ham:
        secilen = Path(ham)
        if not secilen.is_absolute():
            secilen = _KOK / secilen
        return secilen
    return _KOK / _VARSAYILAN_DB_ADI


def _baglan(yol: Path) -> sqlite3.Connection:
    yol.parent.mkdir(parents=True, exist_ok=True)
    baglanti = sqlite3.connect(str(yol), timeout=10)
    baglanti.row_factory = sqlite3.Row
    baglanti.execute("PRAGMA foreign_keys = ON")
    return baglanti


def hazirla(yol: str | Path | None = None) -> Path:
    """Veritabanı yoksa oluşturur ve tabloyu hazırlar."""
    db_yolu = veritabani_yolu(yol)
    try:
        with _baglan(db_yolu) as baglanti:
            baglanti.execute(_TABLO_SQL)
            baglanti.commit()
    except sqlite3.Error as hata:
        gunluk.exception("Veritabanı hazırlanamadı")
        raise DepoHatasi(
            "Plan geçmişi hazırlanamadı. Sayfayı yenileyip tekrar deneyin."
        ) from hata
    return db_yolu


def _sayi(deger: Any, alan: str) -> float:
    try:
        return float(deger)
    except (TypeError, ValueError) as hata:
        raise DepoHatasi(f"{alan} sayı olmalıdır.") from hata


def _tam_sayi(deger: Any, alan: str) -> int:
    sayi = _sayi(deger, alan)
    if sayi != int(sayi):
        raise DepoHatasi(f"{alan} tam sayı olmalıdır.")
    return int(sayi)


def _istege_bagli_sayi(deger: Any) -> float | None:
    if deger is None or deger == "":
        return None
    return float(deger)


def _kisisel_alan_var_mi(kayit: dict[str, Any]) -> bool:
    return any(str(anahtar).strip().lower() in _KISISEL_ALANLAR for anahtar in kayit)


def plan_kaydet(
    ayarlar: dict[str, Any],
    ozet: dict[str, Any],
    yol: str | Path | None = None,
    tarih: datetime | None = None,
) -> int:
    """Tarih, ayarlar ve sonuç özetini kaydeder. Müşteri adı/adres yazılmaz."""
    if _kisisel_alan_var_mi(ayarlar) or _kisisel_alan_var_mi(ozet):
        raise DepoHatasi(
            "Müşteri adı veya adres kaydedilemez. Yalnızca tarih, ayarlar "
            "ve sonuç özeti tutulur."
        )

    db_yolu = hazirla(yol)
    kayit_tarihi = (tarih or datetime.now()).strftime("%Y-%m-%d %H:%M:%S")
    degerler = (
        kayit_tarihi,
        _tam_sayi(ayarlar["arac_sayisi"], "Araç sayısı"),
        _sayi(ayarlar["kapasite"], "Kapasite"),
        str(ayarlar["baslangic_saat"]).strip(),
        _tam_sayi(ayarlar["sure_siniri_sn"], "Çözüm süresi"),
        _sayi(ayarlar["yakit_tl_km"], "Yakıt birim maliyeti"),
        _tam_sayi(ozet["durak_sayisi"], "Durak sayısı"),
        _tam_sayi(ozet["kullanilan_arac"], "Kullanılan araç"),
        _sayi(ozet["toplam_mesafe_km"], "Toplam mesafe"),
        _istege_bagli_sayi(ozet.get("mevcut_mesafe_km")),
        _istege_bagli_sayi(ozet.get("mesafe_yuzde")),
        _istege_bagli_sayi(ozet.get("gunluk_tasarruf_tl")),
        _istege_bagli_sayi(ozet.get("aylik_tasarruf_tl")),
    )
    try:
        with _baglan(db_yolu) as baglanti:
            baglanti.execute(_TABLO_SQL)
            imlec = baglanti.execute(_EKLE_SQL, degerler)
            baglanti.commit()
            return int(imlec.lastrowid)
    except sqlite3.Error as hata:
        gunluk.exception("Plan kaydedilemedi")
        raise DepoHatasi(
            "Plan özeti kaydedilemedi. Hesap sonucu ekranda duruyor; "
            "sayfayı yenileyip tekrar deneyebilirsiniz."
        ) from hata


def planlari_listele(
    yol: str | Path | None = None,
    limit: int = _LISTE_LIMIT,
) -> list[dict[str, Any]]:
    """Kayıtlı plan özetlerini yeniden eskiye doğru döner. Boşsa liste boştur."""
    db_yolu = hazirla(yol)
    adet = max(1, int(limit))
    try:
        with _baglan(db_yolu) as baglanti:
            baglanti.execute(_TABLO_SQL)
            satirlar = baglanti.execute(_LISTELE_SQL, (adet,)).fetchall()
    except sqlite3.Error as hata:
        gunluk.exception("Plan geçmişi okunamadı")
        raise DepoHatasi(
            "Geçmiş planlar okunamadı. Sayfayı yenileyip tekrar deneyin."
        ) from hata
    return [dict(satir) for satir in satirlar]
