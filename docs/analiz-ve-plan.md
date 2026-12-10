# UI ve Backend Analiz + Düzeltme Planı

**Proje:** NLP tabanlı iş başvurusu e-postalarının otomatik sınıflandırılması ve gruplandırılması (SaaS)
**Tarih:** 10 Aralık 2026 — **Revizyon 2:** Tasarım yönü grafik tasarım tarihi araştırmasıyla kökten yenilendi. Inter ve genel "Material SaaS" yönü kullanıcı isteğiyle reddedildi; yerine Konstrüktivist editoryal dil + İsviçre ızgara disiplini, Art Deco yalnızca vitrin ekranlarında.
**Kapsam:** (1) Mevcut sistem denetimi — PROJECT_PLAN.md/README.md vaatleri vs gerçek kod. (2) Tasarım araştırması — Art Deco, Rus Konstrüktivizmi (Rodchenko, Lissitzky, Klutsis), Bauhaus, İsviçre Tipografisi, De Stijl, Fütürizm, Suprematizm, Memphis, Weingart; fontların Türkçe glif desteği makineyle doğrulandı. (3) Kabul kriterli düzeltme planı.
**Yöntem notu:** Her olgusal iddia kaynaklıdır; kaynaklar Bölüm 11'dedir. Kaynaksız yorumlar "(öneri)" olarak işaretlenir. Font Türkçe desteği: Google Fonts css2 API subsetleri + indirilen TTF'lerde cmap taraması (12 Türkçe kod noktası) ile doğrulandı. Renk kontrastları WCAG 2.2 formülüyle [15] yerel olarak hesaplandı.

---

## 0. Yönetici özeti

Sistem bugün "çalışır çekirdek + çalışmayan kabuk" durumundadır:

- **Backend çekirdeği çalışıyor:** JWT auth (register/login/refresh/profile) testleriyle çalışıyor; IMAP ayrıştırma/temizleme kodu var; başvuru listeleme uçları var.
- **Vaat edilen sistemin büyük kısmı yok:** NLP modeli yok (`ml/` yok), şirket API'si yok, IMAP ayarları/test e-postası uçları yok, otomatik pipeline'ın çağıranı yok, durum/kategori güncelleme ucu yok.
- **Frontend demo durumunda:** Login/Register API'ye bağlı değil (TODO), ana ekranlar mock veriyle çalışıyor, `isLoggedIn` sabit `false`.
- **UI'ın ölçülebilir sorunları:** font hiç yüklenmemiş, ikon yok, her dosya kendi `StyleSheet`'ini ve yer yer kendi hex'lerini tanımlıyor.
- **Veri modeli ikiye bölünmüş:** `applications` ve `mailbox`ta iki farklı `EmailApplication` modeli; frontend'in beklediği alanlar (`predicted_category`, `manual_category`) ikisinde de yok.

**Revizyon 2 tasarım kararları:**

