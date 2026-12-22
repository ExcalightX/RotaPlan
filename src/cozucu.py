"""Kapasiteli ve zaman pencereli araç rotalama: toplam mesafeyi en aza indirir."""

from __future__ import annotations

from datetime import datetime, time
from typing import Any, Sequence

import numpy as np
from ortools.constraint_solver import pywrapcp, routing_enums_pb2

VARSAYILAN_SURE_SINIRI_SN = 10
DEPO_INDEKS = 0
# OR-Tools tam sayı maliyet ister; km değerleri milimetreye yuvarlanır.
_MESAFE_OLCEK = 1_000_000
# Bir gün: 24 saat * 60 dakika. Zaman boyutu bu ufukta çalışır.
_GUN_DK = 24 * 60


class CozumHatasi(ValueError):
    """Kapasiteli veya zaman pencereli rota bulunamadığında kullanıcıya gösterilecek hata."""


def coz(
    matris: Sequence[Sequence[float]] | np.ndarray,
    talepler: Sequence[float],
    arac_sayisi: int,
    kapasite: float,
    sure_siniri_sn: float = VARSAYILAN_SURE_SINIRI_SN,
    sure_matrisi: Sequence[Sequence[float]] | np.ndarray | None = None,
    pencere_baslangic: Sequence[Any] | None = None,
    pencere_bitis: Sequence[Any] | None = None,
    servis_sureleri: Sequence[float] | None = None,
    calisma_baslangic: Any | None = None,
) -> dict[str, Any]:
    """Kapasite kısıtıyla toplam mesafeyi en aza indiren rotaları döner.

    ``matris[i][j]`` i'den j'ye mesafedir. İlk nokta (indeks 0) depodur.
    ``talepler`` depo dahil her durağın yüküdür; depo talebi 0 olmalıdır.
    Süre sınırı dolunca o ana kadarki en iyi çözüm döner.

    Zaman penceresi için ``sure_matrisi`` (dakika), ``pencere_baslangic``,
    ``pencere_bitis``, ``servis_sureleri`` ve isteğe bağlı
    ``calisma_baslangic`` verilir. Saatler dakika (gece yarısından) veya
    ``SS:DD`` olabilir. Bu alanlar yoksa yalnızca kapasite uygulanır.
    """
    mesafe = np.asarray(matris, dtype=float)
    talep_dizi = np.asarray(talepler, dtype=float)
    _girdiyi_dogrula(mesafe, talep_dizi, arac_sayisi, kapasite, sure_siniri_sn)

    zaman_aktif = _zaman_isteniyor(
        sure_matrisi, pencere_baslangic, pencere_bitis, servis_sureleri, calisma_baslangic
    )
    sure = None
    bas_dk = None
    bit_dk = None
    servis = None
    calisma_dk = None
    if zaman_aktif:
        sure, bas_dk, bit_dk, servis, calisma_dk = _zaman_girdilerini_hazirla(
            mesafe.shape[0],
            sure_matrisi,
            pencere_baslangic,
            pencere_bitis,
            servis_sureleri,
            calisma_baslangic,
        )
        _zaman_pencerelerini_on_kontrol(sure, bas_dk, bit_dk, servis, calisma_dk)

    n = int(mesafe.shape[0])
    tam_mesafe = np.rint(mesafe * _MESAFE_OLCEK).astype(np.int64)
    tam_talep = np.rint(talep_dizi).astype(np.int64)
    tam_kapasite = int(round(float(kapasite)))

    yonetici = pywrapcp.RoutingIndexManager(n, int(arac_sayisi), DEPO_INDEKS)
    model = pywrapcp.RoutingModel(yonetici)

    def mesafe_geri_cagir(kaynak_indeks: int, hedef_indeks: int) -> int:
        kaynak = yonetici.IndexToNode(kaynak_indeks)
        hedef = yonetici.IndexToNode(hedef_indeks)
        return int(tam_mesafe[kaynak, hedef])

    mesafe_cb = model.RegisterTransitCallback(mesafe_geri_cagir)
    model.SetArcCostEvaluatorOfAllVehicles(mesafe_cb)

    def talep_geri_cagir(indeks: int) -> int:
        dugum = yonetici.IndexToNode(indeks)
        return int(tam_talep[dugum])

    talep_cb = model.RegisterUnaryTransitCallback(talep_geri_cagir)
    model.AddDimensionWithVehicleCapacity(
        talep_cb,
        0,
        [tam_kapasite] * int(arac_sayisi),
        True,
        "Kapasite",
    )

    if zaman_aktif:
        assert sure is not None and bas_dk is not None and bit_dk is not None
        assert servis is not None and calisma_dk is not None
        _zaman_boyutu_ekle(
            model,
            yonetici,
            sure,
            bas_dk,
            bit_dk,
            servis,
            calisma_dk,
            int(arac_sayisi),
        )

    parametreler = pywrapcp.DefaultRoutingSearchParameters()
    parametreler.first_solution_strategy = (
        routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
        if not zaman_aktif
        else routing_enums_pb2.FirstSolutionStrategy.PARALLEL_CHEAPEST_INSERTION
    )
    parametreler.local_search_metaheuristic = (
        routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
    )
    parametreler.time_limit.FromSeconds(max(1, int(round(float(sure_siniri_sn)))))

    cozum = model.SolveWithParameters(parametreler)
    if cozum is None:
        raise CozumHatasi(_cozumsuzluk_nedeni(zaman_aktif))

    return _sonucu_topla(
        model,
        yonetici,
        cozum,
        mesafe,
        talep_dizi,
        int(arac_sayisi),
        zaman_aktif=zaman_aktif,
    )


