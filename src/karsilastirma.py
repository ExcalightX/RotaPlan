"""Elle planlanan rota ile optimize rotayı mesafe, süre ve yakıt maliyetiyle kıyaslar."""

from __future__ import annotations

from datetime import datetime, time
from io import BytesIO
from typing import Any, Sequence

import numpy as np
import pandas as pd

# Yan menü varsayılanı örnek değerdir; gerçek piyasa fiyatı değildir.
ORNEK_YAKIT_TL_KM = 8.0
# Aylık tahmin: aynı günlük planın tekrarlandığı iş günü sayısı.
AYLIK_IS_GUNU = 22
DEPO_INDEKS = 0


class KarsilastirmaHatasi(ValueError):
    """Mevcut sıra okunamadığında kullanıcıya gösterilecek hata."""


def yakit_maliyeti_tl(mesafe_km: float, birim_tl_km: float) -> float:
    """Kilometreyi verilen birim maliyetle TL yakıt tutarına çevirir."""
    if float(birim_tl_km) < 0:
        raise ValueError("Yakıt birim maliyeti negatif olamaz.")
    if float(mesafe_km) < 0:
        raise ValueError("Mesafe negatif olamaz.")
    return float(mesafe_km) * float(birim_tl_km)


def mevcut_durak_sirasi(mevcut_sira: Sequence[Any]) -> list[int]:
    """``mevcut_sira`` değerlerinden depo-müşteri-depo ziyaret sırasını üretir.

    Depo 0 olmalıdır. Müşteriler 1'den başlayan benzersiz numaralarla sıralanır.
    Dönen liste veri çerçevesi satır indeksleridir.
    """
    if len(mevcut_sira) < 2:
        raise KarsilastirmaHatasi(
            "Karşılaştırma için en az bir depo ve bir müşteri gerekir."
        )

    siralar: list[int] = []
    for indeks, deger in enumerate(mevcut_sira):
        sira = _tam_sayi(deger)
        if sira is None:
            satir = indeks + 2
            raise KarsilastirmaHatasi(
                f"{satir}. satırda mevcut sıra tam sayı değil. "
                "Lütfen depo için 0, müşteriler için 1, 2, 3... yazın."
            )
        siralar.append(sira)

    if siralar[DEPO_INDEKS] != 0:
        raise KarsilastirmaHatasi(
            "İlk satır depo olmalıdır ve mevcut sırası 0 olmalıdır. "
            "Lütfen örnek dosyadaki sırayı kullanın."
        )

    musteri_siralari = siralar[1:]
    beklenen = list(range(1, len(siralar)))
    if sorted(musteri_siralari) != beklenen:
        raise KarsilastirmaHatasi(
            "Mevcut sıra sütunu eksik veya tekrarlı. "
            "Müşteriler 1'den başlayarak her numarayı bir kez kullanmalıdır."
        )

    ziyaret = sorted(
        ((siralar[i], i) for i in range(1, len(siralar))),
        key=lambda cift: cift[0],
    )
    return [DEPO_INDEKS] + [indeks for _, indeks in ziyaret] + [DEPO_INDEKS]


def rota_mesafe_km(duraklar: Sequence[int], mesafe_matrisi: Any) -> float:
    """Verilen durak sırasının toplam yol mesafesini kilometre olarak döner."""
    mesafe = np.asarray(mesafe_matrisi, dtype=float)
    _matris_ve_sira_dogrula(duraklar, mesafe)
    toplam = 0.0
    for i in range(len(duraklar) - 1):
        toplam += float(mesafe[int(duraklar[i]), int(duraklar[i + 1])])
    return toplam


