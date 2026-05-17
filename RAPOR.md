# Bulanık Mantık Dönem Projesi — Adaptif Hız Kontrolü (Cruise Control)

**Öğrenci:** Nihal Kemer
**Öğrenci Numarası:** 22430070004
**Bölüm:** Bilişim Sistemleri ve Teknolojileri
**Ders:** Bulanık Mantık
**Proje Türü:** Bireysel Dönem Projesi
**Tarih:** Mayıs 2026
**Teslim Tarihi:** 21.05.2026
**Programlama Dili / Kütüphaneler:** Python · scikit-fuzzy · NumPy · Matplotlib · Streamlit · Pandas

---

## İçindekiler

1. [Giriş ve Problem Tanımı](#1-giriş-ve-problem-tanımı)
2. [Sistem Tasarımı](#2-sistem-tasarımı)
3. [Uygulama Detayları](#3-uygulama-detayları)
4. [Test Sonuçları ve Analiz](#4-test-sonuçları-ve-analiz)
5. [Sonuç ve Değerlendirme](#5-sonuç-ve-değerlendirme)
6. [Kaynakça](#6-kaynakça)

---

## 1. Giriş ve Problem Tanımı

### 1.1 Bulanık Mantığa Kısa Giriş

Klasik (Boolean) mantıkta her önerme `0` veya `1` değerini alır; gerçek hayatta ise "yüksek hız", "ıslak yol", "dik çıkış" gibi kavramların keskin sınırları yoktur. **Lotfi A. Zadeh**, 1965'teki *Fuzzy Sets* makalesinde, bir öğenin bir kümeye üyeliğinin `[0,1]` aralığında reel bir sayı olabileceği **bulanık küme** kavramını ortaya attı. **Ebrahim H. Mamdani**, 1975'te bu fikri buhar makinesi kontrolüne uyguladı ve günümüzde de en yaygın kullanılan **bulanık kontrolcü** yapısını önerdi:

```
   Giriş  →  Bulanıklaştırma  →  Kural Değerlendirme  →  Agregasyon  →  Durulaştırma  →  Çıkış
   (crisp)     (membership)         (min/max)              (max)         (centroid)       (crisp)
```

### 1.2 Problem: Adaptif Cruise Control

**Senaryo.** Modern bir aracın **sabit hız sabitleme (cruise control)** sistemi düşünülsün. Sürücü hedef bir hız belirler (örn. 110 km/h); araç bu hızı korumaya çalışırken yol koşulları sürekli değişir: yokuş, iniş, ıslak/buzlu zemin. Klasik **PID denetleyici**, aracın hızını bir sayısal hata sinyali ($e = v_{\text{hedef}} - v_{\text{mevcut}}$) üzerinden düzeltir; ancak:

- PID'in kazanç (gain) parametreleri tek bir çalışma noktası için ayarlanır; eğim/yol durumu değişince adapte olamaz.
- PID, "kaygan yolda sert frene basma" gibi **uzman tarzı güvenlik mantığını** doğrudan ifade edemez.
- Yumuşak, sürücüye doğal hissettiren kontrol için ekstra ayar gerekir.

**Bulanık kontrolün katkısı.** Bulanık mantık, "hata büyükse ve yol kaygansa, freni *yumuşat*" gibi **dilsel** kuralları doğrudan kodlamaya imkân tanır. Birden çok kural eş zamanlı kısmi olarak ateşler ve sonuçları yumuşak biçimde birleşir; böylece tek bir kazanç ayarlamadan tüm rejim koşullarında makul davranış elde edilir.

### 1.3 Giriş ve Çıkış Değişkenleri

| Tür | Değişken | Birim | Aralık | Anlamı |
|---|---|---|---|---|
| Giriş | Hız Hatası | km/h | −40 .. +40 | hedef − mevcut. Negatif → hızlıyım, pozitif → yavaşım |
| Giriş | Araç İvmesi | km/h/s | −10 .. +10 | Pozitif → hızlanıyor, negatif → yavaşlıyor |
| Giriş | Yol Eğimi | % | −15 .. +15 | Negatif → iniş, pozitif → çıkış |
| Giriş | Yol Durumu | indeks | 0 .. 10 | 0 → kuru, 5 → ıslak, 10 → buzlu/kaygan |
| Çıkış | Kontrol Sinyali | % | −100 .. +100 | **Negatif → fren %**, **pozitif → gaz %** |

Çıkışın eyleme çevrilmesi:

| Kontrol | Eylem | Açıklama |
|---|---|---|
| < −55 | SERT FREN | Acil yavaşlama |
| −55 .. −15 | HAFİF FREN | Kontrollü yavaşlama |
| −15 .. +15 | NÖTR | Pedal müdahalesi yok |
| +15 .. +55 | HAFİF GAZ | Hafif hızlanma |
| > +55 | TAM GAZ | Tam hızlanma |

### 1.4 Bulanık Mantığın Bu Probleme Uygunluğu

- **Çok değişkenli, doğrusal olmayan etkileşim.** Karar 4 farklı sinyalin çapraz etkileşimine bağlı (örn. eğim aracın doğal hızlanmasını/yavaşlamasını değiştirir; yol durumu fren kapasitesini sınırlar).
- **Uzman bilgisi var.** Sürücüler "buzlu yolda ani fren = savrulma" gibi mantığı kolayca ifade eder. Bulanık kurallar bu bilgiyi olduğu gibi kodlar.
- **Yumuşak çıkış istenir.** Gaz/fren pedalı keskin atlamalar yerine sürekli, yumuşak değişim istenir — bulanık mantığın doğal davranışı.
- **Açıklanabilirlik.** ADAS (Advanced Driver Assistance) sistemleri, sertifikasyon için **açıklanabilir** karar mantığı tercih eder. Hangi kural neden ateşledi, doğrudan görülebilir.

---

## 2. Sistem Tasarımı

### 2.1 Dilsel Değişkenler ve Üyelik Fonksiyonları

Tüm değişkenlerde üçgen (`trimf`) ve uçlarda yamuk (`trapmf`) üyelik fonksiyonları kullanıldı.

#### 2.1.1 Hız Hatası — 5 terim (km/h)
| Terim | Tip | Parametreler |
|---|---|---|
| Çok Negatif (Çok Hızlıyım) | trapmf | [−40, −40, −25, −10] |
| Negatif (Hızlıyım) | trimf | [−15, −7, 0] |
| Sıfır (Hedefte) | trimf | [−5, 0, 5] |
| Pozitif (Yavaşım) | trimf | [0, 7, 15] |
| Çok Pozitif (Çok Yavaşım) | trapmf | [10, 25, 40, 40] |

#### 2.1.2 Araç İvmesi — 3 terim (km/h/s)
| Terim | Tip | Parametreler |
|---|---|---|
| Yavaşlıyor (İvme −) | trapmf | [−10, −10, −3, 0] |
| Sabit Hız | trimf | [−2, 0, 2] |
| Hızlanıyor (İvme +) | trapmf | [0, 3, 10, 10] |

#### 2.1.3 Yol Eğimi — 5 terim (%)
| Terim | Tip | Parametreler |
|---|---|---|
| Dik İniş | trapmf | [−15, −15, −10, −5] |
| Hafif İniş | trimf | [−8, −4, 0] |
| Düz | trimf | [−2, 0, 2] |
| Hafif Çıkış | trimf | [0, 4, 8] |
| Dik Çıkış | trapmf | [5, 10, 15, 15] |

#### 2.1.4 Yol Durumu — 3 terim (0-10 indeks)
| Terim | Tip | Parametreler |
|---|---|---|
| Kuru | trapmf | [0, 0, 2, 4] |
| Islak | trimf | [3, 5, 7] |
| Kaygan / Buzlu | trapmf | [6, 8, 10, 10] |

#### 2.1.5 Kontrol Sinyali — Çıkış (5 terim, %)
| Terim | Tip | Parametreler |
|---|---|---|
| Sert Fren | trapmf | [−100, −100, −70, −40] |
| Hafif Fren | trimf | [−60, −30, 0] |
| Nötr | trimf | [−15, 0, 15] |
| Hafif Gaz | trimf | [0, 30, 60] |
| Tam Gaz | trapmf | [40, 70, 100, 100] |

> Tüm üyelik fonksiyonları, Streamlit arayüzünün **"Üyelik Fonksiyonları"** sekmesinde anlık olarak görüntülenir.

### 2.2 Kural Tabanı (26 IF-THEN kuralı)

Ödevin asgari koşulu 15 kural olmakla birlikte, 4 giriş × 3–5 terim kombinasyonlarının ana rejimlerini sağlam kapsamak için **26 kural** yazıldı. Çıkış kategorisine göre dağılım:

| Grup | Kural No |
|---|---|
| SERT FREN (cok_negatif) | R1, R2, R3 |
| HAFİF FREN (negatif) | R4 – R10 |
| NÖTR (sifir) | R11 – R14 |
| HAFİF GAZ (pozitif) | R15 – R20 |
| TAM GAZ (cok_pozitif) | R21 – R26 |

**Karakter örnekleri:**

```text
R1 : EĞER Hata = Çok Negatif (Çok Hızlıyım) VE Yol = Kuru
     İSE Kontrol = Sert Fren

R3 : EĞER Hata = Negatif VE İvme = Hızlanıyor VE Eğim = Dik İniş
     İSE Kontrol = Sert Fren     (yol aşağı kayıyor — tehlike)

R5 : EĞER Hata = Çok Negatif VE Yol = Kaygan
     İSE Kontrol = Hafif Fren    (savrulmayı önle — sert basma)

R11: EĞER Hata = Sıfır VE İvme = Sabit VE Eğim = Düz
     İSE Kontrol = Nötr           (ideal seyir hâli)

R22: EĞER Hata = Çok Pozitif VE Eğim = Dik Çıkış
     İSE Kontrol = Tam Gaz        (yokuşa karşı çok yavaş)
```

Tüm 26 kural [`fuzzy_controller.py`](fuzzy_controller.py) içindeki `_kural_tabani` metodunda listelenmiştir. Tüm kurallarda **AND** bağlacı + **min** t-normu kullanılmıştır (Mamdani standardı).

### 2.3 Çıkarım Motoru — Mamdani

Klasik dört adımlı şema:

1. **Bulanıklaştırma.** Crisp girişler, ilgili evrendeki tüm dilsel terimler için üyelik derecelerine çevrilir (`fuzz.interp_membership`).
2. **Kural ateşleme (Implication).** Her kuralın doğruluk derecesi:
   $$\alpha_k = \min\bigl(\mu_{A_1}(x_1),\;\mu_{A_2}(x_2),\;\ldots\bigr)$$
3. **Clip + Agregasyon.** Her çıkış terimi $C_t$ için, o terime yönelen kuralların maksimum ateşlemesi alınır ve $C_t$'nin üyelik fonksiyonu bu seviyede tepeden kesilir:
   $$\mu_{\text{agg}}(y) = \max_{t} \bigl(\min(\alpha_t^{\max},\;\mu_{C_t}(y))\bigr)$$
4. **Durulaştırma.** Aşağıda anlatılan centroid.

### 2.4 Durulaştırma — Ağırlık Merkezi (Centroid)

Ödev gereği centroid kullanıldı:

$$
\text{kontrol}^{*} = \frac{\displaystyle\int \mu_{\text{agg}}(y)\cdot y\,dy}{\displaystyle\int \mu_{\text{agg}}(y)\,dy}
$$

`scikit-fuzzy`'nin `fuzz.defuzz(universe, agg, 'centroid')` fonksiyonu trapezoidal kuralla bu integralleri sayısal olarak çözer. Çıkış evreni `−100..+100` aralığında olduğu için sonuç **işaretli** bir sayıdır: negatif → fren, pozitif → gaz.

### 2.5 Sistem Mimarisi

```
+---------------------------------------+
|         Streamlit Arayüzü             |
|  (4 slider → giriş, sekmeli görünüm)  |
+---------------------------------------+
                  |
                  v
+---------------------------------------+
|        HizKontrolSistemi              |
|  - _uyelik_fonksiyonlari()            |
|  - _kural_tabani()                    |
|  - hesapla()  ←  Mamdani 4 adımı      |
+---------------------------------------+
                  |
                  v
+---------------------------------------+
|         HesapSonucu (DTO)             |
|  kontrol, eylem, açıklama,            |
|  aktif_kurallar, aggregated, ...      |
+---------------------------------------+
                  |
                  v
+---------------------------------------+
|  Görselleştirme (Matplotlib)          |
|  - Üyelik fonksiyonu grafikleri       |
|  - Gauge (gaz/fren bantları)          |
|  - Kural aktivasyon bar chart         |
|  - Durulaştırma grafiği + centroid    |
+---------------------------------------+
```

---

## 3. Uygulama Detayları

### 3.1 Klasör Yapısı

| Dosya | İçerik |
|---|---|
| [`fuzzy_controller.py`](fuzzy_controller.py) | Bulanık sistem — üyelik fn, 26 kural, Mamdani çıkarım, centroid durulaştırma. |
| [`app.py`](app.py) | Streamlit GUI — 4 slider, 3 sekme, tüm grafikler. |
| [`test_scenarios.py`](test_scenarios.py) | 6 sürüş senaryosunun otomatik testi, tablo + CSV + PNG. |
| [`requirements.txt`](requirements.txt) | Bağımlılıklar. |
| [`README.md`](README.md) | Kurulum ve kullanım. |
| [`RAPOR.md`](RAPOR.md) | Bu dosya — proje raporu. |
| `test_sonuclari.csv` / `.png` | `test_scenarios.py` çıktıları. |

### 3.2 Kullanılan Kütüphaneler

| Kütüphane | Versiyon | Kullanım |
|---|---|---|
| `numpy` | ≥ 1.24 | Evren dizileri, vektörel işlemler. |
| `scikit-fuzzy` (`skfuzzy`) | ≥ 0.4.2 | `trimf`, `trapmf`, `interp_membership`, `defuzz`. |
| `matplotlib` | ≥ 3.7 | Üyelik, gauge, durulaştırma, kural aktivasyon grafikleri. |
| `streamlit` | ≥ 1.30 | Web tabanlı interaktif arayüz. |
| `pandas` | ≥ 2.0 | Test senaryolarının tablosu, CSV. |
| `scipy` / `networkx` | — | `scikit-fuzzy`'nin transitif bağımlılıkları. |

### 3.3 Mimari Notlar

- **Saf-Mamdani uygulaması:** `scikit-fuzzy`'nin `ControlSystem` modülü yerine, üyelik / çıkarım / agregasyon adımları **manuel** olarak yazıldı (`fuzz` matematiksel primitiflerini kullanarak). Bu sayede her kuralın ateşleme derecesi şeffaf biçimde raporlanabiliyor ve arayüzde ayrı bir **kural aktivasyon bar chart**'ı çizilebiliyor.
- **İşaretli çıkış:** Banka kredi projesinden farklı olarak çıkış evreni `−100..+100`'tür. Negatif değer fren, pozitif değer gaz anlamına gelir — durulaştırma grafiğinde 0 çizgisi referans alınır.
- **Cache:** `@st.cache_resource` ile `HizKontrolSistemi` nesnesi tek kez kurulur.
- **Görselleştirme bileşenleri:**
  1. **Üyelik fonksiyonu grafiği** (her giriş için): tüm terimler + mevcut değerde dikey çizgi.
  2. **Gauge** (sonuç sekmesinde): kırmızı (sert fren) → yeşil (tam gaz) renkli bantlar üzerinde çıktının konumu.
  3. **Kural aktivasyon bar chart** (aktif kurallar sekmesinde): her kuralın ateşleme derecesi + hedef kategori rengiyle çubuk.
  4. **Durulaştırma grafiği:** kesilmiş çıkış kümeleri (renkli dolgular), birleşik küme (siyah çizgi), centroid (kırmızı dik çizgi).

### 3.4 Arayüz Tasarımı (Ödev Şartlarıyla Karşılaştırma)

| Ödev Gereksinimi | Karşılama |
|---|---|
| Slider / metin kutusu ile giriş | Evet — 4 slider (sidebar) |
| Üyelik fonksiyonlarının grafik gösterimi | Evet — "Üyelik Fonksiyonları" sekmesi (4 giriş + 1 çıkış) |
| Aktif kural listesi | Evet — "Aktif Kurallar & Durulaştırma" sekmesi (bar chart + metin) |
| Durulaştırma — sayısal + grafiksel | Evet — "Sonuç" sekmesinde metric + gauge; "Durulaştırma" sekmesinde centroid grafiği |
| "Hesapla" butonu | Evet — sidebar'da; ayrıca slider değişikliklerinde de otomatik güncellenir |
| ≥3 giriş | Evet — 4 giriş |
| ≥3 dilsel tanımlama | Evet — her değişkende ≥3 (en çok 5) |
| ≥15 IF-ELSE kural | Evet — 26 kural |

---

## 4. Test Sonuçları ve Analiz

`test_scenarios.py` betiği 6 farklı sürüş senaryosu için sistemin verdiği kontrol sinyalini raporlar ve beklenen eylemle karşılaştırır.

### 4.1 Senaryo Tablosu

| # | Senaryo | Hata | İvme | Eğim % | Yol | Kontrol | Eylem | Beklenen | Eşleşme |
|---|---|---|---|---|---|---|---|---|---|
| 1 | İdeal seyir | 0 | 0 | 0 | 0 (Kuru) | **−0,00** | NÖTR | NÖTR | BAŞARILI |
| 2 | Yokuş başı | +6 | −2 | +10 | 1 (Kuru) | **+56,87** | TAM GAZ | TAM GAZ | BAŞARILI |
| 3 | Yokuş aşağı kayış | −15 | +3 | −10 | 1 (Kuru) | **−72,42** | SERT FREN | SERT FREN | BAŞARILI |
| 4 | Acil yavaşlama (kuru yol) | −25 | +3 | 0 | 1 (Kuru) | **−76,67** | SERT FREN | SERT FREN | BAŞARILI |
| 5 | Buzlu yolda acil yavaşlama | −25 | +3 | 0 | 9 (Kaygan) | **−30,00** | HAFİF FREN | HAFİF FREN | BAŞARILI |
| 6 | Otoyola çıktım (hız limiti arttı) | +20 | 0 | 0 | 0 (Kuru) | **+74,67** | TAM GAZ | TAM GAZ | BAŞARILI |

**Başarı oranı: 6 / 6 (%100)**

![Senaryo test sonuçları](test_sonuclari.png)

### 4.2 Senaryo Yorumları

**1) İdeal seyir (kontrol ≈ 0).** Hata sıfır, ivme sıfır, düz ve kuru yol. Sadece R11 (Hata=Sıfır AND İvme=Sabit AND Eğim=Düz → Nötr) tam 1.0 ateşler; centroid Nötr terimin tam ortasında. Sürücüye hissedilir bir müdahale yok.

**2) Yokuş başı (kontrol ≈ +57, TAM GAZ).** Aracın hızı yokuşa girince düşmeye başladı. R15 (Pozitif hata + Kuru yol → Hafif Gaz) **0.857** ateşlemeyle ve R23 (Pozitif hata + Dik Çıkış + Kuru → Tam Gaz) **0.857** ateşlemeyle birlikte devrede. İki rule'un birleşimi sistemi TAM GAZ'a yakın bir bölgeye çeker. Bu, **eğim telafisi** mantığını gösterir.

**3) Yokuş aşağı kayış (kontrol ≈ −72, SERT FREN).** Hızlıyım (-15), hâlâ hızlanıyorum (+3) ve dik iniş. R3 (Negatif + Hızlanıyor + Dik İniş → Sert Fren) ile R4 (Negatif + Kuru → Hafif Fren) birlikte ateşler; cok_negatif tarafı baskın çıkar. **Eğim ve ivme türevinin birlikte değerlendirilmesi**, PID'in başaramayacağı bir önlem mantığını verir.

**4) Acil yavaşlama kuru yol (kontrol ≈ −77, SERT FREN).** Önümüze araç çıktı (hata −25 = çok hızlıyım). R1 (Çok Negatif + Kuru → Sert Fren) tek başına **0.333** ateşlemeyle hâkim. Centroid Sert Fren tarafına oturur. Sürücü hızla emniyetli mesafe açar.

**5) Buzlu yolda aynı durum (kontrol = −30, HAFİF FREN).** Aynı acil profil ama **yol kaygan**. R5 (Çok Negatif + Kaygan → Hafif Fren) devreye girer ve R1'in sert fren talebini dengeleyerek savrulma riskini düşürür. Sistem, "**aynı hata, farklı yol koşulu → farklı tepki**" anlayışını mükemmel sergiler — bu, klasik bir PID'nin tek başına başaramayacağı, ekstra **safety guard** mantığı gerektiren bir davranıştır.

**6) Otoyola çıktım (kontrol ≈ +75, TAM GAZ).** Sürücü hedef hızı yükseltti; hata aniden +20'ye fırladı. R21 (Çok Pozitif + Kuru → Tam Gaz) yüksek ateşlemeyle devrede. Centroid Tam Gaz bandına oturur.

