# Bulanık Mantık ile Adaptif Hız Kontrolü (Cruise Control)

Bulanık Mantık dersi dönem projesi. **Mamdani tipi** bulanık çıkarım sistemi; **4 giriş + 1 çıkış**, **26 IF-THEN kuralı** ve **centroid** durulaştırma ile aracın gaz/fren pedalı için anlık kontrol sinyali üretir. Interaktif arayüz **Streamlit** ile sunulmaktadır.

> Detaylı proje raporu için: [**RAPOR.md**](RAPOR.md)

---

## Proje Özeti

| | |
|---|---|
| Problem | Bir aracın hedef hızını çevresel koşullar altında koruması (cruise control) |
| Giriş değişkenleri | Hız Hatası, Araç İvmesi, Yol Eğimi, Yol Durumu |
| Çıkış | Kontrol Sinyali (−100 .. +100). **Negatif = Fren %**, **Pozitif = Gaz %** |
| Çıkarım | Mamdani (min t-norm, max s-norm) |
| Durulaştırma | Centroid (ağırlık merkezi) |
| Kural sayısı | **26** (ödev şartı: ≥15) |
| Arayüz | Streamlit (slider'lar, anlık grafik) |

---

## Kurulum

Python 3.9+ önerilir.

```bash
# 1) (İsteğe bağlı) sanal ortam
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# 2) Bağımlılıkları kur
pip install -r requirements.txt
```

---

## Kullanım

### Interaktif arayüz (Streamlit)

```bash
streamlit run app.py
```

Tarayıcıda otomatik açılır (`http://localhost:8501`). Sidebar'daki 4 slider'ı oynatarak gaz/fren sinyalini anlık görebilirsiniz. Üç sekme vardır:

| Sekme | İçerik |
|---|---|
| **Sonuç** | Kontrol sinyali (+ gaz / − fren), eylem, açıklama, gauge |
| **Üyelik Fonksiyonları** | 4 giriş + 1 çıkış için tüm dilsel terimlerin grafiği (mevcut değer kırmızı çizgi) |
| **Aktif Kurallar & Durulaştırma** | Ateşleyen kuralların bar chart'ı ve centroid grafiği |

### Otomatik senaryo testleri

```bash
python test_scenarios.py
```

6 farklı sürüş senaryosu için sonuçları tablo halinde terminale basar, `test_sonuclari.csv` dosyasına kaydeder ve `test_sonuclari.png` grafiğini üretir.

### Hızlı duman testi

```bash
python fuzzy_controller.py
```

Sabit hız (hedefte, düz yol) durumunu test eder — beklenen sonuç: kontrol sinyali ≈ 0 (NÖTR).

---

## Dosya Yapısı

```
bulanik-mantik-cruise-control/
├── fuzzy_controller.py     # Bulanık sistem — üyelik fn, 26 kural, çıkarım, durulaştırma
├── app.py                  # Streamlit arayüzü — 4 slider, 3 sekme, grafikler
├── test_scenarios.py       # 6 sürüş senaryosu (tablo + CSV + PNG)
├── requirements.txt        # Python bağımlılıkları
├── README.md               # Bu dosya
├── RAPOR.md                # Detaylı proje raporu (Türkçe, ödev formatında)
├── .gitignore
├── test_sonuclari.csv      # Test çıktısı CSV (test_scenarios.py çalıştırılınca oluşur)
└── test_sonuclari.png      # Test çıktısı grafik (test_scenarios.py çalıştırılınca oluşur)
```

---

## Nasıl Çalışır? (Özet)

```
Crisp Giriş         Bulanıklaştırma         Kural Ateşleme        Agregasyon          Durulaştırma
──────────          ───────────────         ──────────────        ──────────          ─────────────
hata=+6        →    Pozitif=0.857     →    R15 firing=0.857   →   Max-min        →    Centroid
ivme=−2             Yavaşlıyor=0.667        R23 firing=0.857       agregasyon          kontrol = +56.9
eğim=+10            Dik Çıkış=1.0           R26 firing=1.0
yol=1               Kuru=1.0
                                                                                  Eylem: TAM GAZ
```

Daha detaylı matematik ve sistem mimarisi için → [RAPOR.md, Bölüm 2](RAPOR.md#2-sistem-tasarımı)

---

## Kullanılan Kütüphaneler

`scikit-fuzzy` · `numpy` · `scipy` · `matplotlib` · `streamlit` · `pandas` · `networkx`

---

## Ödev Gereksinimleri Karşılama Tablosu

| # | Gereksinim | Karşılama |
|---|---|---|
| 1 | ≥3 giriş değişkeni | Evet — 4 giriş |
| 2 | ≥3 dilsel tanımlama / değişken | Evet — 3–5 terim / değişken |
| 3 | ≥15 IF-THEN kuralı | Evet — 26 kural |
| 4 | Centroid durulaştırma | Evet |
| 5 | Slider ile giriş alma | Evet — 4 slider (Streamlit sidebar) |
| 6 | Üyelik fonksiyonu grafikleri | Evet — tüm 5 değişken |
| 7 | Aktif kural listesi | Evet — ateşleme dereceleriyle (bar chart + metin) |
| 8 | Sayısal + grafiksel çıkış | Evet — metric + gauge + centroid grafiği |
| 9 | "Hesapla" butonu | Evet — sidebar'da; slider değişikliklerinde otomatik güncellenir |
| 10 | Test senaryoları + tablo | Evet — 6 senaryo, %100 başarı |

---

## Lisans

Bu çalışma akademik amaçlıdır. Eğitim/öğretim amacıyla serbestçe incelenebilir, çalıştırılabilir.

---

*Bulanık Mantık Dersi — Dönem Projesi · Nihal Kemer (22430070004) · Bilişim Sistemleri ve Teknolojileri · Mayıs 2026*
