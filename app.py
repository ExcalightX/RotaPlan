"""RotaPlan arayüzü: Excel yükleme, rota hesabı ve harita."""

from __future__ import annotations

import logging
from datetime import datetime, time
from html import escape
from io import BytesIO
from pathlib import Path
from typing import Any
from urllib.parse import quote

import altair as alt
import folium
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

from src.cozucu import CozumHatasi, coz
from src.depo import DepoHatasi, hazirla, plan_kaydet, planlari_listele
from src.karsilastirma import (
    AYLIK_IS_GUNU,
    ORNEK_YAKIT_TL_KM,
    KarsilastirmaHatasi,
    karsilastir,
    rapor_excel_baytlari,
)
from src.mesafe import mesafe_ve_sure_matrisi
from src.veri import VeriHatasi, oku_siparisler

logging.basicConfig(level=logging.INFO)
gunluk = logging.getLogger("rotaplan")

KOK = Path(__file__).resolve().parent
ORNEK_DOSYA = KOK / "data" / "ornek_siparisler.xlsx"

SUTUN_ETIKETLERI = {
    "musteri": "Müşteri",
    "enlem": "Enlem",
    "boylam": "Boylam",
    "talep": "Talep",
    "pencere_baslangic": "Pencere başlangıç",
    "pencere_bitis": "Pencere bitiş",
    "servis_dk": "Servis (dk)",
    "mevcut_sira": "Mevcut sıra",
}

# Birbirinden ayırt edilebilir rota renkleri; araç numarası da gösterilir.
ARAC_RENKLERI = (
    "#0F5C4C",
    "#C05621",
    "#1D4E89",
    "#B42318",
    "#6B4C9A",
    "#0E7490",
    "#9D174D",
    "#3F6212",
    "#B45309",
    "#1E3A5F",
    "#7C2D12",
    "#365314",
    "#831843",
    "#155E75",
    "#854D0E",
    "#4C1D95",
    "#9F1239",
    "#115E59",
    "#1E40AF",
    "#7F1D1D",
)

# Sabit CSS; kullanıcı girdisi yok.
SAYFA_STILI = """
<style>
    .block-container {
        padding-top: 1.4rem;
        padding-bottom: 2.5rem;
        padding-left: 1.1rem;
        padding-right: 1.1rem;
        max-width: 1080px;
    }
    [data-testid="stDownloadButton"] button,
    [data-testid="stFileUploaderDropzone"] button,
    [data-testid="stButton"] button,
    [data-testid="stLinkButton"] a {
        min-height: 2.85rem;
        min-width: 8.5rem;
        font-size: 1rem;
        font-weight: 600;
        padding: 0.55rem 1.1rem;
    }
    [data-testid="stFileUploader"] section {
        padding: 0.95rem 0.85rem;
    }
    [data-testid="stFileUploaderDropzoneInstructions"] span {
        font-size: 0 !important;
    }
    [data-testid="stFileUploaderDropzoneInstructions"] span::after {
        content: "En fazla 5 MB · yalnızca .xlsx";
        font-size: 0.95rem;
        color: #3D4A46;
    }
    [data-testid="stFileUploaderDropzone"] button p {
        font-size: 0 !important;
    }
    [data-testid="stFileUploaderDropzone"] button p::after {
        content: "Dosya seç";
        font-size: 1rem;
        font-weight: 600;
    }
    [data-testid="stSidebar"] input {
        min-height: 2.6rem;
        font-size: 1rem;
    }
    @media (max-width: 640px) {
        .block-container {
            padding-left: 0.75rem;
            padding-right: 0.75rem;
        }
        h1 {
            font-size: 1.65rem !important;
            line-height: 1.25 !important;
        }
        [data-testid="stElementContainer"]:has([data-testid="stDownloadButton"]),
        [data-testid="stDownloadButton"],
        [data-testid="stDownloadButton"] button,
        [data-testid="stElementContainer"]:has([data-testid="stButton"]),
        [data-testid="stButton"],
        [data-testid="stButton"] button,
        [data-testid="stLinkButton"],
        [data-testid="stLinkButton"] a {
            width: 100% !important;
        }
    }
</style>
"""