### 4.3 Gözlemlenen Avantajlar

- **Yumuşak geçişler:** Hata 14.99 km/h ile 15.01 km/h arasında neredeyse hiç fark üretmez.
- **Çok değişkenli denge:** Yol durumu ile fren şiddeti otomatik orantılanır (Senaryo 4 vs 5).
- **Şeffaflık:** Hangi kural ne kadar ateşledi, gauge altındaki bar chart'ta doğrudan görünür.
- **Tek bir kazanç ayarlamadan tüm rejimlerde makul davranış** — bu, PID'nin "gain scheduling" gerektireceği bir özellik.

### 4.4 Gözlemlenen Sınırlamalar

- **Statik üyelik fonksiyonları:** Lastik aşınması, yük gibi araç-spesifik faktörler ihmâl edildi.
- **Tepki gecikmesi modellenmedi:** Gerçek araçta motor / fren sisteminin gecikmesi var; bu projede sadece **kararsız (anlık) bir kontrolcü** modellendi. Tam bir simülasyon için kapalı çevrim araç dinamiği eklenmelidir.
- **Sensör gürültüsü ve sınırları:** Hız sensörü, eğim sensörü gürültülüdür; gürültü filtreleme yok.

---

## 5. Sonuç ve Değerlendirme

### 5.1 Proje Özeti

