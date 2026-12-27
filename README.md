# LangChain4j Sürümlerinde QMOOD ile Tasarım Kalitesi Analizi

Açık kaynaklı [LangChain4j](https://github.com/langchain4j/langchain4j) kütüphanesinin yedi sürümünden nesneye dayalı tasarım metrikleri toplayan ve bu metrikleri QMOOD modeline (Bansiya ve Davis, 2002) aktararak tasarım kalitesinin sürümler boyunca nasıl değiştiğini inceleyen dönem projesi.

| | |
|---|---|
| **Ders** | YZM 5261 Yazılım Ölçütlerinde İleri Konular, 2026-2027 Güz |
| **Öğretim üyesi** | Doç. Dr. Yusuf Özçevik |
| **Hazırlayan** | Fatma Ceren Çil |
| **Kurum** | Manisa Celal Bayar Üniversitesi, Lisansüstü Eğitim Enstitüsü, Yazılım Mühendisliği (Tezli YL) |

## İçindekiler

1. [Amaç ve araştırma soruları](#amaç-ve-araştırma-soruları)
2. [Kısaca sonuç](#kısaca-sonuç)
3. [Ölçülen yazılım](#ölçülen-yazılım)
4. [QMOOD modeli](#qmood-modeli)
5. [Yöntem](#yöntem)
6. [Kurulum ve çalıştırma](#kurulum-ve-çalıştırma)
7. [Testler ve doğrulama](#testler-ve-doğrulama)
8. [Sonuçlar](#sonuçlar)
9. [Depo yapısı ve çıktı dosyaları](#depo-yapısı-ve-çıktı-dosyaları)
10. [Sınırlılıklar](#sınırlılıklar)
11. [Kaynaklar](#kaynaklar)
12. [Lisans notu](#lisans-notu)

## Amaç ve araştırma soruları

LangChain4j, büyük dil modeli (LLM) tabanlı uygulamalar geliştirmek için kullanılan bir Java kütüphanesidir ve kısa sürede hızla büyümüştür. Bu projede bu büyüme sırasında tasarımın nasıl değiştiği ölçülmektedir.

- **AS1:** QMOOD tasarım özellikleri sürümler boyunca nasıl değişti?
- **AS2:** Bu değişim altı kalite niteliğine ve toplam kalite indeksine (Total Quality Index, TQI) nasıl yansıdı? 1.0.0 geçişi belirgin bir kırılma yarattı mı?

## Kısaca sonuç

- TQI 4,01'den 6,82'ye yükseldi. 2,81 puanlık artışın 2,19 puanı, yani yaklaşık %78'i, tür sayısı (DSC) ve hiyerarşi sayısı (NOH) terimlerinden geldi.
- Bu iki terim ilk sürümdeki değerinde sabit tutulduğunda indeks son sürümde 5,10'dan 4,63'e geriledi.
- Sınıf başına bağımlılık (DCC) %67 arttı, uyum (CAM) %31 azaldı. QMOOD anlaşılabilirlik puanı her sürümde düştü.
- Bu nedenle TQI tek başına değil, bileşenleriyle birlikte yorumlanmalıdır.

![TQI ve DSC ile NOH sabitken TQI](results/figures/tqi.png)

## Ölçülen yazılım

Sürümler, 1.0 öncesini ve sonrasını kapsayacak biçimde yaklaşık altı ay arayla seçildi.

| Sürüm | Yayın tarihi | Java dosyası | Boş olmayan satır | Tür | Sınıf / arayüz / enum / record |
|---|---|---:|---:|---:|---|
| 0.24.0 | 12.11.2023 | 150 | 6.433 | 157 | 113 / 41 / 3 / 0 |
| 0.31.0 | 23.05.2024 | 210 | 14.066 | 221 | 158 / 58 / 5 / 0 |
| 0.36.2 | 21.11.2024 | 256 | 18.733 | 295 | 227 / 59 / 7 / 2 |
| 1.0.0 | 14.05.2025 | 291 | 20.446 | 352 | 280 / 61 / 11 / 0 |
| 1.9.0 | 26.11.2025 | 408 | 29.992 | 507 | 378 / 114 / 13 / 2 |
| 1.15.0 | 15.05.2026 | 461 | 38.167 | 593 | 451 / 124 / 15 / 3 |
| 1.24.0 | 18.11.2026 | 606 | 61.816 | 851 | 643 / 161 / 26 / 21 |

**Kapsam:** Her sürümde bulunan iki çekirdek modülün (`langchain4j-core` ve `langchain4j`) yalnızca üretim kodu (`src/main/java`) ölçüldü. Test kodu ölçüme katılmadı. Model sağlayıcılara ve vektör veri tabanlarına ait entegrasyon modülleri kapsam dışında tutuldu; bu modüllerin sayısı sürümden sürüme çok arttığı için tüm depo ölçülseydi tasarımdaki değişim yerine yeni eklenen modüllerin etkisi ölçülmüş olurdu.

## QMOOD modeli

QMOOD, kaynak koddan ölçülen on bir tasarım özelliğini ağırlıklı toplamlarla altı kalite niteliğine bağlar.

### Tasarım özellikleri

| Özellik | Metrik | Bu projedeki hesaplama | Sürüm düzeyi |
|---|---|---|---|
| Tasarım boyutu | DSC (Design Size in Classes) | Sınıf, arayüz, enum ve record sayısı | Toplam |
| Hiyerarşiler | NOH (Number of Hierarchies) | Proje içinde atası olmayan ve en az bir alt türü olan tür sayısı | Toplam |
| Soyutlama | ANA (Average Number of Ancestors) | Bir türün proje içindeki ata sayısı | Ortalama |
| Kapsülleme | DAM (Data Access Metric) | `private` ve `protected` alanların tüm alanlara oranı | Ortalama |
| Bağımlılık | DCC (Direct Class Coupling) | Alan ve parametre türleri üzerinden doğrudan ilişkili farklı proje türü sayısı (yapıcı parametreleri dâhil) | Ortalama |
| Uyum | CAM (Cohesion Among Methods in Class) | Metot parametre türlerinin sınıftaki tüm parametre türleriyle örtüşme oranı | Ortalama |
| Birleşim | MOA (Measure of Aggregation) | Türü ya da tür argümanlarından biri proje türü olan alan sayısı | Ortalama |
| Kalıtım | MFA (Measure of Functional Abstraction) | Kalıtılan metotların, kalıtılan ve tanımlanan metotların toplamına oranı | Ortalama |
| Çok biçimlilik | NOP (Number of Polymorphic Methods) | Soyut olan ya da bir alt türde yeniden tanımlanan metot sayısı | Ortalama |
| Mesajlaşma | CIS (Class Interface Size) | `public` metot sayısı (yapıcılar hariç) | Ortalama |
| Karmaşıklık | NOM (Number of Methods) | Tanımlanan metot sayısı (yapıcılar hariç) | Ortalama |

### Kalite nitelikleri

Her özellik önce ilk sürümdeki (0.24.0) değerine bölünerek normalize edilir. Nitelikler normalize değerlerden hesaplanır; ağırlıklar için Zibran ve Roy (2013), Tablo 1 kullanıldı.

| Nitelik | Formül |
|---|---|
| Yeniden kullanılabilirlik | −0,25 DCC + 0,25 CAM + 0,50 CIS + 0,50 DSC |
| Esneklik | 0,25 DAM − 0,25 DCC + 0,50 MOA + 0,50 NOP |
| Anlaşılabilirlik | −0,33 (ANA + DCC + NOP + NOM + DSC) + 0,33 (DAM + CAM) |
| İşlevsellik | 0,12 CAM + 0,22 (NOP + CIS + DSC + NOH) |
| Genişletilebilirlik | 0,50 ANA − 0,50 DCC + 0,50 MFA + 0,50 NOP |
| Etkinlik | 0,20 (ANA + DAM + MOA + MFA + NOP) |
| **TQI** | Altı niteliğin toplamı |

İlk sürümde bütün normalize değerler 1 olduğu için TQI bu sürümde ağırlıkların toplamı olan 4,01 değerini alır. TQI bir yüzde değildir; yalnızca ilk sürüme göre karşılaştırma sağlar.

## Yöntem

```
Java kaynak kodu ──► söz dizimi ağacı ──► sınıf metrikleri ──► sürüm değerleri ──► kalite nitelikleri ve TQI
 (7 sürüm)           (tree-sitter)         (qmood/metrics.py)   (toplam/ortalama)    (qmood/model.py)
```

1. Her sürümün kaynak kodu resmî GitHub deposundaki sürüm etiketinden indirilir.
2. `qmood/javaparse.py` Java dosyalarını tree-sitter ile ayrıştırıp tür, alan, metot ve kalıtım bilgisini çıkarır.
3. `qmood/metrics.py` on bir metriği sınıf düzeyinde hesaplar ve sürüm düzeyine taşır.
4. `qmood/model.py` değerleri normalize eder, altı niteliği ve TQI'yı hesaplar, TQI değişimini özelliklerin katkılarına ayırır.
5. Aynı kod bağımsız [CK](https://github.com/mauricioaniche/ck) aracıyla da ölçülür ve ortak sayımlar karşılaştırılır.
6. Tablolar ve grafikler sonuç dosyalarından üretilir.

### Java'ya uyarlama kararları

- **Sayılan türler:** Sınıf, arayüz, enum ve record. Anonim sınıflar, metot içindeki yerel sınıflar ve annotation türleri sayılmaz; annotation içinde tanımlanan sınıflar sayılır.
- **Kalıtım:** Java'da arayüzler C++'taki soyut sınıfların rolünü üstlendiği için `extends` ve `implements` ilişkilerinin ikisi de hiyerarşiye katılır. Üst türlerden kalıtılan iç türlere yapılan başvurular da çözülür.
- **Dış türler:** Bağımlılık, birleşim ve kalıtım hesaplarında yalnızca projenin kendi türleri dikkate alınır; JDK ve üçüncü taraf türler sayılmaz.
- **Tanımsız değerler:** DAM, CAM ve MFA'nın tanımsız olduğu sınıflar (ör. alanı olmayan bir sınıfta DAM) ortalamaya katılmaz.
- **Metot eşleştirme:** Yeniden tanımlama, metot adı ve parametre türleri birlikte karşılaştırılarak belirlenir; generic üst tür parametreleri alt türdeki karşılıklarına taşınır.

## Kurulum ve çalıştırma

**Gereksinimler**

- macOS ya da Linux (Windows'ta WSL)
- Python 3.9–3.13 (sabitlenen paket sürümleri nedeniyle)
- Java 17 veya üzeri (yalnızca CK karşılaştırması için)
- `curl`, `rsync`, `shasum` ve internet bağlantısı (kaynak kod ve CK ilk çalıştırmada indirilir)

**Kurulum**

```bash
git clone https://github.com/bircerenimo/yazilim_olcutleri_proje.git
cd yazilim_olcutleri_proje
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

**Bütün analizi çalıştırma**

```bash
./scripts/run_all.sh
```

`java` komutu PATH'te değilse yol `JAVA` değişkeniyle verilir:

```bash
JAVA=/yol/bin/java ./scripts/run_all.sh
```

`run_all.sh` şu adımları sırayla çalıştırır. Her adım tek başına da çalıştırılabilir; Python betikleri için `.venv/bin/python scripts/<betik>` kullanılır.

| Adım | Betik | İşlevi |
|---|---|---|
| 1 | `fetch_versions.sh` | Yedi sürümü indirir, incelenen iki modülün üretim kodunu açar |
| 2 | `fetch_tools.sh` | CK 0.7.0 aracını Maven Central'dan indirir, SHA-1 özetini doğrular |
| 3 | `run_ck.sh` | CK'yi yedi sürümde çalıştırır |
| 4 | `unittest` | Birim testlerini çalıştırır |
| 5 | `run_pipeline.py` | Metrikleri, kalite niteliklerini ve TQI'yı hesaplar |
| 6 | `audit_outputs.py` | Kaydedilen tablolardaki hesapları ayrı bir kodla yeniden yapıp karşılaştırır |
| 7 | `crosscheck.py` | Çıkarıcının ve CK'nin ortak ölçümlerini karşılaştırır |
| 8 | `make_figures.py`, `make_tables.py` | Grafikleri ve LaTeX tablolarını üretir |

## Testler ve doğrulama

```bash
.venv/bin/python -m unittest discover -s tests -t .
```

| Dosya | Test | Kapsam |
|---|---:|---|
| `tests/test_metrics.py` | 16 | Değerleri elle hesaplanmış küçük Java örneklerinde ayrıştırma ve metrikler |
| `tests/test_model.py` | 8 | Ağırlıklar, normalizasyon ve TQI'nın katkılara ayrılması |
| `tests/test_regressions.py` | 11 | Aşırı yükleme, generic kalıtım, erişim düzeyi, record bileşenleri ve import çözümlemesi |

Testlere ek olarak iki kontrol yapılır:

- **CK karşılaştırması:** Yedi sürümde eşleşen türlerin %98'inden fazlasında metot ve alan sayıları bire bir aynıdır. Uyum public metot sayısında %73,8–82,7, kalıtım derinliğinde %92,8–98,3 arasındadır; çünkü CK, açıkça `public` yazılmamış arayüz metotlarını saymaz ve kalıtım derinliğine kütüphane dışındaki üst sınıfları da katar. Farkların listesi `results/crosscheck_mismatches.csv` dosyasındadır. CK; NOH, ANA, DAM, CAM, MOA, MFA ve NOP değerlerini vermediği için karşılaştırma bu metriklerin bağımsız doğrulaması değildir.
- **Söz dizimi:** Yedi sürümdeki toplam 2.382 Java dosyasının hiçbirinde ayrıştırma hatası oluşmadı.

CK 0.7.0, 1.24.0 sürümündeki bir dosyayı ayrıştıramıyor (`scripts/ck_exclude.txt`). Bu dosya yalnızca CK karşılaştırmasından çıkarılır; QMOOD ölçümü bütün dosyalarla yapılır.

## Sonuçlar

### Tasarım özellikleri (ham değerler)

| | 0.24.0 | 0.31.0 | 0.36.2 | 1.0.0 | 1.9.0 | 1.15.0 | 1.24.0 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Tasarım boyutu (DSC) | 157 | 221 | 295 | 352 | 507 | 593 | 851 |
| Hiyerarşi (NOH) | 26 | 38 | 38 | 42 | 64 | 68 | 81 |
| Soyutlama (ANA) | 0,395 | 0,385 | 0,363 | 0,409 | 0,519 | 0,491 | 0,459 |
| Kapsülleme (DAM) | 0,879 | 0,899 | 0,933 | 0,936 | 0,932 | 0,939 | 0,947 |
| Bağımlılık (DCC) | 1,057 | 1,267 | 1,369 | 1,222 | 1,347 | 1,550 | 1,766 |
| Uyum (CAM) | 0,505 | 0,467 | 0,421 | 0,407 | 0,395 | 0,378 | 0,350 |
| Birleşim (MOA) | 0,478 | 0,611 | 0,786 | 0,716 | 0,769 | 0,853 | 0,974 |
| Kalıtım (MFA) | 0,042 | 0,049 | 0,045 | 0,057 | 0,107 | 0,119 | 0,100 |
| Çok biçimlilik (NOP) | 0,535 | 0,493 | 0,400 | 0,378 | 0,446 | 0,425 | 0,420 |
| Mesajlaşma (CIS) | 3,127 | 3,941 | 4,403 | 4,017 | 4,057 | 4,234 | 4,423 |
| Karmaşıklık (NOM) | 3,592 | 4,493 | 4,895 | 4,571 | 4,633 | 4,865 | 5,229 |

### Kalite nitelikleri ve TQI (taban: 0.24.0)

| | 0.24.0 | 0.31.0 | 0.36.2 | 1.0.0 | 1.9.0 | 1.15.0 | 1.24.0 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Yeniden kullanılabilirlik | 1,00 | 1,27 | 1,53 | 1,68 | 2,14 | 2,39 | 3,17 |
| Esneklik | 1,00 | 1,06 | 1,14 | 1,08 | 1,17 | 1,19 | 1,26 |
| Anlaşılabilirlik | −0,99 | −1,26 | −1,42 | −1,50 | −2,01 | −2,25 | −2,88 |
| İşlevsellik | 1,00 | 1,22 | 1,31 | 1,38 | 1,81 | 1,97 | 2,44 |
| Genişletilebilirlik | 1,00 | 0,93 | 0,72 | 0,97 | 1,71 | 1,70 | 1,33 |
| Etkinlik | 1,00 | 1,07 | 1,09 | 1,13 | 1,47 | 1,54 | 1,49 |
| **TQI** | **4,01** | **4,29** | **4,36** | **4,74** | **6,29** | **6,54** | **6,82** |
| TQI (DSC ve NOH sabit) | 4,01 | 4,03 | 3,91 | 4,12 | 5,10 | 5,10 | 4,63 |

![Kalite niteliklerinin sürümlere göre değişimi](results/figures/kalite_nitelikleri.png)

![TQI değişiminin tasarım özelliklerine ayrıştırılması](results/figures/tqi_katkilari.png)

DSC ve NOH'nin sabit tutulduğu satır bir duyarlılık hesabıdır. Diğer metriklerdeki boyut etkilerini ortadan kaldırmaz.

## Depo yapısı ve çıktı dosyaları

```
├── qmood/                 metrik çıkarıcı ve QMOOD hesapları (Python)
│   ├── javaparse.py       Java dosyalarını ayrıştırma
│   ├── metrics.py         on bir metrik ve sürüm düzeyi değerler
│   └── model.py           normalizasyon, kalite nitelikleri, TQI ve katkılar
├── scripts/               indirme, ölçüm, karşılaştırma, tablo ve grafik betikleri
├── tests/                 birim testleri ve küçük Java örnekleri
├── data/
│   ├── versions.csv       incelenen sürümler ve yayın tarihleri
│   └── metrics/           sınıf düzeyi ölçümler (ours: çıkarıcı, ck: CK aracı)
└── results/               sürüm düzeyi sonuçlar
    ├── figures/           grafikler (PDF ve PNG)
    └── tables/            LaTeX tabloları
```

| Dosya | İçerik |
|---|---|
| `results/version_summary.csv` | Sürüm başına dosya, satır ve tür sayıları |
| `results/design_properties.csv` | On bir tasarım özelliğinin ham değerleri |
| `results/design_properties_normalized.csv` | İlk sürüme göre normalize değerler |
| `results/quality_attributes.csv` | Altı kalite niteliği, TQI ve DSC ile NOH sabitken TQI (`TQI_size_neutral`) |
| `results/tqi_contributions.csv` | TQI değişiminin tasarım özelliklerine ayrıştırılması |
| `results/crosscheck.csv` | Çıkarıcı ve CK arasındaki uyum oranları |
| `results/crosscheck_mismatches.csv` | İki aracın farklı saydığı türler |
| `data/metrics/ours/<sürüm>.csv` | Çıkarıcının sınıf düzeyi ölçümleri |
| `data/metrics/ck/<sürüm>/class.csv` | CK'nin sınıf düzeyi ölçümleri |

İndirilen kaynak kod (`data/raw/`) ve araçlar (`tools/`) depoya eklenmez.

## Sınırlılıklar

- Ölçüm iki çekirdek modülle sınırlıdır; entegrasyon modüllerine genellenemez.
- Çıkarıcı tam bir Java derleyicisi değildir. Karmaşık generic yapıların, dış kütüphane türlerinin çözümü sınırlıdır.
- CAM, parametre türlerini generic argümanları ve paket adı olmadan karşılaştırır; parametresiz metotlar da metot sayısına girer. Record ve enum türlerinin örtük metotları, kaynakta yazılmadıkça sayılmaz.
- Yalnızca kaynakta yazılı üyeler sayılır; Lombok'un derleme sırasında ürettiği üyeler ölçüme girmez. Bu durum esas olarak 27 dosyasında Lombok kullanılan 0.31.0 sürümünü ilgilendirir (0.24.0'da 2 dosya, 0.36.2 ve sonrasında yok).
- QMOOD ağırlıkları LangChain4j için ayrıca kalibre edilmedi. Kalite nitelikleri ve TQI, normalizasyon tabanı olarak seçilen 0.24.0 sürümüne duyarlıdır.
- Bakım çabası, hata sayısı ve geliştiricilerin kodu anlama başarısı ölçülmedi.

## Kaynaklar

1. J. Bansiya ve C. G. Davis, "A hierarchical model for object-oriented design quality assessment," *IEEE Transactions on Software Engineering*, c. 28, s. 1, ss. 4–17, 2002. DOI: [10.1109/32.979986](https://doi.org/10.1109/32.979986)
2. M. F. Zibran ve C. K. Roy, "Conflict-aware optimal scheduling of prioritised code clone refactoring," *IET Software*, c. 7, s. 3, ss. 167–186, 2013. DOI: [10.1049/iet-sen.2012.0058](https://doi.org/10.1049/iet-sen.2012.0058)
3. H. Gündüz, "WEKA veri madenciliği yazılımının sürümleri arasındaki kalite değişimlerinin QMOOD ile incelenmesi," *Bilecik Şeyh Edebali Üniversitesi Fen Bilimleri Dergisi*, c. 7, s. 2, ss. 825–836, 2020. DOI: [10.35193/bseufbd.699266](https://doi.org/10.35193/bseufbd.699266)
4. M. Aniche, *Java code metrics calculator (CK)*, sürüm 0.7.0. <https://github.com/mauricioaniche/ck>
5. Tree-sitter, *An incremental parsing library*. <https://github.com/tree-sitter/tree-sitter>

## Lisans notu

LangChain4j, Apache License 2.0 ile dağıtılmaktadır. Bu depoda LangChain4j'nin kaynak kodu bulunmaz; betikler kodu doğrudan resmî depodan indirir. CK da Apache License 2.0 ile dağıtılır ve ilk çalıştırmada Maven Central'dan indirilir.
