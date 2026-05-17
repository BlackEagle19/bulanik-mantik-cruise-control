"""
Test senaryoları — Adaptif Hız Kontrolü bulanık sistemi.

Çalıştırmak için:
    python test_scenarios.py

Çıktı: terminal tablosu, test_sonuclari.csv ve test_sonuclari.png.
"""

from __future__ import annotations

import matplotlib
import matplotlib.pyplot as plt
import pandas as pd

from fuzzy_controller import HizKontrolSistemi

matplotlib.rcParams["font.family"] = "DejaVu Sans"
matplotlib.rcParams["axes.unicode_minus"] = False


SENARYOLAR = [
    {
        "ad": "İdeal seyir",
        "aciklama": "Hedef hızda, düz ve kuru yol",
        "hata": 0.0,
        "degisim": 0.0,
        "egim": 0.0,
        "yol": 0.0,
        "beklenen_eylem": "NÖTR",
    },
    {
        "ad": "Yokuş başı",
        "aciklama": "Yokuşa girdim, hız düşüyor",
        "hata": 6.0,
        "degisim": -2.0,
        "egim": 10.0,
        "yol": 1.0,
        "beklenen_eylem": "TAM GAZ",
    },
    {
        "ad": "Yokuş aşağı kayış",
        "aciklama": "Hızlıyım ve hızlanmaya devam ediyorum, dik iniş",
        "hata": -15.0,
        "degisim": 3.0,
        "egim": -10.0,
        "yol": 1.0,
        "beklenen_eylem": "SERT FREN",
    },
    {
        "ad": "Acil yavaşlama (kuru yol)",
        "aciklama": "Önümüze araç çıktı, kuru yol",
        "hata": -25.0,
        "degisim": 3.0,
        "egim": 0.0,
        "yol": 1.0,
        "beklenen_eylem": "SERT FREN",
    },
    {
        "ad": "Buzlu yolda acil yavaşlama",
        "aciklama": "Aynı durum ama yol kaygan — savrulmayı önle",
        "hata": -25.0,
        "degisim": 3.0,
        "egim": 0.0,
        "yol": 9.0,
        "beklenen_eylem": "HAFİF FREN",
    },
    {
        "ad": "Otoyola çıktım (hız limiti arttı)",
        "aciklama": "Hedef hız yükseldi, hızlanma gerekli",
        "hata": 20.0,
        "degisim": 0.0,
        "egim": 0.0,
        "yol": 0.0,
        "beklenen_eylem": "TAM GAZ",
    },
]


def _grafik_kaydet(df: pd.DataFrame, yol_dosyasi: str = "test_sonuclari.png") -> None:
    bant_renkleri = [
        (-100, -55, "#b22222", "Sert Fren"),
        (-55, -15, "#ff8c00", "Hafif Fren"),
        (-15, 15, "#ffd700", "Nötr"),
        (15, 55, "#9acd32", "Hafif Gaz"),
        (55, 100, "#2ca02c", "Tam Gaz"),
    ]

    def bar_rengi(kontrol: float) -> str:
        for a, b, renk, _ in bant_renkleri:
            if a <= kontrol < b:
                return renk
        return bant_renkleri[-1][2]

    fig, ax = plt.subplots(figsize=(11, 5.5))
    for a, b, renk, _ in bant_renkleri:
        ax.axhspan(a, b, color=renk, alpha=0.12)
    ax.axhline(0, color="black", linewidth=0.6)

    x = range(len(df))
    degerler = df["Kontrol"].tolist()
    renkler = [bar_rengi(v) for v in degerler]
    bars = ax.bar(x, degerler, color=renkler, edgecolor="black", linewidth=0.8)

    for bar, deger, eylem in zip(bars, degerler, df["Eylem"].tolist()):
        offset = 4 if deger >= 0 else -8
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            deger + offset,
            f"{deger:+.1f}\n{eylem}",
            ha="center",
            va="bottom" if deger >= 0 else "top",
            fontsize=8,
            fontweight="bold",
        )

    ax.set_xticks(list(x))
    ax.set_xticklabels(df["Senaryo"].tolist(), rotation=20, ha="right")
    ax.set_ylim(-110, 110)
    ax.set_ylabel("Kontrol Sinyali (%)  [−: Fren  +: Gaz]")
    ax.set_title(
        "Senaryo Test Sonuçları — Bulanık Cruise Control",
        fontsize=13, fontweight="bold",
    )
    ax.grid(True, axis="y", alpha=0.3)

    bant_etiketleri = ["Sert Fren", "Hafif Fren", "Nötr", "Hafif Gaz", "Tam Gaz"]
    for (a, b, _, _), etiket in zip(bant_renkleri, bant_etiketleri):
        ax.text(
            len(df) - 0.4, (a + b) / 2, etiket,
            ha="left", va="center", fontsize=8, alpha=0.6,
        )

    fig.tight_layout()
    fig.savefig(yol_dosyasi, dpi=130, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    sistem = HizKontrolSistemi()
    satirlar = []
    for s in SENARYOLAR:
        sonuc = sistem.hesapla(
            hata=s["hata"],
            degisim=s["degisim"],
            egim=s["egim"],
            yol=s["yol"],
        )
        satirlar.append(
            {
                "Senaryo": s["ad"],
                "Hata": s["hata"],
                "Değişim": s["degisim"],
                "Eğim %": s["egim"],
                "Yol": s["yol"],
                "Kontrol": round(sonuc.kontrol, 2),
                "Eylem": sonuc.eylem,
                "Açıklama": sonuc.aciklama,
                "Beklenen": s["beklenen_eylem"],
                "Eşleşti?": "BAŞARILI" if sonuc.eylem == s["beklenen_eylem"] else "HATALI",
                "Aktif kural": len(sonuc.aktif_kurallar),
            }
        )

    df = pd.DataFrame(satirlar)
    print("\n" + "=" * 110)
    print(" BULANIK CRUISE CONTROL — SENARYO TESTLERİ ".center(110, "="))
    print("=" * 110 + "\n")
    print(df.to_string(index=False))
    print()

    basari = (df["Eşleşti?"] == "BAŞARILI").sum()
    print(f"Beklenen eylemle eşleşen senaryo: {basari}/{len(df)}")
    print()

    csv_yolu = "test_sonuclari.csv"
    df.to_csv(csv_yolu, index=False, encoding="utf-8-sig")
    print(f"Sonuçlar '{csv_yolu}' dosyasına kaydedildi.")

    _grafik_kaydet(df)
    print("Grafik 'test_sonuclari.png' dosyasına kaydedildi.")

    # En güçlü kuralları yazdır
    print("\n" + "-" * 110)
    print(" Her senaryoda en yüksek ateşlemeli 3 kural ".center(110, "-"))
    print("-" * 110)
    for s in SENARYOLAR:
        sonuc = sistem.hesapla(
            hata=s["hata"],
            degisim=s["degisim"],
            egim=s["egim"],
            yol=s["yol"],
        )
        print(
            f"\n>> {s['ad']}  "
            f"(kontrol={sonuc.kontrol:+.2f}, {sonuc.eylem})"
        )
        for kural in sonuc.aktif_kurallar[:3]:
            print(f"    {kural.metin()}")


if __name__ == "__main__":
    main()