def _saat_yaz(deger: Any) -> str:
    if isinstance(deger, time):
        return deger.strftime("%H:%M")
    if isinstance(deger, datetime):
        return deger.strftime("%H:%M")
    if isinstance(deger, pd.Timestamp):
        return deger.strftime("%H:%M")
    metin = str(deger).strip()
    if len(metin) >= 5 and metin[2] == ":":
        return metin[:5]
    return metin


def _onizleme_tablosu(df: pd.DataFrame) -> pd.DataFrame:
    goster = df.copy()
    for sutun in ("pencere_baslangic", "pencere_bitis"):
        goster[sutun] = goster[sutun].map(_saat_yaz)
    return goster.rename(columns=SUTUN_ETIKETLERI)


def _ornek_dosya_baytlari() -> bytes | None:
    if not ORNEK_DOSYA.is_file():
        return None
    return ORNEK_DOSYA.read_bytes()


def _siparisleri_oku(yuklenen: Any) -> pd.DataFrame | None:
    try:
        if hasattr(yuklenen, "seek"):
            yuklenen.seek(0)
        with st.spinner("Dosya okunuyor, lütfen bekleyin..."):
            return oku_siparisler(yuklenen)
    except VeriHatasi as hata:
        st.error(str(hata))
        return None
    except Exception:
        gunluk.exception("Sipariş dosyası okunamadı")
        st.error(
            "Dosya okunurken beklenmeyen bir sorun oluştu. "
            "Lütfen örnek dosyadaki sütunları kullanarak tekrar deneyin."
        )
        return None


def _html_kacis(deger: Any) -> str:
    """Harita açılır penceresine giden metni HTML olarak güvenli hale getirir."""
    return escape(str(deger), quote=True)


def _arac_rengi(arac_no: int) -> str:
    return ARAC_RENKLERI[(int(arac_no) - 1) % len(ARAC_RENKLERI)]


def _sure_yaz(dakika: float) -> str:
    toplam = max(0, int(round(float(dakika))))
    saat, dk = divmod(toplam, 60)
    if saat and dk:
        return f"{saat} sa {dk} dk"
    if saat:
        return f"{saat} sa"
    return f"{dk} dk"


def _kullanilan_araclar(sonuc: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        arac
        for arac in sonuc["araclar"]
        if any(int(dugum) != 0 for dugum in arac["duraklar"])
    ]


def _arac_suresi_dk(arac: dict[str, Any], sure_matrisi: Any, servisler: list[float]) -> float:
    if arac.get("varis_dakika"):
        varis = arac["varis_dakika"]
        return float(varis[-1] - varis[0])
    duraklar = [int(d) for d in arac["duraklar"]]
    toplam = 0.0
    for i in range(len(duraklar) - 1):
        kaynak, hedef = duraklar[i], duraklar[i + 1]
        toplam += float(sure_matrisi[kaynak][hedef])
        if hedef != 0:
            toplam += float(servisler[hedef])
    return toplam


def _google_maps_baglantisi(df: pd.DataFrame, duraklar: list[int]) -> str:
    """Yalnızca koordinat içeren, telefonda açılan yol tarifi bağlantısı."""
    noktalar = [
        f"{float(df.iloc[int(dugum)]['enlem']):.6f},{float(df.iloc[int(dugum)]['boylam']):.6f}"
        for dugum in duraklar
    ]
    yol = "/".join(quote(nokta, safe=",") for nokta in noktalar)
    return f"https://www.google.com/maps/dir/{yol}"


def _rota_excel_baytlari(df: pd.DataFrame, paket: dict[str, Any]) -> bytes:
    satirlar: list[dict[str, Any]] = []
    for arac in _kullanilan_araclar(paket["sonuc"]):
        musteri_sira = 0
        varisler = arac.get("varis_saatleri") or []
        for indeks, dugum in enumerate(arac["duraklar"]):
            dugum = int(dugum)
            kayit = df.iloc[dugum]
            if dugum == 0:
                sira_yazi = 0
                tur = "Depo"
            else:
                musteri_sira += 1
                sira_yazi = musteri_sira
                tur = "Müşteri"
            satirlar.append(
                {
                    "Araç": int(arac["arac_no"]),
                    "Sıra": sira_yazi,
                    "Tür": tur,
                    "Müşteri": str(kayit["musteri"]),
                    "Varış": varisler[indeks] if indeks < len(varisler) else "",
                    "Talep": float(kayit["talep"]),
                    "Enlem": float(kayit["enlem"]),
                    "Boylam": float(kayit["boylam"]),
                }
            )
    tablo = pd.DataFrame(satirlar)
    tampon = BytesIO()
    tablo.to_excel(tampon, index=False, engine="openpyxl")
    return tampon.getvalue()