def _zaman_isteniyor(
    sure_matrisi: Any,
    pencere_baslangic: Any,
    pencere_bitis: Any,
    servis_sureleri: Any,
    calisma_baslangic: Any,
) -> bool:
    return any(
        deger is not None
        for deger in (
            sure_matrisi,
            pencere_baslangic,
            pencere_bitis,
            servis_sureleri,
            calisma_baslangic,
        )
    )


def _girdiyi_dogrula(
    mesafe: np.ndarray,
    talepler: np.ndarray,
    arac_sayisi: int,
    kapasite: float,
    sure_siniri_sn: float,
) -> None:
    if mesafe.ndim != 2 or mesafe.shape[0] != mesafe.shape[1]:
        raise ValueError("Mesafe matrisi kare olmalıdır.")
    if mesafe.shape[0] < 2:
        raise ValueError("En az bir depo ve bir müşteri gerekir.")
    if len(talepler) != mesafe.shape[0]:
        raise ValueError("Talep sayısı mesafe matrisi boyutuyla aynı olmalıdır.")
    if int(arac_sayisi) < 1:
        raise ValueError("Araç sayısı en az 1 olmalıdır.")
    if float(kapasite) <= 0:
        raise ValueError("Araç kapasitesi 0'dan büyük olmalıdır.")
    if float(sure_siniri_sn) <= 0:
        raise ValueError("Çözüm süre sınırı 0'dan büyük olmalıdır.")
    if np.any(talepler < 0):
        raise ValueError("Talep negatif olamaz.")
    if float(talepler[DEPO_INDEKS]) != 0:
        raise ValueError("Depo talebi 0 olmalıdır.")
    if np.any(talepler[1:] > float(kapasite)):
        raise CozumHatasi(
            "Bir sipariş araç kapasitesini aşıyor. "
            "Kapasiteyi artırın veya siparişi bölün."
        )
    if float(np.sum(talepler)) > float(arac_sayisi) * float(kapasite):
        raise CozumHatasi(
            "Toplam talep, araçların toplam kapasitesini aşıyor. "
            "Araç sayısını veya kapasiteyi artırın."
        )