Adaptif cruise control problemi için baştan sona bir **Mamdani tipi bulanık kontrolcü** tasarlandı:

- 4 giriş + 1 çıkış değişkeni, toplam **21 dilsel terim**.
- **26 IF-THEN kuralı** (ödev şartı: 15).
- **Centroid** durulaştırma; çıkış işaretli (−100 = sert fren, +100 = tam gaz).
- **Streamlit** ile interaktif arayüz — slider'lar, anlık güncelleme, üyelik fonksiyonu grafikleri, kural aktivasyon bar chart, durulaştırma grafiği.
- **Otomatik test betiği** — 6 senaryoda %100 başarı + grafik çıktısı.

### 5.2 Güçlü Yönler

| Yön | Açıklama |
|---|---|
| **Doğru yumuşaklık** | Sürücüye doğal, kademeli pedal müdahalesi hissi verir; PID'in çoğu zaman ihtiyaç duyduğu kazanç ayarlama (gain scheduling) gerekmez. |
| **Güvenlik kuralları** | "Kaygan yolda sert frene basma" gibi bağlamsal mantığı doğrudan kural olarak ifade eder — PID'de bu, ekstra blok / state machine gerektirir. |
| **Açıklanabilirlik** | Her anlık karar, hangi kuralların hangi ateşleme derecesiyle aktif olduğunu kullanıcıya gösterir. ADAS sertifikasyonu açısından önemli. |
| **Kolay genişletme** | "Önümüzdeki araç mesafesi" gibi yeni bir giriş eklemek, kural tabanına 5-10 yeni satır + üyelik fonksiyonu eklemekten ibarettir. |
| **Veri ihtiyacı yok** | Uzman bilgisiyle kurulur; etiketli sürüş verisi şart değil. |