def _depo_kontrol(df: pd.DataFrame) -> str | None:
    if len(df) < 2:
        return (
            "Rota için en az bir depo ve bir müşteri gerekir. "
            "Lütfen örnek dosyadaki gibi ilk satıra depoyu yazın."
        )
    if float(df.iloc[0]["talep"]) != 0:
        return (
            "İlk satır depo olmalıdır ve talebi 0 olmalıdır. "
            "Lütfen örnek dosyadaki sırayı kullanın."
        )
    return None


@st.cache_data(show_spinner="Rotalar hesaplanıyor, lütfen bekleyin...")
def _hesapla_onbellekli(
    df: pd.DataFrame,
    arac_sayisi: int,
    kapasite: float,
    baslangic_saat: str,
    sure_siniri_sn: int,
) -> dict[str, Any]:
    """Aynı sipariş ve ayarlarla rota hesabını tekrarlamaz."""
    mesafe, sure = mesafe_ve_sure_matrisi(
        df["enlem"].tolist(),
        df["boylam"].tolist(),
    )
    sonuc = coz(
        mesafe,
        df["talep"].tolist(),
        arac_sayisi=int(arac_sayisi),
        kapasite=float(kapasite),
        sure_siniri_sn=float(sure_siniri_sn),
        sure_matrisi=sure,
        pencere_baslangic=df["pencere_baslangic"].tolist(),
        pencere_bitis=df["pencere_bitis"].tolist(),
        servis_sureleri=df["servis_dk"].tolist(),
        calisma_baslangic=baslangic_saat,
    )
    servisler = [float(deger) for deger in df["servis_dk"].tolist()]
    sure_listesi = sure.tolist()
    arac_ozetleri = []
    for arac in sonuc["araclar"]:
        arac_ozetleri.append(
            {
                "arac_no": int(arac["arac_no"]),
                "durak_sayisi": sum(1 for d in arac["duraklar"] if int(d) != 0),
                "mesafe": float(arac["mesafe"]),
                "sure_dk": _arac_suresi_dk(arac, sure_listesi, servisler),
                "yuk": float(arac["yuk"]),
            }
        )
    return {
        "sonuc": sonuc,
        "arac_ozetleri": arac_ozetleri,
        "toplam_mesafe": float(sonuc["toplam_mesafe"]),
    }


def _popup_html(
    baslik: str,
    satirlar: list[tuple[str, str]],
) -> str:
    parcalar = [f"<strong>{_html_kacis(baslik)}</strong>"]
    for etiket, deger in satirlar:
        parcalar.append(f"{_html_kacis(etiket)}: {_html_kacis(deger)}")
    return "<br>".join(parcalar)


