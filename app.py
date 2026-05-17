"""
Streamlit arayüzü — Adaptif Hız Kontrolü (Cruise Control) Bulanık Sistemi.

Çalıştırmak için:
    streamlit run app.py
"""

from __future__ import annotations

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import streamlit as st

from fuzzy_controller import (
    TERIM_BASLIK,
    VAR_BASLIK,
    HesapSonucu,
    HizKontrolSistemi,
)

matplotlib.rcParams["font.family"] = "DejaVu Sans"
matplotlib.rcParams["axes.unicode_minus"] = False

st.set_page_config(
    page_title="Bulanık Cruise Control",
    page_icon=":material/directions_car:",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_resource
def get_sistem() -> HizKontrolSistemi:
    return HizKontrolSistemi()


TERM_COLORS = [
    "#1f77b4",
    "#ff7f0e",
    "#2ca02c",
    "#d62728",
    "#9467bd",
    "#8c564b",
]


# ----------------------------------------------------------------------
# Grafik fonksiyonları
# ----------------------------------------------------------------------
def uyelik_grafigi(
    sistem: HizKontrolSistemi,
    var: str,
    mevcut_deger: float,
) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(7, 3.2))
    universe = sistem.universe[var]
    for i, (term, mf) in enumerate(sistem.mf[var].items()):
        ax.plot(
            universe,
            mf,
            label=TERIM_BASLIK[var][term],
            color=TERM_COLORS[i % len(TERM_COLORS)],
            linewidth=2,
        )
        ax.fill_between(
            universe, 0, mf,
            alpha=0.08, color=TERM_COLORS[i % len(TERM_COLORS)],
        )
    ax.axvline(
        mevcut_deger,
        color="red",
        linestyle="--",
        linewidth=1.8,
        label=f"Mevcut: {mevcut_deger:g}",
    )
    ax.set_title(VAR_BASLIK[var], fontsize=11, fontweight="bold")
    ax.set_xlabel(VAR_BASLIK[var])
    ax.set_ylabel("Üyelik μ(x)")
    ax.set_ylim(-0.05, 1.1)
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper right", fontsize=8, framealpha=0.9)
    fig.tight_layout()
    return fig


def cikis_uyelik_grafigi(
    sistem: HizKontrolSistemi,
    sonuc: HesapSonucu,
) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(8, 3.5))
    universe = sistem.universe["kontrol"]
    for i, (term, mf) in enumerate(sistem.mf["kontrol"].items()):
        ax.plot(
            universe,
            mf,
            label=TERIM_BASLIK["kontrol"][term],
            color=TERM_COLORS[i % len(TERM_COLORS)],
            linewidth=2,
            alpha=0.5,
        )
    ax.axvline(
        sonuc.kontrol,
        color="red",
        linestyle="--",
        linewidth=2,
        label=f"Kontrol = {sonuc.kontrol:+.2f}",
    )
    ax.axvline(0, color="black", linewidth=0.6, alpha=0.5)
    ax.set_title("Çıkış — Kontrol Sinyali", fontsize=12, fontweight="bold")
    ax.set_xlabel("Kontrol Sinyali (%)  [−: Fren  +: Gaz]")
    ax.set_ylabel("Üyelik μ(x)")
    ax.set_ylim(-0.05, 1.1)
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper right", fontsize=8, framealpha=0.9)
    fig.tight_layout()
    return fig