### 5.3 Zayıf Yönler ve Riskler

| Sorun | Açıklama |
|---|---|
| **Kural patlaması** | 4 giriş × ortalama 4 terim = 256 olası kombinasyon. Bu projede 26 kural ile makul kapsama sağlandı; 8 girişli bir ADAS sisteminde manuel tasarım pratik değildir. |
| **Sübjektif parametre seçimi** | Üyelik fonksiyonu sınırları (örn. "−25 km/h hata çok negatiftir") tartışmaya açıktır; **ANFIS** gibi adaptif yaklaşımlar veriden öğrenerek bu sorunu hafifletir. |
| **Kapalı-çevrim simülasyon eksik** | Bu proje sadece **anlık** kararı üretir; gerçek bir cruise control için araç dinamiği (kütle, hava sürtünmesi, motor karakteristiği) simüle edilmelidir. |
| **Sertifikasyon zorluğu** | "Bulanık" terimi ironik biçimde otomotiv sertifikasyon dokümanları için zor olabilir; formal verification yöntemleri (kapsama testi, model checking) ekstra çaba gerektirir. |

### 5.4 Güncel Yaklaşımlarla Karşılaştırma

| Yaklaşım | Açıklanabilirlik | Veri İhtiyacı | Doğruluk | Adaptasyon |
|---|---|---|---|---|
| **Bu proje (Bulanık)** | Çok yüksek | Yok | Orta-Yüksek | Düşük (kuralı değiştir) |
| **Klasik PID** | Yüksek | Yok (manuel tune) | Orta | Çok düşük (sabit gain) |
| **Gain-scheduled PID** | Orta | Az | Yüksek | Orta (rejim başına tablo) |
| **MPC** (Model Predictive Control) | Orta | Model gerekli | Çok yüksek | Yüksek (model adapte) |
| **Reinforcement Learning** | Çok düşük (kara kutu) | Çok yüksek (milyonlarca sim) | Çok yüksek | Çok yüksek |
| **ANFIS** (Bulanık + NN) | Yüksek | Orta | Yüksek | Orta-Yüksek |