def _folium_haritasi(df: pd.DataFrame, sonuc: dict[str, Any]) -> folium.Map:
    depo = df.iloc[0]
    harita = folium.Map(
        location=[float(depo["enlem"]), float(depo["boylam"])],
        zoom_start=12,
        tiles="OpenStreetMap",
    )
    noktalar = [
        [float(satir["enlem"]), float(satir["boylam"])] for _, satir in df.iterrows()
    ]

    folium.Marker(
        location=noktalar[0],
        tooltip=_html_kacis(depo["musteri"]),
        popup=folium.Popup(
            _popup_html(
                str(depo["musteri"]),
                [("Tür", "Depo"), ("Talep", "0")],
            ),
            max_width=260,
        ),
        icon=folium.Icon(color="black", icon="home", prefix="fa"),
    ).add_to(harita)

    for arac in _kullanilan_araclar(sonuc):
        renk = _arac_rengi(int(arac["arac_no"]))
        arac_no = int(arac["arac_no"])
        rota = [noktalar[int(dugum)] for dugum in arac["duraklar"]]
        folium.PolyLine(
            rota,
            color=renk,
            weight=4,
            opacity=0.85,
            tooltip=f"Araç {arac_no}",
        ).add_to(harita)

        musteri_sira = 0
        varisler = arac.get("varis_saatleri") or []
        for indeks, dugum in enumerate(arac["duraklar"]):
            dugum = int(dugum)
            if dugum == 0:
                continue
            musteri_sira += 1
            kayit = df.iloc[dugum]
            varis = varisler[indeks] if indeks < len(varisler) else ""
            popup_satirlari = [
                ("Araç", str(arac_no)),
                ("Sıra", str(musteri_sira)),
                ("Talep", str(kayit["talep"])),
            ]
            if varis:
                popup_satirlari.append(("Varış", str(varis)))
            isaret_html = (
                "<div style=\""
                f"background:{renk};color:#ffffff;border-radius:50%;"
                "width:28px;height:28px;line-height:24px;text-align:center;"
                "font-weight:700;font-size:13px;border:2px solid #ffffff;"
                "box-shadow:0 1px 3px rgba(0,0,0,.35);\">"
                f"{musteri_sira}</div>"
            )
            folium.Marker(
                location=noktalar[dugum],
                tooltip=f"Araç {arac_no} · {_html_kacis(kayit['musteri'])}",
                popup=folium.Popup(
                    _popup_html(str(kayit["musteri"]), popup_satirlari),
                    max_width=260,
                ),
                icon=folium.DivIcon(
                    html=isaret_html,
                    icon_size=(28, 28),
                    icon_anchor=(14, 14),
                    class_name="rota-durak",
                ),
            ).add_to(harita)

    if len(noktalar) > 1:
        harita.fit_bounds(noktalar, padding=(24, 24))
    return harita


def _yan_menu() -> dict[str, Any]:
    with st.sidebar:
        st.header("Ayarlar")
        st.caption("Bu değerler rota hesabında kullanılacak.")
        arac_sayisi = st.number_input(
            "Araç sayısı",
            min_value=1,
            max_value=20,
            value=3,
            step=1,
            help="Aynı anda yola çıkacak araç adedi.",
        )
        kapasite = st.number_input(
            "Araç kapasitesi",
            min_value=1,
            value=100,
            step=1,
            help="Bir aracın taşıyabileceği en fazla yük.",
        )
        baslangic = st.time_input(
            "Başlangıç saati",
            value=time(8, 0),
            help="Araçların depodan çıkış saati.",
        )
        sure_siniri = st.slider(
            "Çözüm süresi (saniye)",
            min_value=10,
            max_value=30,
            value=10,
            help="Hesaplama en fazla bu kadar sürer. Süre dolunca o ana kadarki en iyi plan gösterilir.",
        )
        st.divider()
        yakit_tl_km = st.number_input(
            "Yakıt birim maliyeti (TL/km)",
            min_value=0.0,
            value=float(ORNEK_YAKIT_TL_KM),
            step=0.5,
            format="%.2f",
            help=(
                "Örnek değer. Kendi aracınızın kilometre başına yakıt maliyetini yazın. "
                "Bu rakam gerçek piyasa fiyatı değildir."
            ),
        )
        st.caption(
            f"Varsayılan {ORNEK_YAKIT_TL_KM:.2f} TL/km örnek değerdir; "
            "kendi maliyetinizle değiştirin."
        )
        st.divider()
        st.caption("Müşteri adı ve adresi kaydedilmez.")
    return {
        "arac_sayisi": int(arac_sayisi),
        "kapasite": float(kapasite),
        "baslangic": baslangic,
        "sure_siniri": int(sure_siniri),
        "yakit_tl_km": float(yakit_tl_km),
    }


def _parmak_izi(
    df: pd.DataFrame,
    ayarlar: dict[str, Any],
    dosya_adi: str,
) -> tuple[Any, ...]:
    return (
        dosya_adi,
        int(len(df)),
        tuple(df["musteri"].astype(str).tolist()),
        tuple(round(float(v), 6) for v in df["enlem"].tolist()),
        tuple(round(float(v), 6) for v in df["boylam"].tolist()),
        tuple(float(v) for v in df["talep"].tolist()),
        tuple(int(v) for v in df["mevcut_sira"].tolist()),
        int(ayarlar["arac_sayisi"]),
        float(ayarlar["kapasite"]),
        _saat_yaz(ayarlar["baslangic"]),
        int(ayarlar["sure_siniri"]),
    )