| Karar | Seçim |
|---|---|
| Ana yön | **Konstrüktivist editoryal dil + İsviçre ızgara disiplini** (Rodchenko'nun sıkı ızgarası + diyagonal gerilimi, Müller-Brockmann ızgarası omurga) |
| Art Deco | Yalnızca Login ve CompanyProfile vitrinlerinde: Cinzel başlık, pirinç ince çizgi, lacivert hero bloğu, basamaklı çerçeve. Veri ekranlarında yok |
| Fontlar | Display: **Archivo Expanded Black**; Gövde: **Archivo** 400-700; Etiket/meta: **IBM Plex Mono**; Vitrin: **Cinzel** (yalnızca 2 ekran). Inter bilinçli olarak dışlandı |
| Palet | Sıcak kâğıt `#F4F0E6` + mürekkep `#171410` + tek sinyal kırmızısı `#D92B1F`; kategori renkleri baskı mürekkepleri olarak; pirinç/lacivert yalnızca vitrinde |
| Şekil dili | Keskin köşe (radius 0), 2px mürekkep kenarlık, gölge yerine kenarlık; diyagonal kama yalnızca vurgu anlarında |
| UI altyapısı | React Native Paper radikalleştirilmiş temayla (şekil/köşe sıfır, elevation yok) + `react-native-svg` ile özel poster geometrisi. SDK 57 smoke kapısı zorunlu |

---

## 1. Mevcut durum denetimi

### 1.1 Backend: vaat (PROJECT_PLAN.md) vs gerçek

| Hafta vaadi | Durum | Kanıt / açıklama |
|---|---|---|
| H1: Django+DRF, custom User, PostgreSQL, ER | ✅ Var | `backend/accounts`, `backend/companies`, `database/schema` |
| H2: Register/Login/Refresh/Profile API, JWT | ✅ Var + testli | `backend/accounts/urls.py`; 7 test geçiyor |
| H3: Company servisleri + şirket bazlı erişim | ❌ Yok | `companies/` views stub; `config/urls.py`'de companies rotası yok. Frontend `GET/PATCH /companies/:id/` → kesin 404 |
| H3: SMTP test maili simülatörü | ❌ Yok | Backend ucu yok; frontend `POST /test-emails/` bekliyor |
| H4: IMAP bağlantısı, MIME ayrıştırma | ⚠️ Kısmi | `mailbox/imap_service.py` var ama çağıranı yok: endpoint de command de yok (ölü kod) |
| H4: Application tablosu + Message-ID Unique | ⚠️ İkiye bölünmüş | İki `EmailApplication` modeli; unique yalnızca mailbox modelinde |
| H5: Hugging Face NLP modeli + Macro-F1 | ❌ Yok | `ml/` yok; model/inference/eval yok |
| H6: Otomatik pipeline, retry | ❌ Yok | Orkestrasyon yok |
| H6: Kabul/Ret/Beklemede + audit/history | ❌ Yok | Güncelleme ucu yok; history modeli yok |
| H7: Arama/filtre/pagination | ⚠️ Kısmi | Pagination var; mailbox'ta yalnızca status+konu araması; applications'ta arama yok; frontend'de arama arayüzü yok |
| H8: Inference API, confidence, manuel düzeltme | ❌ Yok | `PATCH /applications/:id/` yok; manuel kategori alanı yok |
| H9: Dinamik IMAP ayarları, şifreli kimlik | ❌ Yok | Config modeli yok; frontend'in beklediği uçlar yok |
| H10: Tenant izolasyon + XSS testleri | ❌ Yok | Filtre kodu kısmen var, testi yok; sentetik veri scripti yok |
| H11: API testleri, logging | ⚠️ Yetersiz | Yalnızca accounts testleri (7); özel LOGGING yok |
| H12: Docker production, APK | ❌ Yok | Backend Dockerfile yok; compose'da yalnızca PostgreSQL var |

### 1.2 Frontend ↔ backend uyumsuzlukları

| Frontend çağrısı | Backend durumu |
|---|---|
| Login/Register submit | TODO + `console.log`; fonksiyonlar API'ye hiç çağrılmıyor |
| `GET/PATCH /companies/:id/` | Uç yok → 404 |
| `POST /test-emails/` | Uç yok → 404 |
| `GET /api/applications/` (gerçek mod) | Var ama alan eşlemesi uyumsuz (`predicted_category`/`manual_category`/`sender_name` modelde yok) |
| `PATCH /api/applications/:id/` | Yok → kategori güncelleme çalışamaz |
| `/mailbox/settings/`, `/mailbox/test-connection/` | Yok → 404 |
| — (frontend kullanmıyor) | `GET /api/emails/` (tenant filtreli mailbox viewset) var; ekranlar yine de mock kullanıyor |
| Token akışı | `setSession` tanımlı ama çağrılmıyor; saklama şifresiz AsyncStorage; refresh akışı yok |

`applicationService` ve `imapService` içinde `USE_MOCK = true` sabit; ekranlar sahte gecikme + mock veriyle besleniyor.

### 1.3 UI denetimi (ölçülebilir)

- `fontFamily` kullanımı sıfır; ikon kullanımı sıfır; başlıklarda emoji var.
- 13 dosyada ayrı `StyleSheet.create`; `colors.js` dışında 9 dosyada hardcoded hex.
- `ImapSettingsScreen.js` 469 satır, projedeki `CustomInput`'u kullanmadan kendi input stillerini yeniden tanımlıyor.
- Skeleton/empty/error durum standardı yok; arama, pull-to-refresh, drag-drop yok.
- İki frontend uygulaması var (ana uygulama + snack prototipi); aynı desenler iki yerde yaşıyor.

### 1.4 Veri modeli sorunu

İki model çakışıyor: `applications` (sender_email, body, predicted_position, confidence, süreç enum'u) ve `mailbox` (sender_name, body_text/html/clean_text, IMAP kimliği, farklı enum). Süreç aşaması ile NLP kategorisi tek eksende karıştırılmış durumda (Bölüm 2.6'daki ilke ihlal ediliyor).

---

## 2. Tasarım ilkeleri — tarihî hareketlerden UI'a

### 2.1 Rus Konstrüktivizmi: ızgara + diyagonal gerilim

Rodchenko'nun 1927-28 *New LEF* kapakları sıkı ızgara, düz/parlak renk ve diyagonal yatırılmış siyah-beyaz fotoğrafla karakterize edilir; genel tasarımla ince gerilim kurar [22]. Buradan UI'a taşınan kurallar:

- Ekran iskeleti sıkı modüler ızgarada kalır; **diyagonal yalnızca vurgu katmanındadır** (kategori rozeti köşesi, aktif sekme göstergesi, hero başlık altı çizgisi, kategori değişiminde kama süpürmesi).
- Renk kısıtı: kırmızı/siyah/beyaz ana sistem; kırmızı yalnızca birincil vurgu (aktif durum + ana aksiyon) [22].
- Tipografi: kalın genişletilmiş grotesk başlıklar; gövde sakin [22'deki desenin uygulaması (öneri)].

El Lissitzky: *Red Wedge* (1920) diyagonali ve Proun'un (1922) yüzen geometrisi [23][24] → kategori/durum işaretlerinde kama formu, boş durumlarda Proun-benzeri yüzen bloklar; **veri ekranlarında Proun kullanılmaz**, hareket dili ızgara kilitlidir. Klutsis'in "fotoğraf = kesin kayıt" argümanı [22] → kartlarda yapay gradyan yerine kırpılmış gerçek görsel (şirket logosu/aday fotoğrafı) kullanılır.

### 2.2 İsviçre Uluslararası Tipografi Tarzı: omurga

Müller-Brockmann'ın modüler ızgara + sans + asimetrik komposizyon geleneği [30]; Tschichold'un nesnel, işlevsel tipografisi [31]. Uygulama: Kanban/Liste, IMAPSettings ve kart detay bu disipline tabidir — 4px tabanlı modüler ızgara, sola dayalı metin, hiyerarşi boyut+ağırlık+mono etiketten kurulur; ortalanmış başlık yalnızca vitrin ekranlarında.

### 2.3 Bauhaus: netlik + Türkçe kısıtı

Bayer'in Universal alfabesi yalnızca küçük harf kullanan deneysel bir sistemdi, metal tipe hiç dökülmedi [26]; Bauhaus tipografisi berrak alan, güçlü boyut/konum kontrastı ve standart formatlarla tanımlanır [27]. **Kritik uyarlama:** Türkçe'de `İ/i` ve `I/ı` ayrımı anlam taşır; bu yüzden "yalnızca küçük harf" kuralı gövde metnine taşınmaz. Küçük harf yalnızca anlam kaybı olmayan mono etiketlerde kullanılır. Ayrıca JavaScript'in locale-duyarsız `toUpperCase()`ı Türkçe metni bozar (`i → I`); büyük harf etiketler `toLocaleUpperCase('tr-TR')` yardımcısıyla üretilmelidir (uygulama kuralı).

### 2.4 Art Deco: yalnızca vitrin

Cassandre *Normandie*'sinin (1935) önden simetrik, basamaklı vitrin dili [33]; *Bifur* (1929) dekoratif yazıtipi geleneği [32]; Met'in değerli malzeme/varak lüksü vurgusu [34]. Uygulama: simetri, pirinç ince çizgi ve basamaklı çerçeve **yalnızca Login ve CompanyProfile**'da; veri ekranlarında simetri sütun hiyerarşisini öldürür. Deco süsü buton/kart gövdelerine değil, çerçeve/rozet inceliğine uygulanır.

### 2.5 De Stijl, Fütürizm, Suprematizm, Memphis, Weingart — sınırlar

- **De Stijl:** Kalın çerçeveli düz ana-renk blokları kategori kodlamasına taşınır; dik açı/ana-renk kısıtı gövde düzenine taşınmaz [28]. Elementarizm'in diyagonali Konstrüktivist kolu destekler [29].
- **Fütürizm:** Marinetti'nin *parole in libertà* tekniği [36][37] içerik metnine taşınamaz (okuyucu/odak sırası bozulur); en fazla tek seferlik mikro-animasyonda (TestEmail başarı anı) kullanılır.
- **Suprematizm/Memphis:** Geometri sözlüğü yalnızca ikonlarda ve boş durumlarda; desen ve kolaj tipografi veri ekranlarına girmez [38][39]. Weingart kolajı yalnızca Login hero'sunda düşünülebilir [40].

### 2.6 Korunan UX kanıtları

- Dashboard tek bakışta karar ekranıdır; keşif değil [12]. Kategori dağılımı donut yerine yatay barla gösterilir; renk tek başına kategori bildirmez, çipte metin+ikon eşlik eder [12].
- Aktif filtreler çiplerle sürekli görünür [13]; kartta gösterilen her alan filtrelenebilir [14].
- Linear Triage → "Sınıflandırılmamış" kuyruğu [41]; Lever toplu seçim + tek kart/tek karar [42][43]; Trello "Move" menüsü zorunlu alternatif [44].
- **Aşama ≠ kategori:** Süreç durumu (Yeni/İnceleniyor/Kabul...) ile NLP kategorisi (Frontend/Backend/...) farklı eksenlerdir.
- Erişilebilirlik: WCAG AA metin ≥4.5:1 [15]; dokunma hedefi 44pt [17]; token disiplini [18].

---

## 3. Renk paleti (hesaplanmış kontrastlarla)

Kontrastlar WCAG 2.2 formülüyle [15] hesaplanmıştır. Kural: küçük metin çiftleri ≥4.5:1; ikon/grafik öğeleri ≥3:1.

### 3.1 Ana sistem: kâğıt, mürekkep, tek kırmızı

| Token | Hex | Kullanım | Kontrast |
|---|---|---|---|
| `paper` | `#F4F0E6` | Ekran zemini (sıcak kâğıt) | ink ile 16.13:1 ✓ |
| `card` | `#FCFAF4` | Kart zemini | ink ile 17.59:1 ✓ |
| `ink` | `#171410` | Ana metin, kenarlık, buton zemini | paper ile 16.13:1 ✓ |
| `muted` | `#5C5546` | Meta/ikincil metin | paper ile 6.49:1 ✓ |
| `signal` | `#D92B1F` | Ana aksiyon zemini, büyük vurgu | beyaz metinle 4.87:1 ✓ |
| `signalText` | `#B91F14` | Küçük kırmızı metin | paper ile 5.65:1 ✓ |
| `hairline` | `#D8D0BC` | Yalnızca dekoratif ayraç (anlam taşımaz) | — |

Küçük kırmızı metinde `#D92B1F` kullanılmaz (4.28:1, yetersiz); parlak kırmızı buton zemini ve büyük başlık içindir. Yumuşak gölge/elevation yoktur; katman ayrımı 2px `ink` kenarlık ve zemin tonlarıyla yapılır.

### 3.2 Kategori mürekkepleri (baskı renkleri)

| Kategori | Metin | Tint (arka plan) | Solid (ikon/grafik) | Metin/tint |
|---|---|---|---|---|
| Frontend (kobalt) | `#1E3A8A` | `#DCE4FA` | `#2239A3` | 8.15:1 ✓ |
| Backend (vermilion) | `#9A1B10` | `#FADBD4` | `#B91F14` | 6.36:1 ✓ |
| Data (hardal) | `#7A4E00` | `#FCE8C4` | `#B97D06` | 5.99:1 ✓ |
| Network (viridiyan) | `#0B5B4C` | `#D2EBE2` | `#0E7A5F` | 6.39:1 ✓ |
| Sınıflandırılmamış | `#3F3A30` | `#E7E1D3` | `#6B6455` | 8.66:1 ✓ |

Solid renkler kâğıt üzerinde grafik eşiğini (≥3:1) sağlar (hardal solid `#B97D06` = 3.08:1; parlak hardal `#D98E00` = 2.36:1, kullanılmaz). Her çipte renk + kategori adı + geometrik ikon birlikte bulunur [12].

### 3.3 Semantic renkler

| Token | Metin | Container | Kontrast |
|---|---|---|---|
| success | `#146B3A` | `#DDF0D5` | 5.48:1 ✓ |
| warning | `#8A5A00` | `#FCE8C4` | 4.93:1 ✓ |
| error | `#A31616` | `#FADCD6` | 6.06:1 ✓ |

### 3.4 Deco vitrin katmanı (yalnızca Login + CompanyProfile)

| Token | Hex | Kural | Kontrast |
|---|---|---|---|
| `navy` | `#16233F` | Login hero bloğu zemini | paper metinle 13.71:1 ✓ |
| `brass` | `#C9A227` | İnce çerçeve/rozet çizgisi; **yalnızca navy/ink üzerinde** | navy ile 6.45:1 ✓, ink ile 7.59:1 ✓ |
| `brass` (kâğıt üzerinde) | — | Metin/çizgi olarak **kullanılmaz** | 2.13:1 ✗ |

Oran kuralı (öneri): Herhangi bir ekranda Deco yüzeyleri toplam ekranın %10'unu geçmez; sinyal kırmızısı %5'in altında kalır; geri kalan kâğıt/mürekkep taşır.

---

## 4. Tipografi sistemi

### 4.1 Font seçimi (Türkçesi cmap ile doğrulanmış adaylardan)

Doğrulama yöntemi: Google Fonts css2 API subsetleri + indirilen TTF'lerde 12 Türkçe kod noktasının (İ ı Ğ ğ Ş ş Ç ç Ö ö Ü ü) cmap taraması. İncelenen Google adaylarının **hiçbirinde Türkçe eksiği çıkmadı**; elemeler karakter/kullanım gerekçesiyledir:

| Font | Karar | Gerekçe |
|---|---|---|
| Archivo (variable, wdth 62-125) | ✅ Display + gövde | Genişletilmiş Black = Rodchenko afiş başlığı; aynı aileden dar gövde = İsviçre sürekliliği |
| IBM Plex Mono | ✅ Etiket/meta | Dengeli mono; 7 ağırlık; etiket ölçeğine uygun |
| Cinzel | ✅ Yalnızca vitrin başlığı | Trajan kaynaklı monumental serif; Deco vitrin için, başka ekranda yok |
| Unbounded | Yedek display | Çok geniş, köşeli; Login hero alternatifi olarak saklanır |
| Syne | Yedek display | Avangard; agresif karakteri ikincil kullanıma uygun |
| Bricolage Grotesque | Yedek gövde/başlık | Ekspresif; gövde ritmi değişken |
| Russo One, Michroma, Poiret One, Limelight | ❌ | Tek ağırlık; hiyerarşi kurulamaz / küçük boyda kaybolur |
| Cinzel Decorative | ❌ | Süs küçük boyda gürültü üretir |
| Space Grotesk, DM Sans, Public Sans | ❌ | Yeterli ama sıradan SaaS karakteri |
| Inter | ❌ | Kullanıcı tercihiyle bilinçli dışlandı |

Fontshare adayları (Clash Display, Satoshi) ITF lisanslıdır ve Türkçe yalnızca API `languages` listesiyle doğrulanmıştır (cmap testi yapılmadı); SIL OFL Google alternatifleri varken bu risk alınmaz. Gerekirse entegrasyon öncesi lisans panelinden teyit şartıyla yedek planda tutulur [46][47].

### 4.2 Roller

| Rol | Font | Boyut/satır | Ağırlık | Kullanım |
|---|---|---|---|---|
| `display` | Archivo Expanded Black | 32/36 | 900, wdth 125 | Ekran hero başlığı, büyük sayı |
| `headline` | Archivo Expanded | 22/28 | 800, wdth 115 | Sütun başlığı, ekran başlığı |
| `title` | Archivo | 16/24 | 600 | Kart başlığı (aday/konu) |
| `body` | Archivo | 15/22 | 400/500 | Gövde, form metni |
| `label` | IBM Plex Mono | 11/16 | 600 | Etiket, meta, tarih, skor (Türkçe büyük harf kuralı §2.3) |
| `vitrin` | Cinzel | 28/34 | 700 | Yalnızca Login başlığı + CompanyProfile şirket adı |

### 4.3 Kurulum mekaniği (React Native gerçekliği)

- React Native değişken font eksenini (`wdth`) metin bazında seçtiremez. Bu yüzden genişletilmiş ağırlıklar **statik örneklere** çevrilir: değişken Archivo TTF'si `fontTools varLib.instancer` ile `wdth=125, wght=900` vb. örneklenip statik TTF olarak bundle'a girer. Build scripti repo'ya eklenir; üretilen dosyalar sürüm kontrolünde tutulur.
- Normal genişlikler `@expo-google-fonts/archivo` ve `@expo-google-fonts/ibm-plex-mono` paketlerinden **subpath import** ile alınır (kök import kullanılmayan stilleri de çeker) [20]. Cinzel için `@expo-google-fonts/cinzel`.
- Font asenkron yüklenir; splash/loading durumu yönetilir [20]. Her ağırlık ayrı `fontFamily` adıdır.

---

## 5. UI altyapısı kararı

**Seçim: React Native Paper (radikalleştirilmiş tema) + react-native-svg + özel Kanban bileşenleri.**

Paper'ın Material estetiği bu yönle çelişir; bu yüzden tema şu kurallarla kırılır:

- Şekil ölçeği sıfırlanır: köşe yarıçapı 0 (buton/input/kart), elevation tamamen kapalı; katman = 2px `ink` kenarlık + zemin tonu.
- Renk/font token'ları Bölüm 3-4'ten `MD3` temasına enjekte edilir; `configureFonts` eşlemesi yapılır [19][21].
- Poster geometrisi (kama, daire, sunburst halkası, basamaklı çerçeve) Paper'da yoktur; `react-native-svg` ile özel bileşenlerdir. Kategori ikonları da bu SVG setinden gelir (geometrik, 2px çizgi, kare terminaller).
- Kanban sürükleme: `react-native-draggable-flatlist` [48] + Reanimated/Gesture Handler (SDK 57 bundle'lı [24]).

**Kapı:** Kurulum öncesi `npx expo install --check` + RN 0.86 smoke testi (web + emülatör). Geçemezse aynı token'larla gluestack copy-paste hattına geçilir (kaçış planı); token katmanı her iki durumda da kalır.

**Ekran bazlı dil matrisi (özet):**

| Ekran | Baskın dil | Tipografi | Şekil/renk |
|---|---|---|---|
| Login | Deco vitrin + Konstrüktivist başlık | Cinzel başlık, mono etiketler | Navy hero bloğu, pirinç çerçeve+halkası, kırmızı submit |
| Register | İsviçre ızgara | Archivo gövde, mono etiket | Kâğıt/ink, kırmızı submit |
| CompanyProfile | Deco vitrin | Cinzel şirket adı, Archivo form | Pirinç ince süs, sade form |
| IMAPSettings | Saf İsviçre + mono | Mono alan adları | Kama durum göstergesi, süs yok |
| TestEmail | Editoryal Konstrüktivist | Expanded başlık, mono meta | Kırmızı gönder, diyagonal sonuç bandı |
| Kanban | İsviçre ızgara + Konstrüktivist sütun başlığı | Expanded sütun başlığı, mono sayaç | Düz renk sütun bloğu, kama göstergesi |
| Liste | İsviçre tablo disiplini | Mono meta sütunları | Sol kenar kama animasyonu |
| Kategori seçimi | De Stijl blok | Mono kısa etiketler | Kalın çerçeveli düz bloklar |
| Kart detay | Editoryal | Expanded başlık, mono metaveri | Kırpılmış görsel üst alan |

Hareket dili: varsayılan ızgara kilitli kısa geçişler; kategori değişiminde diyagonal kama süpürmesi; Deco açılışı yalnızca Login'de tek seferlik. Fütürist harf dağılımı ve Memphis deseni yalnızca boş/success anlarında, içerik metninde asla.

---

## 6. Backend düzeltme planı

Tasarım dili: her iş bir modül, küçük interface, derin implementation; değişkenlik yalnızca gerçek seam'lerde (classifier, IMAP transport).

### Faz B0 — Çalışma zemini
- `settings.py`: `POSTGRES_HOST` boşsa sqlite fallback; prod'da `DEBUG` env zorlaması. `LOGGING` yapılandırması; `.env.example` güncelleme.
- **Kabul:** env'siz `check/test` yeşil; env ile Postgres davranışı değişmez.

### Faz B1 — Tek başvuru modeli
- İki `EmailApplication` tek modelde birleşir (kanonik: `applications`): IMAP alanları (mailbox, uid_validity, uid, message_id + unique'ler, sender_name, body_html, clean_text) + tahmin alanları (`predicted_category`, `manual_category`, `confidence_score`) + süreç `status` enum'u ayrı eksen olarak. `mailbox` modeli silinir, uygulama IMAP modülü olarak kalır (interface: `fetch_new_emails(company, config) -> özet`).
- **Kabul:** Tek model; migration temiz; testler yeşil.

### Faz B2 — Eksik endpointler
- Companies: `GET/PATCH /api/companies/<id>/` (yalnız kendi şirketi).
- Test-email: `POST /api/test-emails/` aynı pipeline'a sentetik kayıt.
- IMAP config modeli (host/port/username/şifreli password/folder/use_ssl/last_sync_at; şifre Fernet ile, API'de maskeli): `GET/PUT /api/mailbox/settings/`, `POST /api/mailbox/test-connection/`, `POST /api/mailbox/sync/`.
- **Kabul:** Frontend servisleri gerçek modda hatasız bağlanır.

### Faz B3 — Pipeline + NLP seam'i
- Classifier interface: `siniflandir(metin) -> (kategori, guven)`. Adapter-1 kural tabanlı (frontend classify mantığının backend karşılığı); Adapter-2 Hugging Face (`ml/` klasörü + Macro-F1 raporu).
- Pipeline: fetch → temizleme → sınıflandırma → unique Message-ID ile kayıt; `connect()`e retry/backoff.
- `PredictionHistory` modeli (auto/manual, kullanıcı, zaman).
- **Kabul:** Sahte transport ile uçtan uca test; ikinci senkronda tekrar kayıt olmaz; Adapter-2 için F1 raporu.

### Faz B4 — Arama/filtre/summary
- `search` (konu+gönderen), `category`, `status`, tarih aralığı; indeksler `(company, predicted_category)`, `(company, status)`.
- `GET /api/applications/summary/`: toplam, kategori dağılımı, sınıflandırılmamış sayısı, son senkron.
- **Kabul:** Kartta görünen her alan filtrelenebilir.

### Faz B5 — Testler
- Tenant izolasyon testleri (her endpoint), view testleri, imap parse birim testleri, classifier testleri.
- XSS kuralı: `body_html` ham render edilmez; arayüz yalnızca `clean_text` gösterir.
- **Kabul:** `manage.py test` tamamı yeşil.

### Faz B6 — Güvenlik ve deployment
- Secret zorunluluğu, CORS env'den; backend Dockerfile + compose servisi.
- **Kabul:** `docker compose up` ile full stack.

---

## 7. Frontend düzeltme planı

### Faz F0 — Token katmanı, fontlar, ikon seti
- `src/theme.ts`: Bölüm 3-4 token'larının tamamı (colors, categoryColors, typography, spacing, radius=0).
- Fontlar: Archivo statik ağırlıklar (subpath import), Expanded Black örnekleri (fontTools instancer scripti ile), IBM Plex Mono, Cinzel. Hardcoded hex'ler temizlenir.
- `react-native-svg` ile geometrik ikon seti (kategori pictogramları: monitor/server/database/network = kama/kare/çapraz geometri sözlüğü) ve poster bileşenleri (kama, halka, sunburst).
- **Kabul:** Kaynakta hardcoded hex/font değeri kalmaz; Türkçe glifler ve tr-TR büyük harf etiketi ekranda doğru.

### Faz F1 — Paper geçişi (anti-M3 kurallarıyla)
- Önce kapı: `npx expo install --check` + smoke test.
- Tema kırma: radius 0, elevation kapalı, 2px ink kenarlık, mono uppercase buton etiketleri (tr-TR helper).
- Ekran sırası: Login/Register → CompanyProfile → IMAPSettings → TestEmail → Applications.
- **Kabul:** Tüm ekranlar yeni temada; 44pt hedefler sağlanır.

### Faz F2 — Gerçek API (mock kaldırma)
- Auth modülü: tokenlar `expo-secure-store`, interceptor'da refresh-retry, 401'de oturum kapatma; `isLoggedIn` kalıcı session state'inden.
- Servisler gerçek modda; alan eşlemesi tek `mapApplication` fonksiyonunda; `USE_MOCK` ve mock veriler silinir.
- **Kabul:** Login→CompanyProfile akışı mock'suz; backend kapalıyken anlaşılır hata.

### Faz F3 — Kanban/Liste redesing (tasarımın vitrini)
- Mobil: tek sütun + yatay snap; web: yan yana sütunlar. Sütun başlığı: Expanded kategor adı + mono sayaç + düz renk bloğu.
- Sürükleme (`react-native-draggable-flatlist`) + zorunlu "Şu kategoriye taşı…" menüsü. Kategori değişiminde diyagonal kama süpürmesi (tek dekoratif hareket).
- Dashboard bandı (B4 summary), arama, filtre çipleri satırı, pull-to-refresh.
- Kart detay: foto-montaj kırpma üst alan (gerçek görsel), mono metaveri sütunu, durum rozeti (kama = kabul, kare = ret).
- Durumlar: skeleton, boş durum (Proun-benzeri yüzen geometri), hata (yeniden dene).
- **Kabul:** Drag + menü yolu çalışır; filtre aktifken sürükleme kısıtı açıklanır.

### Faz F4 — İki uygulama karmaşası
- `snack-auth-prototype` arşivlenir/silinir; kalıcı desenler (secure-store) ana uygulamaya taşınır.

### Faz F5 — Erişilebilirlik kapısı
- Kontrast listesi (Bölüm 3) ekranda işaretlenir; 44pt hedefler; odak durumları; dinamik yazı büyüklüğüne saygı.
- **Kabul:** Ekran ekran kontrol listesi tamam.

---

## 8. Uygulama sırası ve bağımlılıklar

| Sıra | Faz | Bağımlılık | Kabul kapısı |
|---|---|---|---|
| 1 | B0 | — | env'siz check/test yeşil |
| 2 | B1 tek model | B0 | migration temiz |
| 3 | B2 endpointler | B1 | orkestra testi |
| 4 | F0 token/font/SVG | — (paralel) | hardcoded değer kalmaz, glifler doğru |
| 5 | F1 Paper smoke + geçiş | F0 | SDK57 smoke yeşil |
| 6 | F2 gerçek API | B2 + F1 | mock'suz akış |
| 7 | B3 pipeline + NLP-1 | B1, B2 | uçtan uca sahte IMAP testi |
| 8 | F3 Kanban redesign | F2, B3 | drag+menü+filtre çalışır |
| 9 | B4 arama/summary | B1 | dashboard bandı beslenir |
| 10 | B5 testler | B2-B4 | tam yeşil |
| 11 | F5 + B6 | hepsi | erişilebilirlik + docker |

---

## 9. Riskler ve açık sorular

1. **Paper × SDK 57:** Resmî uyum beyanı yok; smoke kapısı geçilemezse token'lar korunarak gluestack copy-paste hattına geçilir.
2. **Variable font örnekleme:** Expanded ağırlıklar instancer ile statik TTF'ye çevrilir; build scripti repoda tutulur, örnekleme parametreleri (wdth/wght) belgelenir.
3. **Türkçe büyük harf:** JS `toUpperCase()` Türkçe'yi bozar; tüm etiketler tr-TR helper'dan geçer. Font seçiminde İ/ı glifleri cmap ile doğrulandı.
4. **Model birleştirme verisi:** Mevcut DB varsa tek seferlik taşıma komutu gerekir.
5. **HF modeli:** Boyut/lisans/veri belirsiz; Adapter-1 (kural tabanlı) kesintisiz çalışırken Adapter-2 sonra takılır.
6. **IMAP OAuth:** H9'da "mümkünse" olarak geçiyor; app-password varsayılanı, OAuth kapsam dışı bırakılabilir.
7. **RN-web sürükleme:** Topluluk görüşleri platform sorunları bildiriyor; web'de menü yolu birincil kalır.
8. **Dark tema:** Sonraya bırakıldı; kâğıt/mürekkep sisteminin dark karşılığı (koyu mürekkep zemin + kâğıt metin) token yapısında kolayca türetilebilir.

---

## 10. Kaynaklar

**Tasarım ilkeleri ve tarih (Revizyon 2):**
[22] MoMA — Constructivist Book denemesi (Rowell). https://www.moma.org/interactives/exhibitions/2002/russian/5_pdfs/rowell.pdf
[23] Tate — *Beat the Whites with the Red Wedge* açıklaması. https://shop.tate.org.uk/lissitzky-beat-the-whites-with-the-red-wedge/redsta1717.html
[24] MoMA — Proun koleksiyon kaydı. https://www.moma.org/collection/works/62893
[26] MoMA — Herbert Bayer sanatçı sayfası. https://www.moma.org/artists/399-herbert-bayer
[27] Bauhaus Kooperation — bauhaus.typography tanıtımı. https://bauhauskooperation.com/knowledge/publications/publikationen-zum-bauhaus/bauhaustypography/
[28] Getty AAT — Neo-Plastic. https://vocab.getty.edu/page/aat/300021262
[29] Getty AAT — Elementarist. https://vocab.getty.edu/page/aat/300021261
[30] Bauhaus Kooperation — İsviçre stili makalesi. https://bauhauskooperation.com/wissen/artikel/artikel-detail/artikel-166?cHash=fb233db352c6d72340e0a21f200d01e6
[31] Britannica — Jan Tschichold. https://kids.britannica.com/scholars/article/Jan-Tschichold/396023
[32] V&A — Cassandre *Bifur* (1929). https://collections.vam.ac.uk/item/O1414711/print-cassandre
[33] V&A — Cassandre *Normandie* (1935). https://collections.vam.ac.uk/item/O1405126/normandie-poster-cassandre
[34] Met — French Art Deco denemesi. https://www.metmuseum.org/essays/french-art-deco
[36] Tate — Futurism terim maddesi. https://www.tate.org.uk/art/art-terms/f/futurism
[37] Getty — *Tumultuous Assembly* (Fütürist tipografi). https://www.getty.edu/art/exhibitions/tumultuous
[38] Tate — Malevich *Black Square* beş bakış. https://www.tate.org.uk/art/artists/kazimir-malevich-1561/five-ways-look-malevichs-black-square
[39] MoMA — Memphis, Milan. https://www.moma.org/artists/48051-memphis-milan
[40] V&A — Weingart *Kunsthalle Basel*. https://collections.vam.ac.uk/item/O1155283/kunsthalle-basel-kunstkredit-76-77-poster-weingart-wolfgang
[46] Fontshare API (Clash Display/Satoshi lisans+languages kaydı). https://api.fontshare.com/v2/fonts
[47] Google Fonts SSS (SIL OFL). https://fonts.google.com/faq

**UX kanıtları (Revizyon 1'den korunanlar):**
[12] NNGroup — Dashboards (preattentive processing). https://www.nngroup.com/articles/dashboards-preattentive/
[13] Baymard — Applied Filters Overview. https://baymard.com/research-articles/how-to-design-applied-filters
[14] Baymard — Filters for All Displayed Info. https://baymard.com/research-articles/have-filters-for-list-item-info
[15] W3C WCAG 2.2 — SC 1.4.3 Contrast. https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html
[17] Apple HIG — Accessibility. https://developer.apple.com/design/human-interface-guidelines/accessibility
[18] Material Design 3 — Design tokens. https://m3.material.io/foundations/design-tokens

**Teknik:**
[19] React Native Paper — Theming (Context7). https://oss.callstack.com/react-native-paper/docs/guides/theming
[20] expo-google-fonts README (Context7). https://github.com/expo/google-fonts/blob/main/README.md
[21] React Native Paper — Fonts (Context7). https://oss.callstack.com/react-native-paper/docs/guides/fonts
[24] Expo SDK 57 changelog. https://expo.dev/changelog/sdk-57
[41] Linear Docs — Triage. https://linear.app/docs/triage
[42] Lever Help — Fast Resume Review. https://help.lever.co/hc/en-us/articles/20087348852893-Operating-the-Applicant-section-of-the-pipeline
[43] Lever Help — Pipeline stages. https://help.lever.co/hc/en-us/articles/20087316568477-Understanding-pipeline-stages
[44] Trello Help — Move cards or lists. https://support.atlassian.com/trello/docs/moving-cards-or-lists
[48] react-native-draggable-flatlist README. https://github.com/computerjazz/react-native-draggable-flatlist

*Not: Renk hex'leri, oran kuralları ve ekran matrisi tasarım önerisidir (tarihsel iddia değildir). Font subset/ağırlık/lisans iddiaları 10 Aralık 2026'da API+cmap ile doğrulanmıştır. Bu belge plandır; kod değişikliği içermez.*