def _zaman_girdilerini_hazirla(
    n: int,
    sure_matrisi: Sequence[Sequence[float]] | np.ndarray | None,
    pencere_baslangic: Sequence[Any] | None,
    pencere_bitis: Sequence[Any] | None,
    servis_sureleri: Sequence[float] | None,
    calisma_baslangic: Any | None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, int]:
    if sure_matrisi is None or pencere_baslangic is None or pencere_bitis is None:
        raise ValueError(
            "Zaman penceresi için süre matrisi, pencere başlangıcı ve bitişi birlikte verilmelidir."
        )
    if servis_sureleri is None:
        raise ValueError("Zaman penceresi için her durağın servis süresi verilmelidir.")

    sure = np.asarray(sure_matrisi, dtype=float)
    if sure.shape != (n, n):
        raise ValueError("Süre matrisi mesafe matrisiyle aynı boyutta olmalıdır.")
    if np.any(sure < 0):
        raise ValueError("Süre negatif olamaz.")

    if len(pencere_baslangic) != n or len(pencere_bitis) != n:
        raise ValueError("Pencere sayısı durak sayısıyla aynı olmalıdır.")
    if len(servis_sureleri) != n:
        raise ValueError("Servis süresi sayısı durak sayısıyla aynı olmalıdır.")

    bas_dk = np.array([_dakikaya(deger) for deger in pencere_baslangic], dtype=int)
    bit_dk = np.array([_dakikaya(deger) for deger in pencere_bitis], dtype=int)
    servis = np.rint(np.asarray(servis_sureleri, dtype=float)).astype(int)

    if np.any(servis < 0):
        raise ValueError("Servis süresi negatif olamaz.")
    if np.any(bas_dk >= bit_dk):
        raise ValueError("Her durakta pencere başlangıcı bitişten önce olmalıdır.")

    if calisma_baslangic is None:
        calisma_dk = int(bas_dk[DEPO_INDEKS])
    else:
        calisma_dk = _dakikaya(calisma_baslangic)

    if calisma_dk < int(bas_dk[DEPO_INDEKS]) or calisma_dk > int(bit_dk[DEPO_INDEKS]):
        raise CozumHatasi(
            "Çalışma başlangıç saati deponun açık olduğu saatlerin dışında. "
            "Başlangıç saatini depo penceresinin içine alın."
        )
    return sure, bas_dk, bit_dk, servis, calisma_dk


def _dakikaya(deger: Any) -> int:
    if isinstance(deger, (int, np.integer)):
        dakika = int(deger)
    elif isinstance(deger, float) and deger == int(deger):
        dakika = int(deger)
    elif isinstance(deger, time):
        dakika = deger.hour * 60 + deger.minute
    elif isinstance(deger, datetime):
        dakika = deger.hour * 60 + deger.minute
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
    if dakika < 0 or dakika > _GUN_DK:
        raise ValueError("Saat 00:00 ile 24:00 arasında olmalıdır.")
    return dakika


def _saat_metni(dakika: int) -> str:
    dakika = int(dakika)
    saat, dk = divmod(dakika, 60)
    return f"{saat:02d}:{dk:02d}"


def _zaman_pencerelerini_on_kontrol(
    sure: np.ndarray,
    bas_dk: np.ndarray,
    bit_dk: np.ndarray,
    servis: np.ndarray,
    calisma_dk: int,
) -> None:
    depo_bitis = int(bit_dk[DEPO_INDEKS])
    for dugum in range(1, sure.shape[0]):
        yol_dk = int(round(float(sure[DEPO_INDEKS, dugum])))
        en_erken_varis = calisma_dk + yol_dk
        if en_erken_varis > int(bit_dk[dugum]):
            raise CozumHatasi(
                f"{dugum}. durağın zaman penceresi imkânsız: depodan yola çıkınca "
                f"en erken {_saat_metni(en_erken_varis)} varılır, pencere "
                f"{_saat_metni(int(bit_dk[dugum]))} saatinde kapanır. "
                "Pencere bitişini uzatın veya çalışmaya daha erken başlayın."
            )
        hizmet_baslar = max(en_erken_varis, int(bas_dk[dugum]))
        donus_dk = int(round(float(sure[dugum, DEPO_INDEKS])))
        depo_donus = hizmet_baslar + int(servis[dugum]) + donus_dk
        if depo_donus > depo_bitis:
            raise CozumHatasi(
                f"{dugum}. durağın zaman penceresi imkânsız: bu durağa gidilip "
                f"depoya dönmek depo kapanışından ({_saat_metni(depo_bitis)}) sonraya kalır. "
                "Pencereyi genişletin veya çalışma bitişini uzatın."
            )