def _sonuclari_goster(df: pd.DataFrame, paket: dict[str, Any]) -> None:
    sonuc = paket["sonuc"]
    kullanilan = _kullanilan_araclar(sonuc)
    st.success(
        f"Rotalar hazır. {len(kullanilan)} araç kullanılacak. "
        f"Toplam yol yaklaşık {paket['toplam_mesafe']:.1f} km."
    )

    st.subheader("Harita")
    st.caption("Siyah işaret depodur. Renkli dairelerdeki sayı, o aracın durak sırasıdır.")
    st_folium(
        _folium_haritasi(df, sonuc),
        height=480,
        width=None,
        returned_objects=[],
        use_container_width=True,
    )

    st.subheader("Araç özetleri")
    ozet_sozluk = {int(o["arac_no"]): o for o in paket["arac_ozetleri"]}
    for arac in kullanilan:
        ozet = ozet_sozluk[int(arac["arac_no"])]
        renk = _arac_rengi(int(arac["arac_no"]))
        with st.container(border=True):
            st.markdown(
                f"<span style='color:{renk};font-weight:700;'>●</span> "
                f"**Araç {int(arac['arac_no'])}**",
                unsafe_allow_html=True,
            )
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Durak", int(ozet["durak_sayisi"]))
            m2.metric("Mesafe", f"{ozet['mesafe']:.1f} km")
            m3.metric("Süre", _sure_yaz(ozet["sure_dk"]))
            m4.metric("Yük", f"{ozet['yuk']:.0f}")
            st.link_button(
                f"Araç {int(arac['arac_no'])} rotasını telefonda aç",
                _google_maps_baglantisi(df, [int(d) for d in arac["duraklar"]]),
                help="Google Maps yol tarifini açar. Bağlantıda yalnızca koordinat vardır.",
            )

    st.subheader("Rota listesi")
    st.download_button(
        label="Rota listesini Excel indir",
        data=_rota_excel_baytlari(df, paket),
        file_name="rota_listesi.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        help="Her aracın durak sırasını Excel olarak indirir.",
    )


def _tl_yaz(tutar: float) -> str:
    return f"{tutar:,.2f} TL".replace(",", "X").replace(".", ",").replace("X", ".")


def _once_sonra_grafigi(mevcut_km: float, optimize_km: float) -> alt.Chart:
    grafik = pd.DataFrame(
        {
            "Plan": ["Elle plan", "Yeni plan"],
            "Mesafe (km)": [float(mevcut_km), float(optimize_km)],
        }
    )
    return (
        alt.Chart(grafik)
        .mark_bar(size=56)
        .encode(
            x=alt.X(
                "Plan",
                title="",
                sort=["Elle plan", "Yeni plan"],
                axis=alt.Axis(labelFontSize=14, titleFontSize=14),
            ),
            y=alt.Y(
                "Mesafe (km)",
                title="Mesafe (km)",
                axis=alt.Axis(labelFontSize=13, titleFontSize=14),
            ),
            color=alt.Color(
                "Plan",
                scale=alt.Scale(
                    domain=["Elle plan", "Yeni plan"],
                    range=["#C05621", "#0F5C4C"],
                ),
                legend=None,
            ),
            tooltip=[
                alt.Tooltip("Plan", title="Plan"),
                alt.Tooltip("Mesafe (km)", title="Mesafe (km)", format=".1f"),
            ],
        )
        .properties(title="Önce / sonra mesafe", height=280)
    )