def rota_sure_dk(
    duraklar: Sequence[int],
    sure_matrisi: Any,
    servis_sureleri: Sequence[float],
    pencere_baslangic: Sequence[Any] | None = None,
    pencere_bitis: Sequence[Any] | None = None,
    calisma_baslangic: Any | None = None,
) -> float:
    """Durak sırasının süresini dakika olarak döner.

    Yol süresi ve müşteri servis süreleri toplanır. Zaman pencereleri
    verilmişse erken varışta beklenen süre de eklenir.
    """
    sure = np.asarray(sure_matrisi, dtype=float)
    _matris_ve_sira_dogrula(duraklar, sure)
    if len(servis_sureleri) != sure.shape[0]:
        raise ValueError("Servis süresi sayısı durak sayısıyla aynı olmalıdır.")

    zaman_aktif = pencere_baslangic is not None and pencere_bitis is not None
    if zaman_aktif:
        if len(pencere_baslangic) != sure.shape[0] or len(pencere_bitis) != sure.shape[0]:
            raise ValueError("Pencere sayısı durak sayısıyla aynı olmalıdır.")
        if calisma_baslangic is None:
            saat = _dakikaya(pencere_baslangic[DEPO_INDEKS])
        else:
            saat = _dakikaya(calisma_baslangic)
        baslangic = saat
        for i in range(len(duraklar) - 1):
            kaynak = int(duraklar[i])
            hedef = int(duraklar[i + 1])
            saat += float(sure[kaynak, hedef])
            if hedef == DEPO_INDEKS:
                continue
            pencere_bas = _dakikaya(pencere_baslangic[hedef])
            if saat < pencere_bas:
                saat = float(pencere_bas)
            saat += float(servis_sureleri[hedef])
        return float(saat - baslangic)

    toplam = 0.0
    for i in range(len(duraklar) - 1):
        kaynak = int(duraklar[i])
        hedef = int(duraklar[i + 1])
        toplam += float(sure[kaynak, hedef])
        if hedef != DEPO_INDEKS:
            toplam += float(servis_sureleri[hedef])
    return toplam


def mevcut_rota_ozeti(
    mevcut_sira: Sequence[Any],
    mesafe_matrisi: Any,
    sure_matrisi: Any,
    servis_sureleri: Sequence[float],
    birim_tl_km: float,
    pencere_baslangic: Sequence[Any] | None = None,
    pencere_bitis: Sequence[Any] | None = None,
    calisma_baslangic: Any | None = None,
) -> dict[str, Any]:
    """Elle planlanan rotanın mesafe, süre ve yakıt maliyetini hesaplar."""
    duraklar = mevcut_durak_sirasi(mevcut_sira)
    mesafe_km = rota_mesafe_km(duraklar, mesafe_matrisi)
    sure_dk = rota_sure_dk(
        duraklar,
        sure_matrisi,
        servis_sureleri,
        pencere_baslangic=pencere_baslangic,
        pencere_bitis=pencere_bitis,
        calisma_baslangic=calisma_baslangic,
    )
    return {
        "duraklar": duraklar,
        "mesafe_km": mesafe_km,
        "sure_dk": sure_dk,
        "yakit_tl": yakit_maliyeti_tl(mesafe_km, birim_tl_km),
        "birim_tl_km": float(birim_tl_km),
    }


def optimize_rota_ozeti(
    sonuc: dict[str, Any],
    sure_matrisi: Any,
    servis_sureleri: Sequence[float],
    birim_tl_km: float,
) -> dict[str, Any]:
    """Çözücü sonucundan toplam mesafe, süre ve yakıt maliyetini çıkarır."""
    mesafe_km = float(sonuc["toplam_mesafe"])
    sure_dk = 0.0
    kullanilan = 0
    for arac in sonuc["araclar"]:
        duraklar = [int(d) for d in arac["duraklar"]]
        if not any(dugum != DEPO_INDEKS for dugum in duraklar):
            continue
        kullanilan += 1
        if arac.get("varis_dakika"):
            varis = arac["varis_dakika"]
            sure_dk += float(varis[-1] - varis[0])
        else:
            sure_dk += rota_sure_dk(duraklar, sure_matrisi, servis_sureleri)
    return {
        "mesafe_km": mesafe_km,
        "sure_dk": sure_dk,
        "yakit_tl": yakit_maliyeti_tl(mesafe_km, birim_tl_km),
        "birim_tl_km": float(birim_tl_km),
        "arac_sayisi": kullanilan,
    }