def _zaman_boyutu_ekle(
    model: pywrapcp.RoutingModel,
    yonetici: pywrapcp.RoutingIndexManager,
    sure: np.ndarray,
    bas_dk: np.ndarray,
    bit_dk: np.ndarray,
    servis: np.ndarray,
    calisma_dk: int,
    arac_sayisi: int,
) -> None:
    tam_sure = np.rint(sure).astype(np.int64)
    n = int(sure.shape[0])

    def zaman_geri_cagir(kaynak_indeks: int, hedef_indeks: int) -> int:
        kaynak = yonetici.IndexToNode(kaynak_indeks)
        hedef = yonetici.IndexToNode(hedef_indeks)
        return int(servis[kaynak] + tam_sure[kaynak, hedef])

    zaman_cb = model.RegisterTransitCallback(zaman_geri_cagir)
    ufuk = max(int(np.max(bit_dk)), calisma_dk) + int(np.max(servis)) + int(np.max(tam_sure))
    ufuk = max(ufuk, _GUN_DK)
    model.AddDimension(
        zaman_cb,
        _GUN_DK,
        ufuk,
        False,
        "Zaman",
    )
    zaman = model.GetDimensionOrDie("Zaman")

    for dugum in range(n):
        if dugum == DEPO_INDEKS:
            continue
        indeks = yonetici.NodeToIndex(dugum)
        zaman.CumulVar(indeks).SetRange(int(bas_dk[dugum]), int(bit_dk[dugum]))

    depo_bitis = int(bit_dk[DEPO_INDEKS])
    for arac_no in range(arac_sayisi):
        bas_indeks = model.Start(arac_no)
        bit_indeks = model.End(arac_no)
        zaman.CumulVar(bas_indeks).SetRange(int(calisma_dk), depo_bitis)
        zaman.CumulVar(bit_indeks).SetRange(int(calisma_dk), depo_bitis)
        model.AddVariableMinimizedByFinalizer(zaman.CumulVar(bas_indeks))
        model.AddVariableMinimizedByFinalizer(zaman.CumulVar(bit_indeks))


def _cozumsuzluk_nedeni(zaman_aktif: bool) -> str:
    if zaman_aktif:
        return (
            "Zaman pencerelerine uyan bir rota bulunamadı. "
            "Teslimat saatlerini genişletin, araç sayısını artırın "
            "veya servis sürelerini kısaltın."
        )
    return (
        "Kapasiteye uyan bir rota bulunamadı. "
        "Araç sayısını veya araç kapasitesini artırmayı deneyin."
    )


def _sonucu_topla(
    model: pywrapcp.RoutingModel,
    yonetici: pywrapcp.RoutingIndexManager,
    cozum: pywrapcp.Assignment,
    mesafe: np.ndarray,
    talepler: np.ndarray,
    arac_sayisi: int,
    zaman_aktif: bool = False,
) -> dict[str, Any]:
    araclar: list[dict[str, Any]] = []
    toplam_mesafe = 0.0
    zaman = model.GetDimensionOrDie("Zaman") if zaman_aktif else None

    for arac_no in range(arac_sayisi):
        indeks = model.Start(arac_no)
        duraklar: list[int] = []
        varis_dk: list[int] = []
        yuk = 0.0
        rota_mesafe = 0.0

        while not model.IsEnd(indeks):
            dugum = yonetici.IndexToNode(indeks)
            duraklar.append(int(dugum))
            if zaman is not None:
                varis_dk.append(int(cozum.Value(zaman.CumulVar(indeks))))
            yuk += float(talepler[dugum])
            sonraki = cozum.Value(model.NextVar(indeks))
            sonraki_dugum = yonetici.IndexToNode(sonraki)
            rota_mesafe += float(mesafe[dugum, sonraki_dugum])
            indeks = sonraki

        duraklar.append(int(yonetici.IndexToNode(indeks)))
        arac_sonuc: dict[str, Any] = {
            "arac_no": arac_no + 1,
            "duraklar": duraklar,
            "yuk": yuk,
            "mesafe": rota_mesafe,
        }
        if zaman is not None:
            varis_dk.append(int(cozum.Value(zaman.CumulVar(indeks))))
            arac_sonuc["varis_saatleri"] = [_saat_metni(dk) for dk in varis_dk]
            arac_sonuc["varis_dakika"] = varis_dk
        araclar.append(arac_sonuc)
        toplam_mesafe += rota_mesafe

    return {
        "araclar": araclar,
        "toplam_mesafe": toplam_mesafe,
        "toplam_yuk": float(np.sum(talepler)),
    }