def _karsilastirma_goster(
    df: pd.DataFrame,
    paket: dict[str, Any],
    ayarlar: dict[str, Any],
) -> dict[str, Any] | None:
    st.subheader("Elle plan ile karşılaştırma")
    st.caption(
        "Elle plan, Excel'deki mevcut sıra sütununa göredir. "
        "Yeni plan, hesaplanan rotalardır. "
        "Süre; yol, bekleme ve servisi kapsar. Yeni planda araç süreleri toplanır. "
        f"Aylık tutar, günlük yakıt farkının {AYLIK_IS_GUNU} iş günü ile çarpımıdır."
    )
    st.caption(
        f"Yakıt hesabı {ayarlar['yakit_tl_km']:.2f} TL/km birim maliyetle yapıldı. "
        "Bu değer yan menüden değiştirilebilir."
    )

    try:
        mesafe, sure = mesafe_ve_sure_matrisi(
            df["enlem"].tolist(),
            df["boylam"].tolist(),
        )
        kars = karsilastir(
            df["mevcut_sira"].tolist(),
            mesafe,
            sure,
            df["servis_dk"].tolist(),
            paket["sonuc"],
            ayarlar["yakit_tl_km"],
            pencere_baslangic=df["pencere_baslangic"].tolist(),
            pencere_bitis=df["pencere_bitis"].tolist(),
            calisma_baslangic=_saat_yaz(ayarlar["baslangic"]),
        )
    except KarsilastirmaHatasi as hata:
        st.error(str(hata))
        return None
    except Exception:
        gunluk.exception("Karşılaştırma hesaplanamadı")
        st.error(
            "Karşılaştırma yapılamadı. Mevcut sıra sütununu kontrol edip tekrar deneyin."
        )
        return None

    mevcut = kars["mevcut"]
    optimize = kars["optimize"]
    tasarruf = kars["tasarruf"]

    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            st.markdown("**Elle plan**")
            st.metric("Mesafe", f"{mevcut['mesafe_km']:.1f} km")
            st.metric("Süre", _sure_yaz(mevcut["sure_dk"]))
            st.metric("Yakıt", _tl_yaz(mevcut["yakit_tl"]))
    with c2:
        with st.container(border=True):
            st.markdown("**Yeni plan**")
            st.metric("Mesafe", f"{optimize['mesafe_km']:.1f} km")
            st.metric("Süre", _sure_yaz(optimize["sure_dk"]))
            st.metric("Yakıt", _tl_yaz(optimize["yakit_tl"]))

    km_fark = float(tasarruf["mesafe_fark_km"])
    yuzde = float(tasarruf["mesafe_yuzde"])
    gunluk_tl = float(tasarruf["gunluk_tasarruf_tl"])
    aylik_tl = float(tasarruf["aylik_tasarruf_tl"])

    if km_fark > 0.05:
        st.success(
            f"Yeni plan {km_fark:.1f} km daha kısa (%{yuzde:.1f}). "
            f"Günlük yaklaşık {_tl_yaz(gunluk_tl)} yakıt tasarrufu. "
            f"Aylık yaklaşık {_tl_yaz(aylik_tl)} kazanç."
        )
    elif km_fark < -0.05:
        st.warning(
            f"Yeni plan {abs(km_fark):.1f} km daha uzun (%{abs(yuzde):.1f}). "
            f"Günlük yakıt farkı {_tl_yaz(gunluk_tl)}. "
            "Zaman pencereleri yüzünden mesafe artmış olabilir."
        )
    else:
        st.info("İki planın mesafesi birbirine çok yakın. Belirgin bir tasarruf yok.")

    o1, o2, o3 = st.columns(3)
    o1.metric("Mesafe farkı", f"%{yuzde:.1f}")
    o2.metric("Günlük yakıt farkı", _tl_yaz(gunluk_tl))
    o3.metric("Aylık tahmini kazanç", _tl_yaz(aylik_tl))

    st.altair_chart(
        _once_sonra_grafigi(mevcut["mesafe_km"], optimize["mesafe_km"]),
        use_container_width=True,
    )

    st.download_button(
        label="Karşılaştırma raporunu Excel indir",
        data=rapor_excel_baytlari(df, kars, paket["sonuc"]),
        file_name="karsilastirma_raporu.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        help="Elle plan, yeni plan ve tasarruf özetini Excel olarak indirir.",
    )
    return kars