def durulastirma_grafigi(
    sistem: HizKontrolSistemi,
    sonuc: HesapSonucu,
) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(9, 4.2))
    universe = sistem.universe["kontrol"]

    for i, (term, mf) in enumerate(sistem.mf["kontrol"].items()):
        ax.plot(
            universe, mf,
            color=TERM_COLORS[i % len(TERM_COLORS)],
            linewidth=1, alpha=0.25, linestyle=":",
            label=f"{TERIM_BASLIK['kontrol'][term]} (μ)",
        )

    for i, (term, firing) in enumerate(sonuc.consequent_firings.items()):
        if firing <= 1e-9:
            continue
        clipped = np.fmin(firing, sistem.mf["kontrol"][term])
        ax.fill_between(
            universe, 0, clipped,
            alpha=0.25, color=TERM_COLORS[i % len(TERM_COLORS)],
            label=f"{TERIM_BASLIK['kontrol'][term]} kesilmiş (α={firing:.2f})",
        )

    ax.plot(
        universe, sonuc.aggregated,
        color="black", linewidth=2.5,
        label="Agregeli çıkış kümesi",
    )
    ax.fill_between(universe, 0, sonuc.aggregated, color="gray", alpha=0.3)

    ax.axvline(
        sonuc.kontrol,
        color="red", linestyle="--", linewidth=2.5,
        label=f"Centroid = {sonuc.kontrol:+.2f}",
    )
    ax.axvline(0, color="black", linewidth=0.6, alpha=0.5)
    ax.set_title(
        "Durulaştırma — Ağırlık Merkezi (Centroid) Yöntemi",
        fontsize=12, fontweight="bold",
    )
    ax.set_xlabel("Kontrol Sinyali (%)  [−: Fren  +: Gaz]")
    ax.set_ylabel("Üyelik μ(x)")
    ax.set_ylim(-0.05, 1.1)
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper right", fontsize=7, framealpha=0.9, ncol=2)
    fig.tight_layout()
    return fig


def gauge_grafigi(kontrol: float, eylem: str) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(8, 1.7))

    bantlar = [
        (-100, -55, "#b22222", "Sert Fren"),
        (-55, -15, "#ff8c00", "Hafif Fren"),
        (-15, 15, "#ffd700", "Nötr"),
        (15, 55, "#9acd32", "Hafif Gaz"),
        (55, 100, "#2ca02c", "Tam Gaz"),
    ]
    for x0, x1, renk, etiket in bantlar:
        ax.axvspan(x0, x1, color=renk, alpha=0.45)
        ax.text(
            (x0 + x1) / 2, 0.5, etiket,
            ha="center", va="center", fontsize=8, color="black",
        )

    # Sıfır referans çizgisi yalnız banda kadar
    ax.vlines(0, ymin=0, ymax=1.0, color="black", linewidth=1, linestyle=":")
    # Mevcut değer çizgisi sayıya kadar gitmesin — bandın üst sınırında dursun
    ax.vlines(kontrol, ymin=0, ymax=1.0, color="black", linewidth=3)
    ax.scatter([kontrol], [0.5], color="black", s=140, zorder=5)
    ax.text(
        kontrol, 1.22,
        f"{kontrol:+.1f}",
        ha="center", va="bottom", fontsize=11, fontweight="bold",
        bbox=dict(
            boxstyle="round,pad=0.25",
            facecolor="white",
            edgecolor="black",
            linewidth=0.8,
        ),
    )

    ax.set_xlim(-100, 100)
    ax.set_ylim(0, 1.65)
    ax.set_yticks([])
    ax.set_xticks([-100, -55, -15, 0, 15, 55, 100])
    ax.set_xlabel("Kontrol Sinyali (%)  [−: Fren  +: Gaz]")
    ax.set_title(f"Eylem: {eylem}", fontsize=12, fontweight="bold")
    fig.tight_layout()
    return fig


def kural_atesleme_grafigi(sonuc: HesapSonucu, max_kural: int = 10) -> plt.Figure:
    """Aktif kuralları yatay bar chart olarak çiz."""
    kurallar = sonuc.aktif_kurallar[:max_kural]
    fig, ax = plt.subplots(figsize=(9, max(2.0, 0.45 * len(kurallar) + 0.8)))

    if not kurallar:
        ax.text(
            0.5, 0.5, "Hiçbir kural ateşlemedi",
            ha="center", va="center", transform=ax.transAxes, fontsize=11,
        )
        ax.set_axis_off()
        return fig

    kontrol_terim_renk = {
        "cok_negatif": "#b22222",
        "negatif": "#ff8c00",
        "sifir": "#ffd700",
        "pozitif": "#9acd32",
        "cok_pozitif": "#2ca02c",
    }

    etiketler = [f"R{k.idx}" for k in kurallar]
    degerler = [k.firing for k in kurallar]
    renkler = [kontrol_terim_renk.get(k.consequent, "#888888") for k in kurallar]
    y_pos = np.arange(len(kurallar))

    bars = ax.barh(y_pos, degerler, color=renkler, edgecolor="black", linewidth=0.6)
    ax.set_yticks(y_pos)
    ax.set_yticklabels(etiketler)
    ax.invert_yaxis()
    ax.set_xlim(0, 1.0)
    ax.set_xlabel("Ateşleme derecesi (α)")
    ax.set_title(
        f"Kural Aktivasyonları (en yüksek {len(kurallar)} kural)",
        fontsize=12, fontweight="bold",
    )
    ax.grid(True, axis="x", alpha=0.3)

    for bar, deger, kural in zip(bars, degerler, kurallar):
        hedef = TERIM_BASLIK["kontrol"][kural.consequent]
        ax.text(
            min(deger + 0.02, 0.98),
            bar.get_y() + bar.get_height() / 2,
            f"{deger:.2f} → {hedef}",
            va="center", fontsize=8,
        )

    fig.tight_layout()
    return fig