**Pratik öneri:** Modern ticari ADAS sistemlerinde **hibrit** mimari kullanılır — alt seviyede PID/MPC ile araç dinamiği, üst seviyede bulanık / kural tabanlı **karar katmanı** ("yol durumu kaygansa fren maksimumu %30'a sınırla" gibi). Bu projedeki bulanık kontrolcü, böyle bir hibrit sistemin üst karar katmanı için doğrudan kullanılabilir.

### 5.5 Geleceğe Yönelik Geliştirmeler

1. **Araç dinamiği simülasyonu** ekleyerek kapalı çevrim (closed-loop) performans testi.
2. **Yeni giriş:** önümüzdeki araç mesafesi → tam **Adaptive Cruise Control with Stop-and-Go**.
3. **ANFIS entegrasyonu:** sürüş kayıtlarından üyelik parametrelerini optimize etmek.
4. **CARLA / SUMO simülasyonu** ile gerçek trafik akışlarında doğrulama.
5. **HIL (Hardware-in-the-Loop)** testleri için CAN bus üzerinden gerçek araç ECU'suna entegre etmek.

---

## 6. Kaynakça

1. **Zadeh, L. A.** (1965). *Fuzzy sets*. Information and Control, 8(3), 338–353. https://doi.org/10.1016/S0019-9958(65)90241-X
2. **Mamdani, E. H., & Assilian, S.** (1975). *An experiment in linguistic synthesis with a fuzzy logic controller*. International Journal of Man-Machine Studies, 7(1), 1–13.
3. **Driankov, D., Hellendoorn, H., & Reinfrank, M.** (1996). *An Introduction to Fuzzy Control* (2nd ed.). Springer-Verlag.
4. **Ross, T. J.** (2010). *Fuzzy Logic with Engineering Applications* (3rd ed.). John Wiley & Sons.
5. **Şen, Z.** (2009). *Bulanık Mantık İlkeleri ve Modelleme*. Su Vakfı Yayınları, İstanbul.
6. **Naranjo, J. E., González, C., García, R., & de Pedro, T.** (2007). *Cooperative throttle and brake fuzzy control for ACC + Stop&Go maneuvers*. IEEE Transactions on Vehicular Technology, 56(4), 1623–1630.
7. **Holzmann, H., Halfmann, C., Germann, S., Würtenberger, M., & Isermann, R.** (1998). *Longitudinal and lateral control and supervision of autonomous intelligent vehicles*. Control Engineering Practice, 6(11), 1399–1407.
8. **scikit-fuzzy documentation.** https://pythonhosted.org/scikit-fuzzy/
9. **Streamlit documentation.** https://docs.streamlit.io/
10. **Jang, J.-S. R.** (1993). *ANFIS: Adaptive-network-based fuzzy inference system*. IEEE Transactions on Systems, Man, and Cybernetics, 23(3), 665–685.
11. **Klir, G. J., & Yuan, B.** (1995). *Fuzzy Sets and Fuzzy Logic: Theory and Applications*. Prentice Hall.

---

*Bu rapor, dersin proje raporu format gereksinimlerini (Giriş & Problem Tanım, Sistem Tasarımı, Uygulama Detayları, Test Sonuçları & Analiz, Sonuç & Değerlendirme, Kaynakça) eksiksiz kapsayacak şekilde hazırlanmıştır.*
