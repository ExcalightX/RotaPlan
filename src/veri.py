"""Sipariş Excel dosyasını okur ve kullanıcıya anlaşılır Türkçe hatalar üretir."""

from __future__ import annotations

from datetime import datetime, time
from pathlib import Path
from typing import Any, BinaryIO, Union

import pandas as pd

DosyaGirdi = Union[str, Path, BinaryIO]

ZORUNLU_SUTUNLAR = (
    "musteri",
    "enlem",
    "boylam",
    "talep",
    "pencere_baslangic",
    "pencere_bitis",
    "servis_dk",
    "mevcut_sira",
)
MAX_BOYUT_BYTE = 5 * 1024 * 1024
MAX_SATIR = 200
ENLEM_MIN, ENLEM_MAX = -90.0, 90.0
BOYLAM_MIN, BOYLAM_MAX = -180.0, 180.0


class VeriHatasi(ValueError):
    """Yüklenen dosyadaki, kullanıcıya gösterilecek doğrulama hatası."""


def oku_siparisler(dosya: DosyaGirdi) -> pd.DataFrame:
    """Sipariş Excel'ini okur, doğrular ve veri çerçevesi döner.

    ``dosya`` dosya yolu veya açık dosya nesnesi olabilir.
    """
    _uzantiyi_dogrula(dosya)
    _boyutu_dogrula(dosya)

    try:
        ham = pd.read_excel(dosya, engine="openpyxl")
    except VeriHatasi:
        raise
    except Exception:
        raise VeriHatasi(
            "Excel dosyası okunamadı. Lütfen dosyanın bozulmadığından "
            "ve .xlsx formatında olduğundan emin olun."
        ) from None

    if ham.empty:
        raise VeriHatasi(
            "Dosyada durak satırı yok. Lütfen en az bir depo veya müşteri satırı ekleyin."
        )

    if len(ham) > MAX_SATIR:
        raise VeriHatasi(
            f"Dosyada {len(ham)} satır var; en fazla {MAX_SATIR} durak yüklenebilir. "
            "Lütfen dosyayı kısaltın."
        )

    _sutunlari_dogrula(ham)

    df = ham.loc[:, list(ZORUNLU_SUTUNLAR)].copy()
    _satirlari_dogrula(df)
    return df.reset_index(drop=True)


def _ad(dosya: DosyaGirdi) -> str:
    if isinstance(dosya, (str, Path)):
        return str(dosya)
    return str(getattr(dosya, "name", "") or "")


def _uzantiyi_dogrula(dosya: DosyaGirdi) -> None:
    ad = _ad(dosya).strip()
    if not ad.lower().endswith(".xlsx"):
        raise VeriHatasi(
            "Yalnızca Excel dosyası (.xlsx) yükleyebilirsiniz. "
            "Lütfen dosya uzantısını kontrol edin."
        )


def _boyutu_dogrula(dosya: DosyaGirdi) -> None:
    boyut = _dosya_boyutu(dosya)
    if boyut is None:
        return
    if boyut > MAX_BOYUT_BYTE:
        raise VeriHatasi(
            "Dosya 5 MB sınırını aşıyor. Lütfen daha küçük bir dosya yükleyin."
        )


def _dosya_boyutu(dosya: DosyaGirdi) -> int | None:
    if isinstance(dosya, (str, Path)):
        yol = Path(dosya)
        if not yol.is_file():
            raise VeriHatasi(
                "Dosya bulunamadı. Lütfen geçerli bir Excel dosyası seçin."
            )
        return yol.stat().st_size
    boyut = getattr(dosya, "size", None)
    if isinstance(boyut, int):
        return boyut
    if hasattr(dosya, "seek") and hasattr(dosya, "tell"):
        konum = dosya.tell()
        dosya.seek(0, 2)
        boyut = dosya.tell()
        dosya.seek(konum)
        return int(boyut)
    return None


def _sutunlari_dogrula(df: pd.DataFrame) -> None:
    mevcut = {str(c).strip() for c in df.columns}
    eksik = [s for s in ZORUNLU_SUTUNLAR if s not in mevcut]
    if eksik:
        liste = ", ".join(eksik)
        raise VeriHatasi(
            f"Dosyada şu sütunlar eksik: {liste}. "
            "Lütfen örnek dosyadaki başlıkları aynen kullanın."
        )


def _excel_satir(indeks: int) -> int:
    """Başlık 1. satır; ilk veri satırı 2."""
    return int(indeks) + 2


def _bos_mu(deger: Any) -> bool:
    if deger is None or pd.isna(deger):
        return True
    if isinstance(deger, str) and deger.strip() == "":
        return True
    return False