# ----------------------------------------------------------------------
# UI
# ----------------------------------------------------------------------
def main() -> None:
    sistem = get_sistem()

    st.title(
        ":material/directions_car: Bulanık Mantık ile Adaptif Hız Kontrolü "
        "(Cruise Control)"
    )
    st.caption(
        "Mamdani tipi bulanık çıkarım • 4 giriş • 26 IF-THEN kural • "
        "Centroid durulaştırma"
    )

    # --- Sidebar: giriş değerleri ---
    st.sidebar.header(":material/tune: Araç ve Yol Durumu")
    st.sidebar.caption(
        "Slider'ları değiştirin — kontrol sinyali anlık güncellenir. "
        "Ayrıca 'Hesapla' butonuyla yenileyebilirsiniz."
    )

    hata = st.sidebar.slider(
        "Hız Hatası (km/h)  [hedef − mevcut]",
        min_value=-40.0,
        max_value=40.0,
        value=0.0,
        step=0.5,
        format="%+.1f km/h",
        help="Negatif: hedefin üzerindeyim (hızlıyım). Pozitif: hedefin altındayım (yavaşım).",
    )
    degisim = st.sidebar.slider(
        "Araç İvmesi (km/h/s)",
        min_value=-10.0,
        max_value=10.0,
        value=0.0,
        step=0.1,
        format="%+.1f",
        help="Pozitif: hızlanıyorum (gaz veya yokuş aşağı). Negatif: yavaşlıyorum (fren veya yokuş yukarı). 0: sabit hız.",
    )
    egim = st.sidebar.slider(
        "Yol Eğimi (%)",
        min_value=-15.0,
        max_value=15.0,
        value=0.0,
        step=0.5,
        format="%+.1f %%",
        help="Negatif: iniş. Pozitif: çıkış.",
    )
    yol = st.sidebar.slider(
        "Yol Durumu  (0=Kuru · 5=Islak · 10=Kaygan/Buzlu)",
        min_value=0.0,
        max_value=10.0,
        value=0.0,
        step=0.1,
    )

    st.sidebar.divider()
    hesapla = st.sidebar.button(
        "Hesapla",
        type="primary",
        use_container_width=True,
        icon=":material/refresh:",
    )
    st.sidebar.caption(
        f"Son hesaplama: hata={hata:+.1f} km/h · değişim={degisim:+.1f} · "
        f"eğim={egim:+.1f}% · yol={yol:.1f}"
    )

    if hesapla:
        st.toast("Hesaplama tamamlandı", icon=":material/check_circle:")

    # --- Hesaplama ---
    sonuc = sistem.hesapla(hata, degisim, egim, yol)

    # --- Sekmeler ---
    tab_sonuc, tab_uyelik, tab_kurallar = st.tabs(
        [
            ":material/speed: Sonuç",
            ":material/bar_chart: Üyelik Fonksiyonları",
            ":material/menu_book: Aktif Kurallar & Durulaştırma",
        ]
    )

    # ===== SONUÇ SEKMESİ =====
    with tab_sonuc:
        col1, col2, col3 = st.columns(3)
        col1.metric("Kontrol Sinyali", f"{sonuc.kontrol:+.2f} %")
        col2.metric("Eylem", sonuc.eylem)
        col3.metric("Aktif Kural", f"{len(sonuc.aktif_kurallar)} / 26")

        if sonuc.kontrol <= -55:
            st.error(f"**{sonuc.eylem}** — {sonuc.aciklama}")
        elif sonuc.kontrol <= -15:
            st.warning(f"**{sonuc.eylem}** — {sonuc.aciklama}")
        elif sonuc.kontrol < 15:
            st.info(f"**{sonuc.eylem}** — {sonuc.aciklama}")
        elif sonuc.kontrol < 55:
            st.success(f"**{sonuc.eylem}** — {sonuc.aciklama}")
        else:
            st.success(f"**{sonuc.eylem}** — {sonuc.aciklama}")

        st.pyplot(gauge_grafigi(sonuc.kontrol, sonuc.eylem))

        st.subheader(
            ":material/assignment: Girişlerin Bulanıklaştırma Tablosu"
        )
        with st.expander("Her giriş için terim üyelik dereceleri", expanded=False):
            for var in ("hata", "degisim", "egim", "yol"):
                degrees = sonuc.memberships[var]
                aktif_terimler = [
                    (TERIM_BASLIK[var][t], v)
                    for t, v in degrees.items()
                    if v > 1e-6
                ]
                if aktif_terimler:
                    parts = ", ".join(
                        f"**{name}** = {val:.3f}" for name, val in aktif_terimler
                    )
                    st.markdown(f"- **{VAR_BASLIK[var]}** → {parts}")
                else:
                    st.markdown(
                        f"- **{VAR_BASLIK[var]}** → (hiçbir terim aktif değil)"
                    )

    # ===== ÜYELİK FONKSİYONLARI SEKMESİ =====
    with tab_uyelik:
        st.markdown(
            "Her grafik, ilgili değişkenin tüm dilsel terimlerini "
            "(üyelik fonksiyonlarını) gösterir. **Kırmızı kesik çizgi** "
            "mevcut giriş değerini işaretler."
        )
        c1, c2 = st.columns(2)
        with c1:
            st.pyplot(uyelik_grafigi(sistem, "hata", hata))
            st.pyplot(uyelik_grafigi(sistem, "egim", egim))
        with c2:
            st.pyplot(uyelik_grafigi(sistem, "degisim", degisim))
            st.pyplot(uyelik_grafigi(sistem, "yol", yol))

        st.divider()
        st.pyplot(cikis_uyelik_grafigi(sistem, sonuc))

    # ===== AKTİF KURALLAR & DURULAŞTIRMA SEKMESİ =====
    with tab_kurallar:
        st.subheader(
            f":material/local_fire_department: Aktif Kurallar "
            f"({len(sonuc.aktif_kurallar)} adet)"
        )
        st.caption(
            "Ateşleme derecesine göre azalan sırada listelenmiştir. "
            "Kural ateşlemesi, antecedent terimlerinin üyelik derecelerinin "
            "**minimum** değeridir (AND için min t-normu)."
        )

        if not sonuc.aktif_kurallar:
            st.info("Hiçbir kural ateşlemedi — sistem varsayılan değer üretti.")
        else:
            st.pyplot(kural_atesleme_grafigi(sonuc))
            with st.expander("Kuralların tam metni (sırala: ateşleme ↓)"):
                for kural in sonuc.aktif_kurallar:
                    st.markdown(f"- {kural.metin()}")
                    st.progress(min(1.0, max(0.0, kural.firing)))

        st.divider()
        st.subheader(":material/balance: Durulaştırma — Centroid Yöntemi")
        st.markdown(
            "Aktif kuralların ürettiği çıkış kümeleri **max** ile birleştirilir, "
            "ardından **ağırlık merkezi (centroid)** formülüyle keskin (crisp) "
            "kontrol sinyali elde edilir:"
        )
        st.latex(
            r"\text{kontrol}^{*} = "
            r"\frac{\int \mu_{\text{agg}}(x)\cdot x\, dx}"
            r"{\int \mu_{\text{agg}}(x)\, dx}"
        )
        st.pyplot(durulastirma_grafigi(sistem, sonuc))


if __name__ == "__main__":
    main()
