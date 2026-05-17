"""
Bulanık Mantık Dönem Projesi — Adaptif Hız Kontrolü (Cruise Control)

Mamdani tipi bulanık çıkarım kullanır:
    1. Bulanıklaştırma — fuzz.interp_membership
    2. Kural değerlendirme — AND için min t-normu
    3. Çıkış kümesi agregasyonu — max s-normu
    4. Durulaştırma — centroid (ağırlık merkezi)

Problem: Aracın hedef hızdan sapmasını yol koşulları altında düzelten bir
adaptif cruise control. Çıkış sinyali işaretlidir:
    + (pozitif)  → gaz pedalı %
    -  (negatif) → fren pedalı %
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import skfuzzy as fuzz


VAR_BASLIK = {
    "hata": "Hız Hatası (km/h)            [hedef − mevcut]",
    "degisim": "Araç İvmesi (km/h/s)      [+: hızlanıyor  −: yavaşlıyor]",
    "egim": "Yol Eğimi (%)",
    "yol": "Yol Durumu (0=Kuru · 10=Kaygan)",
    "kontrol": "Kontrol Sinyali (%) [−: Fren  +: Gaz]",
}

TERIM_BASLIK = {
    "hata": {
        "cok_negatif": "Çok Negatif (Çok Hızlıyım)",
        "negatif": "Negatif (Hızlıyım)",
        "sifir": "Sıfır (Hedefte)",
        "pozitif": "Pozitif (Yavaşım)",
        "cok_pozitif": "Çok Pozitif (Çok Yavaşım)",
    },
    "degisim": {
        "dusuyor": "Yavaşlıyor (İvme −)",
        "sabit": "Sabit Hız",
        "artiyor": "Hızlanıyor (İvme +)",
    },
    "egim": {
        "dik_inis": "Dik İniş",
        "hafif_inis": "Hafif İniş",
        "duz": "Düz",
        "hafif_cikis": "Hafif Çıkış",
        "dik_cikis": "Dik Çıkış",
    },
    "yol": {
        "kuru": "Kuru",
        "islak": "Islak",
        "kaygan": "Kaygan / Buzlu",
    },
    "kontrol": {
        "cok_negatif": "Sert Fren",
        "negatif": "Hafif Fren",
        "sifir": "Nötr",
        "pozitif": "Hafif Gaz",
        "cok_pozitif": "Tam Gaz",
    },
}


@dataclass
class AktifKural:
    idx: int
    antecedents: list[tuple[str, str]]
    consequent: str
    firing: float

    def metin(self) -> str:
        kisa_ad = {
            "hata": "Hata",
            "degisim": "İvme",
            "egim": "Eğim",
            "yol": "Yol",
        }
        parts = [
            f"{kisa_ad[v]} = {TERIM_BASLIK[v][t]}" for v, t in self.antecedents
        ]
        return (
            f"R{self.idx}: EĞER {' VE '.join(parts)} "
            f"İSE Kontrol = {TERIM_BASLIK['kontrol'][self.consequent]} "
            f"(ateşleme: {self.firing:.3f})"
        )


@dataclass
class HesapSonucu:
    kontrol: float
    eylem: str
    aciklama: str
    aktif_kurallar: list[AktifKural]
    aggregated: np.ndarray
    consequent_firings: dict[str, float]
    memberships: dict[str, dict[str, float]]


class HizKontrolSistemi:
    """Adaptif cruise control için Mamdani bulanık kontrolcüsü."""

    def __init__(self) -> None:
        self.universe = {
            "hata": np.arange(-40, 40.5, 0.5, dtype=float),
            "degisim": np.arange(-10, 10.05, 0.05, dtype=float),
            "egim": np.arange(-15, 15.1, 0.1, dtype=float),
            "yol": np.arange(0, 10.05, 0.05, dtype=float),
            "kontrol": np.arange(-100, 100.5, 0.5, dtype=float),
        }
        self.mf = self._uyelik_fonksiyonlari()
        self.kural_tabani = self._kural_tabani()

    # ------------------------------------------------------------------
    # Üyelik fonksiyonları
    # ------------------------------------------------------------------
    def _uyelik_fonksiyonlari(self) -> dict[str, dict[str, np.ndarray]]:
        u = self.universe
        return {
            "hata": {
                "cok_negatif": fuzz.trapmf(u["hata"], [-40, -40, -25, -10]),
                "negatif": fuzz.trimf(u["hata"], [-15, -7, 0]),
                "sifir": fuzz.trimf(u["hata"], [-5, 0, 5]),
                "pozitif": fuzz.trimf(u["hata"], [0, 7, 15]),
                "cok_pozitif": fuzz.trapmf(u["hata"], [10, 25, 40, 40]),
            },
            "degisim": {
                "dusuyor": fuzz.trapmf(u["degisim"], [-10, -10, -3, 0]),
                "sabit": fuzz.trimf(u["degisim"], [-2, 0, 2]),
                "artiyor": fuzz.trapmf(u["degisim"], [0, 3, 10, 10]),
            },
            "egim": {
                "dik_inis": fuzz.trapmf(u["egim"], [-15, -15, -10, -5]),
                "hafif_inis": fuzz.trimf(u["egim"], [-8, -4, 0]),
                "duz": fuzz.trimf(u["egim"], [-2, 0, 2]),
                "hafif_cikis": fuzz.trimf(u["egim"], [0, 4, 8]),
                "dik_cikis": fuzz.trapmf(u["egim"], [5, 10, 15, 15]),
            },
            "yol": {
                "kuru": fuzz.trapmf(u["yol"], [0, 0, 2, 4]),
                "islak": fuzz.trimf(u["yol"], [3, 5, 7]),
                "kaygan": fuzz.trapmf(u["yol"], [6, 8, 10, 10]),
            },
            "kontrol": {
                "cok_negatif": fuzz.trapmf(u["kontrol"], [-100, -100, -70, -40]),
                "negatif": fuzz.trimf(u["kontrol"], [-60, -30, 0]),
                "sifir": fuzz.trimf(u["kontrol"], [-15, 0, 15]),
                "pozitif": fuzz.trimf(u["kontrol"], [0, 30, 60]),
                "cok_pozitif": fuzz.trapmf(u["kontrol"], [40, 70, 100, 100]),
            },
        }

    # ------------------------------------------------------------------
    # Kural tabanı — 26 IF-THEN kuralı (ödev şartı: en az 15)
    # ------------------------------------------------------------------
    def _kural_tabani(self) -> list[tuple[list[tuple[str, str]], str]]:
        return [
            # --- SERT FREN (çok_negatif) ---
            ([("hata", "cok_negatif"), ("yol", "kuru")], "cok_negatif"),
            ([("hata", "cok_negatif"), ("egim", "dik_inis")], "cok_negatif"),
            ([("hata", "negatif"), ("degisim", "artiyor"), ("egim", "dik_inis")], "cok_negatif"),
            # --- HAFİF FREN (negatif) ---
            ([("hata", "negatif"), ("yol", "kuru")], "negatif"),
            ([("hata", "cok_negatif"), ("yol", "kaygan")], "negatif"),
            ([("hata", "sifir"), ("egim", "dik_inis")], "negatif"),
            ([("hata", "sifir"), ("degisim", "artiyor"), ("egim", "hafif_inis")], "negatif"),
            ([("hata", "negatif"), ("degisim", "sabit")], "negatif"),
            ([("yol", "kaygan"), ("degisim", "artiyor")], "negatif"),
            ([("egim", "dik_inis"), ("yol", "kaygan")], "negatif"),
            # --- NÖTR (sifir) ---
            ([("hata", "sifir"), ("degisim", "sabit"), ("egim", "duz")], "sifir"),
            ([("hata", "sifir"), ("yol", "kaygan"), ("egim", "duz")], "sifir"),
            ([("hata", "sifir"), ("egim", "hafif_inis"), ("degisim", "sabit")], "sifir"),
            ([("hata", "negatif"), ("degisim", "dusuyor")], "sifir"),
            # --- HAFİF GAZ (pozitif) ---
            ([("hata", "pozitif"), ("yol", "kuru")], "pozitif"),
            ([("hata", "sifir"), ("egim", "hafif_cikis")], "pozitif"),
            ([("hata", "sifir"), ("egim", "dik_cikis"), ("yol", "kaygan")], "pozitif"),
            ([("hata", "pozitif"), ("degisim", "dusuyor")], "pozitif"),
            ([("hata", "cok_pozitif"), ("yol", "kaygan")], "pozitif"),
            ([("hata", "cok_pozitif"), ("egim", "dik_inis")], "pozitif"),
            # --- TAM GAZ (cok_pozitif) ---
            ([("hata", "cok_pozitif"), ("yol", "kuru")], "cok_pozitif"),
            ([("hata", "cok_pozitif"), ("egim", "dik_cikis")], "cok_pozitif"),
            ([("hata", "pozitif"), ("egim", "dik_cikis"), ("yol", "kuru")], "cok_pozitif"),
            ([("hata", "cok_pozitif"), ("degisim", "artiyor")], "cok_pozitif"),
            ([("hata", "pozitif"), ("degisim", "artiyor"), ("egim", "hafif_cikis")], "cok_pozitif"),
            ([("hata", "sifir"), ("egim", "dik_cikis"), ("yol", "kuru")], "cok_pozitif"),
        ]

    # ------------------------------------------------------------------
    # Ana hesaplama
    # ------------------------------------------------------------------
    def hesapla(
        self,
        hata: float,
        degisim: float,
        egim: float,
        yol: float,
    ) -> HesapSonucu:
        inputs = {
            "hata": float(hata),
            "degisim": float(degisim),
            "egim": float(egim),
            "yol": float(yol),
        }

        # 1) Bulanıklaştırma
        memberships: dict[str, dict[str, float]] = {}
        for var, val in inputs.items():
            memberships[var] = {
                term: float(fuzz.interp_membership(self.universe[var], mf, val))
                for term, mf in self.mf[var].items()
            }

        # 2) Kural değerlendirme — AND için min
        aktif: list[AktifKural] = []
        consequent_firings: dict[str, float] = {
            term: 0.0 for term in self.mf["kontrol"]
        }
        for i, (antecedents, conseq) in enumerate(self.kural_tabani, start=1):
            firing = min(memberships[v][t] for v, t in antecedents)
            if firing > 1e-9:
                aktif.append(
                    AktifKural(
                        idx=i,
                        antecedents=antecedents,
                        consequent=conseq,
                        firing=firing,
                    )
                )
            if firing > consequent_firings[conseq]:
                consequent_firings[conseq] = firing

        # 3) Agregasyon — max-min Mamdani
        agg = np.zeros_like(self.universe["kontrol"], dtype=float)
        for term, firing in consequent_firings.items():
            clipped = np.fmin(firing, self.mf["kontrol"][term])
            agg = np.fmax(agg, clipped)

        # 4) Durulaştırma — centroid
        if agg.sum() < 1e-9:
            kontrol = 0.0
        else:
            kontrol = float(fuzz.defuzz(self.universe["kontrol"], agg, "centroid"))

        aktif.sort(key=lambda k: k.firing, reverse=True)

        return HesapSonucu(
            kontrol=kontrol,
            eylem=self._eylem(kontrol),
            aciklama=self._aciklama(kontrol),
            aktif_kurallar=aktif,
            aggregated=agg,
            consequent_firings=consequent_firings,
            memberships=memberships,
        )

    # ------------------------------------------------------------------
    # Yorumlama
    # ------------------------------------------------------------------
    @staticmethod
    def _eylem(kontrol: float) -> str:
        if kontrol <= -55:
            return "SERT FREN"
        if kontrol <= -15:
            return "HAFİF FREN"
        if kontrol < 15:
            return "NÖTR"
        if kontrol < 55:
            return "HAFİF GAZ"
        return "TAM GAZ"

    @staticmethod
    def _aciklama(kontrol: float) -> str:
        if kontrol <= -55:
            return f"Fren pedalına %{abs(kontrol):.0f} bas — acil yavaşlama."
        if kontrol <= -15:
            return f"Fren pedalına %{abs(kontrol):.0f} bas — kontrollü yavaşlama."
        if kontrol < 15:
            return "Hız hedeftedir — pedallara müdahale yok."
        if kontrol < 55:
            return f"Gaz pedalına %{kontrol:.0f} bas — hafif hızlanma."
        return f"Gaz pedalına %{kontrol:.0f} bas — tam hızlanma."


if __name__ == "__main__":
    sistem = HizKontrolSistemi()
    # Sabit hız korunuyor (hedefte, düz, kuru yol)
    s = sistem.hesapla(hata=0, degisim=0, egim=0, yol=0)
    print(f"Kontrol sinyali: {s.kontrol:+.2f}")
    print(f"Eylem          : {s.eylem}")
    print(f"Açıklama       : {s.aciklama}")
    print(f"Aktif kural    : {len(s.aktif_kurallar)}")
    for k in s.aktif_kurallar[:3]:
        print(" -", k.metin())