def _sayi(deger: Any) -> float | None:
    if isinstance(deger, bool):
        return None
    try:
        return float(deger)
    except (TypeError, ValueError):
        return None


def _dakikaya(deger: Any) -> int | None:
    if _bos_mu(deger):
        return None
    if isinstance(deger, time):
        return deger.hour * 60 + deger.minute
    if isinstance(deger, datetime):
        return deger.hour * 60 + deger.minute
    if isinstance(deger, pd.Timestamp):
        return deger.hour * 60 + deger.minute
    metin = str(deger).strip()
    for bicim in ("%H:%M", "%H:%M:%S"):
        try:
            parsed = datetime.strptime(metin, bicim)
            return parsed.hour * 60 + parsed.minute
        except ValueError:
            continue
    return None


def _satirlari_dogrula(df: pd.DataFrame) -> None:
    for indeks, satir in df.iterrows():
        excel_satir = _excel_satir(int(indeks))
        _bos_alanlari_dogrula(satir, excel_satir)
        _talep_dogrula(satir["talep"], excel_satir)
        _koordinat_dogrula(satir["enlem"], satir["boylam"], excel_satir)
        _pencere_dogrula(
            satir["pencere_baslangic"], satir["pencere_bitis"], excel_satir
        )
        _servis_dogrula(satir["servis_dk"], excel_satir)


def _bos_alanlari_dogrula(satir: pd.Series, excel_satir: int) -> None:
    etiket = {
        "musteri": "müşteri adı",
        "enlem": "enlem",
        "boylam": "boylam",
        "talep": "talep",
        "pencere_baslangic": "pencere başlangıç saati",
        "pencere_bitis": "pencere bitiş saati",
        "servis_dk": "servis süresi",
        "mevcut_sira": "mevcut sıra",
    }
    for sutun in ZORUNLU_SUTUNLAR:
        if _bos_mu(satir[sutun]):
            raise VeriHatasi(
                f"{excel_satir}. satırda {etiket[sutun]} boş. "
                "Lütfen bu hücreyi doldurun."
            )


def _talep_dogrula(deger: Any, excel_satir: int) -> None:
    sayi = _sayi(deger)
    if sayi is None:
        raise VeriHatasi(
            f"{excel_satir}. satırda talep sayı değil. "
            "Lütfen 0 veya daha büyük bir sayı girin."
        )
    if sayi < 0:
        raise VeriHatasi(
            f"{excel_satir}. satırda talep negatif. "
            "Lütfen 0 veya daha büyük bir sayı girin."
        )


def _koordinat_dogrula(enlem: Any, boylam: Any, excel_satir: int) -> None:
    enlem_s = _sayi(enlem)
    boylam_s = _sayi(boylam)
    if enlem_s is None or not (ENLEM_MIN <= enlem_s <= ENLEM_MAX):
        raise VeriHatasi(
            f"{excel_satir}. satırda enlem geçersiz. "
            f"Enlem {ENLEM_MIN:g} ile {ENLEM_MAX:g} arasında olmalıdır."
        )
    if boylam_s is None or not (BOYLAM_MIN <= boylam_s <= BOYLAM_MAX):
        raise VeriHatasi(
            f"{excel_satir}. satırda boylam geçersiz. "
            f"Boylam {BOYLAM_MIN:g} ile {BOYLAM_MAX:g} arasında olmalıdır."
        )


def _pencere_dogrula(baslangic: Any, bitis: Any, excel_satir: int) -> None:
    bas_dk = _dakikaya(baslangic)
    bit_dk = _dakikaya(bitis)
    if bas_dk is None:
        raise VeriHatasi(
            f"{excel_satir}. satırda pencere başlangıç saati anlaşılamadı. "
            "Lütfen SS:DD biçiminde yazın (örnek: 08:00)."
        )
    if bit_dk is None:
        raise VeriHatasi(
            f"{excel_satir}. satırda pencere bitiş saati anlaşılamadı. "
            "Lütfen SS:DD biçiminde yazın (örnek: 18:00)."
        )
    if not (bas_dk < bit_dk):
        raise VeriHatasi(
            f"{excel_satir}. satırda pencere başlangıcı bitişten önce değil. "
            "Lütfen başlangıç saatinin bitişten küçük olduğundan emin olun."
        )


def _servis_dogrula(deger: Any, excel_satir: int) -> None:
    sayi = _sayi(deger)
    if sayi is None or sayi < 0:
        raise VeriHatasi(
            f"{excel_satir}. satırda servis süresi geçersiz. "
            "Lütfen 0 veya daha büyük bir dakika girin."
        )