def tasarruf_ozeti(
    mevcut: dict[str, Any],
    optimize: dict[str, Any],
    aylik_is_gunu: int = AYLIK_IS_GUNU,
) -> dict[str, Any]:
    """Mesafe, süre ve yakıt farkını yüzde, TL ve aylık tahmin olarak döner."""
    if int(aylik_is_gunu) <= 0:
        raise ValueError("Aylık iş günü 0'dan büyük olmalıdır.")

    mevcut_km = float(mevcut["mesafe_km"])
    optimize_km = float(optimize["mesafe_km"])
    mevcut_dk = float(mevcut["sure_dk"])
    optimize_dk = float(optimize["sure_dk"])
    mevcut_tl = float(mevcut["yakit_tl"])
    optimize_tl = float(optimize["yakit_tl"])

    mesafe_fark = mevcut_km - optimize_km
    sure_fark = mevcut_dk - optimize_dk
    tl_fark = mevcut_tl - optimize_tl
    if mevcut_km > 0:
        yuzde = mesafe_fark / mevcut_km * 100.0
    else:
        yuzde = 0.0

    return {
        "mesafe_fark_km": mesafe_fark,
        "sure_fark_dk": sure_fark,
        "yakit_fark_tl": tl_fark,
        "mesafe_yuzde": yuzde,
        "gunluk_tasarruf_tl": tl_fark,
        "aylik_tasarruf_tl": tl_fark * int(aylik_is_gunu),
        "aylik_is_gunu": int(aylik_is_gunu),
    }


def karsilastir(
    mevcut_sira: Sequence[Any],
    mesafe_matrisi: Any,
    sure_matrisi: Any,
    servis_sureleri: Sequence[float],
    optimize_sonuc: dict[str, Any],
    birim_tl_km: float,
    pencere_baslangic: Sequence[Any] | None = None,
    pencere_bitis: Sequence[Any] | None = None,
    calisma_baslangic: Any | None = None,
    aylik_is_gunu: int = AYLIK_IS_GUNU,
) -> dict[str, Any]:
    """Mevcut rota ile optimize rotayı tek pakette karşılaştırır."""
    mevcut = mevcut_rota_ozeti(
        mevcut_sira,
        mesafe_matrisi,
        sure_matrisi,
        servis_sureleri,
        birim_tl_km,
        pencere_baslangic=pencere_baslangic,
        pencere_bitis=pencere_bitis,
        calisma_baslangic=calisma_baslangic,
    )
    optimize = optimize_rota_ozeti(
        optimize_sonuc, sure_matrisi, servis_sureleri, birim_tl_km
    )
    tasarruf = tasarruf_ozeti(mevcut, optimize, aylik_is_gunu=aylik_is_gunu)
    return {"mevcut": mevcut, "optimize": optimize, "tasarruf": tasarruf}


def rapor_excel_baytlari(
    df: pd.DataFrame,
    paket: dict[str, Any],
    optimize_sonuc: dict[str, Any],
) -> bytes:
    """Karşılaştırma özetini ve her iki rota listesini Excel olarak üretir."""
    mevcut = paket["mevcut"]
    optimize = paket["optimize"]
    tasarruf = paket["tasarruf"]

    ozet = pd.DataFrame(
        [
            {
                "Kalem": "Mesafe (km)",
                "Elle plan": round(float(mevcut["mesafe_km"]), 3),
                "Yeni plan": round(float(optimize["mesafe_km"]), 3),
                "Fark": round(float(tasarruf["mesafe_fark_km"]), 3),
            },
            {
                "Kalem": "Süre (dk)",
                "Elle plan": round(float(mevcut["sure_dk"]), 1),
                "Yeni plan": round(float(optimize["sure_dk"]), 1),
                "Fark": round(float(tasarruf["sure_fark_dk"]), 1),
            },
            {
                "Kalem": "Yakıt (TL)",
                "Elle plan": round(float(mevcut["yakit_tl"]), 2),
                "Yeni plan": round(float(optimize["yakit_tl"]), 2),
                "Fark": round(float(tasarruf["yakit_fark_tl"]), 2),
            },
            {
                "Kalem": "Mesafe tasarrufu (%)",
                "Elle plan": "",
                "Yeni plan": "",
                "Fark": round(float(tasarruf["mesafe_yuzde"]), 2),
            },
            {
                "Kalem": "Günlük yakıt tasarrufu (TL)",
                "Elle plan": "",
                "Yeni plan": "",
                "Fark": round(float(tasarruf["gunluk_tasarruf_tl"]), 2),
            },
            {
                "Kalem": f"Aylık tahmini kazanç (TL, {int(tasarruf['aylik_is_gunu'])} iş günü)",
                "Elle plan": "",
                "Yeni plan": "",
                "Fark": round(float(tasarruf["aylik_tasarruf_tl"]), 2),
            },
            {
                "Kalem": "Yakıt birim maliyeti (TL/km)",
                "Elle plan": round(float(mevcut["birim_tl_km"]), 2),
                "Yeni plan": round(float(optimize["birim_tl_km"]), 2),
                "Fark": "",
            },
        ]
    )

    mevcut_satirlar: list[dict[str, Any]] = []
    musteri_sira = 0
    for dugum in mevcut["duraklar"]:
        dugum = int(dugum)
        kayit = df.iloc[dugum]
        if dugum == DEPO_INDEKS:
            sira_yazi = 0
            tur = "Depo"
        else:
            musteri_sira += 1
            sira_yazi = musteri_sira
            tur = "Müşteri"
        mevcut_satirlar.append(
            {
                "Sıra": sira_yazi,
                "Tür": tur,
                "Müşteri": str(kayit["musteri"]),
                "Mevcut sıra": int(kayit["mevcut_sira"]),
                "Talep": float(kayit["talep"]),
            }
        )

    optimize_satirlar: list[dict[str, Any]] = []
    for arac in optimize_sonuc["araclar"]:
        duraklar = [int(d) for d in arac["duraklar"]]
        if not any(dugum != DEPO_INDEKS for dugum in duraklar):
            continue
        musteri_sira = 0
        varisler = arac.get("varis_saatleri") or []
        for indeks, dugum in enumerate(duraklar):
            kayit = df.iloc[dugum]
            if dugum == DEPO_INDEKS:
                sira_yazi = 0
                tur = "Depo"
            else:
                musteri_sira += 1
                sira_yazi = musteri_sira
                tur = "Müşteri"
            optimize_satirlar.append(
                {
                    "Araç": int(arac["arac_no"]),
                    "Sıra": sira_yazi,
                    "Tür": tur,
                    "Müşteri": str(kayit["musteri"]),
                    "Varış": varisler[indeks] if indeks < len(varisler) else "",
                    "Talep": float(kayit["talep"]),
                }
            )

    tampon = BytesIO()
    with pd.ExcelWriter(tampon, engine="openpyxl") as yazici:
        ozet.to_excel(yazici, sheet_name="Ozet", index=False)
        pd.DataFrame(mevcut_satirlar).to_excel(
            yazici, sheet_name="Elle plan", index=False
        )
        pd.DataFrame(optimize_satirlar).to_excel(
            yazici, sheet_name="Yeni plan", index=False
        )
    return tampon.getvalue()