def _plan_ozetini_kaydet(
    df: pd.DataFrame,
    paket: dict[str, Any],
    ayarlar: dict[str, Any],
    parmak: tuple[Any, ...],
    kars: dict[str, Any] | None,
) -> None:
    """Aynı hesap için özeti bir kez kaydeder. Müşteri adı ve adres yazılmaz."""
    if st.session_state.get("kayitli_parmak") == parmak:
        return

    kullanilan = _kullanilan_araclar(paket["sonuc"])
    ozet: dict[str, Any] = {
        "durak_sayisi": int(len(df)),
        "kullanilan_arac": int(len(kullanilan)),
        "toplam_mesafe_km": float(paket["toplam_mesafe"]),
    }
    if kars is not None:
        ozet["mevcut_mesafe_km"] = float(kars["mevcut"]["mesafe_km"])
        ozet["mesafe_yuzde"] = float(kars["tasarruf"]["mesafe_yuzde"])
        ozet["gunluk_tasarruf_tl"] = float(kars["tasarruf"]["gunluk_tasarruf_tl"])
        ozet["aylik_tasarruf_tl"] = float(kars["tasarruf"]["aylik_tasarruf_tl"])

    try:
        plan_kaydet(
            {
                "arac_sayisi": ayarlar["arac_sayisi"],
                "kapasite": ayarlar["kapasite"],
                "baslangic_saat": _saat_yaz(ayarlar["baslangic"]),
                "sure_siniri_sn": ayarlar["sure_siniri"],
                "yakit_tl_km": ayarlar["yakit_tl_km"],
            },
            ozet,
        )
        st.session_state["kayitli_parmak"] = parmak
    except DepoHatasi as hata:
        gunluk.exception("Plan özeti kaydedilemedi")
        st.warning(str(hata))
    except Exception:
        gunluk.exception("Plan özeti kaydedilemedi")
        st.warning(
            "Plan özeti kaydedilemedi. Hesap sonucu ekranda duruyor; "
            "sayfayı yenileyip tekrar deneyebilirsiniz."
        )


def _gecmis_tablo(kayitlar: list[dict[str, Any]]) -> pd.DataFrame:
    satirlar = []
    for kayit in kayitlar:
        yuzde = kayit.get("mesafe_yuzde")
        aylik = kayit.get("aylik_tasarruf_tl")
        satirlar.append(
            {
                "Tarih": str(kayit.get("tarih") or ""),
                "Araç sayısı": int(kayit["arac_sayisi"]),
                "Kapasite": float(kayit["kapasite"]),
                "Başlangıç": str(kayit.get("baslangic_saat") or ""),
                "Yakıt (TL/km)": float(kayit["yakit_tl_km"]),
                "Durak": int(kayit["durak_sayisi"]),
                "Kullanılan araç": int(kayit["kullanilan_arac"]),
                "Toplam mesafe (km)": round(float(kayit["toplam_mesafe_km"]), 1),
                "Mesafe tasarrufu (%)": (
                    round(float(yuzde), 1) if yuzde is not None else ""
                ),
                "Aylık kazanç (TL)": (
                    round(float(aylik), 2) if aylik is not None else ""
                ),
            }
        )
    return pd.DataFrame(satirlar)


def _gecmis_planlari_goster() -> None:
    st.subheader("Geçmiş planlar")
    st.caption(
        "Burada yalnızca tarih, ayarlar ve sonuç özeti görünür. "
        "Müşteri adı ve adresi kaydedilmez."
    )
    st.caption("Sunucu yeniden başlayınca bu kayıtlar silinebilir.")
    try:
        kayitlar = planlari_listele()
    except DepoHatasi as hata:
        st.error(str(hata))
        return
    except Exception:
        gunluk.exception("Geçmiş planlar okunamadı")
        st.error(
            "Geçmiş planlar gösterilemedi. Sayfayı yenileyip tekrar deneyin."
        )
        return

    if not kayitlar:
        st.info(
            "Henüz kayıtlı plan yok. Bir dosya yükleyip Rotaları Hesapla'ya "
            "basınca özet burada görünür."
        )
        return

    st.dataframe(
        _gecmis_tablo(kayitlar),
        width="stretch",
        hide_index=True,
    )