def _tam_sayi(deger: Any) -> int | None:
    if isinstance(deger, bool) or deger is None:
        return None
    try:
        if pd.isna(deger):
            return None
    except (TypeError, ValueError):
        pass
    try:
        sayi = float(deger)
    except (TypeError, ValueError):
        return None
    if not np.isfinite(sayi) or sayi != int(sayi):
        return None
    return int(sayi)


def _dakikaya(deger: Any) -> int:
    if isinstance(deger, (int, np.integer)):
        dakika = int(deger)
    elif isinstance(deger, float) and deger == int(deger):
        dakika = int(deger)
    elif isinstance(deger, time):
        dakika = deger.hour * 60 + deger.minute
    elif isinstance(deger, datetime):
        dakika = deger.hour * 60 + deger.minute
    elif isinstance(deger, pd.Timestamp):
        dakika = int(deger.hour) * 60 + int(deger.minute)
    else:
        metin = str(deger).strip()
        parsed = None
        for bicim in ("%H:%M", "%H:%M:%S"):
            try:
                parsed = datetime.strptime(metin, bicim)
                break
            except ValueError:
                continue
        if parsed is None:
            try:
                dakika = int(float(metin))
            except (TypeError, ValueError):
                raise ValueError(
                    "Saat anlaşılamadı. Lütfen SS:DD biçiminde yazın (örnek: 08:00)."
                ) from None
        else:
            dakika = parsed.hour * 60 + parsed.minute
    if dakika < 0 or dakika > 24 * 60:
        raise ValueError("Saat 00:00 ile 24:00 arasında olmalıdır.")
    return dakika


def _matris_ve_sira_dogrula(duraklar: Sequence[int], matris: np.ndarray) -> None:
    if matris.ndim != 2 or matris.shape[0] != matris.shape[1]:
        raise ValueError("Mesafe veya süre matrisi kare olmalıdır.")
    if len(duraklar) < 2:
        raise ValueError("Rota için en az iki durak gerekir.")
    n = int(matris.shape[0])
    for dugum in duraklar:
        if int(dugum) < 0 or int(dugum) >= n:
            raise ValueError("Rota sırası matris boyutunun dışına çıkıyor.")