def _hesaplama_bolumu(df: pd.DataFrame, ayarlar: dict[str, Any], dosya_adi: str) -> None:
    depo_hatasi = _depo_kontrol(df)
    if depo_hatasi:
        st.error(depo_hatasi)
        return

    st.subheader("Rotaları hesapla")
    st.write("Ayarları kontrol edin, sonra tek tıkla planı oluşturun.")
    tiklandi = st.button("Rotaları Hesapla", type="primary")
    parmak = _parmak_izi(df, ayarlar, dosya_adi)

    if tiklandi:
        st.session_state["hesap_parmak_izi"] = parmak
        st.session_state.pop("hesap_hatasi", None)

    if st.session_state.get("hesap_parmak_izi") != parmak:
        if "hesap_parmak_izi" in st.session_state:
            st.info("Ayarlar veya dosya değişti. Güncel plan için Rotaları Hesapla'ya tekrar basın.")
        return

    kayitli_hata = st.session_state.get("hesap_hatasi")
    if kayitli_hata and not tiklandi:
        st.error(kayitli_hata)
        return

    try:
        paket = _hesapla_onbellekli(
            df,
            ayarlar["arac_sayisi"],
            ayarlar["kapasite"],
            _saat_yaz(ayarlar["baslangic"]),
            ayarlar["sure_siniri"],
        )
    except CozumHatasi as hata:
        st.session_state["hesap_hatasi"] = str(hata)
        st.error(str(hata))
        return
    except ValueError as hata:
        gunluk.exception("Rota hesabı girdi hatası")
        mesaj = str(hata).strip() or (
            "Rota hesaplanamadı. Araç sayısı, kapasite ve başlangıç saatini kontrol edin."
        )
        st.session_state["hesap_hatasi"] = mesaj
        st.error(mesaj)
        return
    except Exception:
        gunluk.exception("Rota hesabı başarısız")
        mesaj = (
            "Rota hesaplanırken beklenmeyen bir sorun oluştu. "
            "Lütfen ayarları kontrol edip tekrar deneyin."
        )
        st.session_state["hesap_hatasi"] = mesaj
        st.error(mesaj)
        return

    st.session_state.pop("hesap_hatasi", None)
    _sonuclari_goster(df, paket)
    kars = _karsilastirma_goster(df, paket, ayarlar)
    _plan_ozetini_kaydet(df, paket, ayarlar, parmak, kars)


def main() -> None:
    st.set_page_config(
        page_title="RotaPlan",
        layout="wide",
        initial_sidebar_state="auto",
    )
    st.markdown(SAYFA_STILI, unsafe_allow_html=True)

    try:
        hazirla()
    except DepoHatasi:
        gunluk.exception("Plan geçmişi ilk açılışta hazırlanamadı")
    except Exception:
        gunluk.exception("Plan geçmişi ilk açılışta hazırlanamadı")

    ayarlar = _yan_menu()

    st.title("RotaPlan")
    st.write(
        "Sipariş listenizi Excel ile yükleyin, rotaları hesaplayın, "
        "planı haritada görün ve elle planla karşılaştırın."
    )
    st.info(
        "Kısa kullanım: örnek dosyayı indirin, siparişlerinizi aynı sütunlarla yazın, "
        "dosyayı yükleyin ve Rotaları Hesapla'ya basın. Yalnızca .xlsx dosyası kabul edilir."
    )

    ornek = _ornek_dosya_baytlari()
    if ornek is None:
        st.warning(
            "Örnek dosya bulunamadı. Lütfen daha sonra tekrar deneyin "
            "veya kendi Excel dosyanızı yükleyin."
        )
    else:
        st.download_button(
            label="Örnek dosyayı indir",
            data=ornek,
            file_name="ornek_siparisler.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            help="1 depo ve 25 örnek müşteri içeren hazır Excel dosyası.",
        )

    yuklenen = st.file_uploader(
        "Sipariş Excel dosyasını seçin",
        type=["xlsx"],
        help="En fazla 5 MB ve 200 satır. Sütun başlıkları örnek dosyadaki gibi olmalıdır.",
    )

    if yuklenen is None:
        st.session_state.pop("hesap_parmak_izi", None)
        st.info(
            "Henüz dosya yüklenmedi. Örnek dosyayı indirip inceleyebilir "
            "veya kendi sipariş listenizi yükleyebilirsiniz."
        )
    else:
        df = _siparisleri_oku(yuklenen)
        if df is not None:
            st.success(f"{len(df)} durak yüklendi. Aşağıda önizlemeyi görebilirsiniz.")
            st.subheader("Yüklenen duraklar")
            st.dataframe(
                _onizleme_tablosu(df),
                width="stretch",
                hide_index=True,
            )
            _hesaplama_bolumu(df, ayarlar, str(getattr(yuklenen, "name", "") or ""))

    _gecmis_planlari_goster()

    st.caption(
        "Müşteri adı ve adresi kaydedilmez. "
        "Yalnızca plan tarihi, ayarlar ve sonuç özeti tutulur."
    )


if __name__ == "__main__":
    main()
