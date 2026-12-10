# UI ve Backend Analiz + Düzeltme Planı

**Proje:** NLP tabanlı iş başvurusu e-postalarının otomatik sınıflandırılması ve gruplandırılması (SaaS)
**Tarih:** 10 Aralık 2026 — **Revizyon 4:** Backend↔UI kapsam denetimi (her backend yeteneğinin UI temsili var mı?) + benzer ürün/kullanıcı beklentisi araştırması; Bölüm 11'deki tamamlama fazları (G1-G12) eklendi. — **Revizyon 2:** Tasarım yönü grafik tasarım tarihi araştırmasıyla kökten yenilendi. Inter ve genel "Material SaaS" yönü kullanıcı isteğiyle reddedildi; yerine Konstrüktivist editoryal dil + İsviçre ızgara disiplini, Art Deco yalnızca vitrin ekranlarında. **Revizyon 3:** Framework kararı değişti — React Native/Expo kaldırıldı, yerine **SvelteKit (Svelte 5) SPA/statik + Capacitor** geldi (Bölüm 5). Backend (Django) aynen kalır.
**Kapsam:** (1) Mevcut sistem denetimi — PROJECT_PLAN.md/README.md vaatleri vs gerçek kod. (2) Tasarım araştırması — Art Deco, Rus Konstrüktivizmi (Rodchenko, Lissitzky, Klutsis), Bauhaus, İsviçre Tipografisi, De Stijl, Fütürizm, Suprematizm, Memphis, Weingart; fontların Türkçe glif desteği makineyle doğrulandı. (3) Kabul kriterli düzeltme planı.
**Uygulama durumu (10 Aralık 2026):** B0-B6, F0-F5 ve G1-G12 tamamlandı. Backend: 65/65 test, Docker full-stack health 200. **Gerçek veri seti:** `lang-uk/recruitment-dataset-job-descriptions-english` (Hugging Face, MIT, 141.897 ilan; yazılım kategorilerine eşlenmiş 9.600 örneklem). Aynı test setinde ölçülenler: Adapter-1 (kural) Macro-F1 0.229, **Adapter-3 (TF-IDF+LR, bu veriyle eğitildi) Macro-F1 0.917 — üretim adapter'ı** (`ml/evaluate_real.py`, `ml/EVALUATION.json`, artifact `backend/ml_artifacts/tfidf_adapter3.joblib`); Adapter-2 (HF zero-shot) gerçek test alt kümesinde (240 örnek) 0.304, Adapter-4 (fine-tune DistilBERT, RTX 3050 Ti) 0.943 ancak TR probda 0.54 — üretim kararı Adapter-3 (TR prob 0.77, hafif ve açıklanabilir); tüm ölçümler `ml/EVALUATION.json`'da. Frontend: SvelteKit build temiz; Capacitor imzalı release APK üretildi (`cap build android` keystore flag'leriyle, sistem JDK 25 + Node 26.15.0 (nvm varsayılanı), `apksigner verify` ✓; bkz. `frontend/app/SIGNING.md`). İşlem günlüğü sayfası pipeline adımlarını + terminal akışını gösterir. Eski RN frontend'leri kaldırıldı.

**Yöntem notu:** Her olgusal iddia kaynaklıdır; kaynaklar Bölüm 12'dedir. Kaynaksız yorumlar "(öneri)" olarak işaretlenir. Font Türkçe desteği: Google Fonts css2 API subsetleri + indirilen TTF'lerde cmap taraması (12 Türkçe kod noktası) ile doğrulandı. Renk kontrastları WCAG 2.2 formülüyle [15] yerel olarak hesaplandı.

---

## 0. Yönetici özeti

Sistem bugün "çalışır çekirdek + çalışmayan kabuk" durumundadır:

- **Backend çekirdeği çalışıyor:** JWT auth (register/login/refresh/profile) testleriyle çalışıyor; IMAP ayrıştırma/temizleme kodu var; başvuru listeleme uçları var.
- **Vaat edilen sistemin büyük kısmı yok:** NLP modeli yok (`ml/` yok), şirket API'si yok, IMAP ayarları/test e-postası uçları yok, otomatik pipeline'ın çağıranı yok, durum/kategori güncelleme ucu yok.
- **Frontend demo durumunda:** Login/Register API'ye bağlı değil (TODO), ana ekranlar mock veriyle çalışıyor, `isLoggedIn` sabit `false`.
- **UI'ın ölçülebilir sorunları:** font hiç yüklenmemiş, ikon yok, her dosya kendi `StyleSheet`'ini ve yer yer kendi hex'lerini tanımlıyor.
- **Veri modeli ikiye bölünmüş:** `applications` ve `mailbox`ta iki farklı `EmailApplication` modeli; frontend'in beklediği alanlar (`predicted_category`, `manual_category`) ikisinde de yok.

**Güncel tasarım ve framework kararları (Revizyon 3):**

| Karar | Seçim |
|---|---|
| Ana yön | **Konstrüktivist editoryal dil + İsviçre ızgara disiplini** (Rodchenko'nun sıkı ızgarası + diyagonal gerilimi, Müller-Brockmann ızgarası omurga) |
| Art Deco | Yalnızca Login ve CompanyProfile vitrinlerinde: Cinzel başlık, pirinç ince çizgi, lacivert hero bloğu, basamaklı çerçeve. Veri ekranlarında yok |
| Fontlar | Display: **Archivo Expanded Black**; Gövde: **Archivo** 400-700; Etiket/meta: **IBM Plex Mono**; Vitrin: **Cinzel** (yalnızca 2 ekran). Inter bilinçli olarak dışlandı |
| Palet | Sıcak kâğıt `#F4F0E6` + mürekkep `#171410` + tek sinyal kırmızısı `#D92B1F`; kategori renkleri baskı mürekkepleri olarak; pirinç/lacivert yalnızca vitrinde |
| Şekil dili | Keskin köşe (radius 0), 2px mürekkep kenarlık, gölge yerine kenarlık; diyagonal kama yalnızca vurgu anlarında |
| UI altyapısı | **SvelteKit (Svelte 5) SPA/statik + Capacitor** — aynı build web + Android/iOS; kendi Svelte bileşen seti, inline SVG poster geometrisi. İlk hafta Kanban+PATCH+Android build spike'ı zorunlu kapı |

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

### 4.3 Kurulum mekaniği (web gerçekliği — Revizyon 3 ile basitleşti)

- Değişken Archivo woff2 dosyası self-host edilir; başlıklarda `font-stretch: 125%` ile Expanded Black efekti tek CSS satırıyla verilir [62]. RN'deki statik örneğe çevirme hilesi web'de gerekmez.
- IBM Plex Mono ve Cinzel statik ağırlıklarla aynı şekilde self-host edilir (veya `@fontsource-variable/archivo` / `@fontsource/ibm-plex-mono` paketleri). Yalnızca gereken ağırlıklar bundle'a girer; `font-display: swap` + splash ile yükleme durumu yönetilir.
- Türkçe glifler cmap ile doğrulandı (§4.1); büyük harf etiketlerde tr-TR dönüşüm yardımcısı kullanılır (§2.3).

---

## 5. Frontend framework kararı: SvelteKit + Capacitor (Revizyon 3)

React Native/Expo kaldırıldı. Yeni frontend: **SvelteKit (Svelte 5) SPA/statik build + Capacitor mobil kabuğu.** Aynı build hem web hosting'ine gider hem Android APK/AAB ve iOS binary'sine girer; web ve mobil için ayrı UI kodu yoktur.

### 5.1 Gerekçe ve olgunluk kanıtı

- Sürüm durumu (npm registry'den 10 Aralık 2026'da doğrulandı): Svelte 5.60.2, SvelteKit 3.5.2, Capacitor 9.1.1.
- Desen resmîdir: Kök layout'ta `ssr = false` + `@sveltejs/adapter-static` + `fallback` sayfası SPA üretir; SvelteKit dokümanı bu modun yerel mobil kabuk senaryosunda uygun olduğunu açıkça yazar [49]. Ürün SSR/SEO gerektirmediği için `+page.server.js` dosyalarına gerek yoktur; veri Django REST'ten gelir.
- Capacitor iş akışı: web build → `npx cap sync` (bundle'ı native projelere kopyalar) → `npx cap build` (imzalı AAB/APK/IPA) [50].
- Ekip Python + JS/TS biliyor; yeni dil (Rust/Dart/Kotlin) öğrenme maliyeti yok.
- Performans notu (dürüst sınır): Risk framework'te değil WebView içi performanstadır; topluluk raporları Android'de akıcılığın disiplin istediğini söyler [55][56]. Bu, ilk hafta spike'ının konusudur (§5.5).
- Mağaza riski: Apple Guideline 4.2 (repackaged website eleştirisi) Capacitor'da gömülü kod + görünür native özelliklerle yönetilir [57].

### 5.2 Karşılaştırma özeti (6 aday)

| Ölçüt | SvelteKit+Capacitor | Tauri 2 mobile | Flutter | Compose MP | NativeScript-Svelte | Ionic/Angular+Capacitor |
|---|---|---|---|---|---|---|
| Android/iOS binary | ✅ cap build | ⚠️ var, plugin olgunluğu düşük | ✅ | ✅ | ⚠️ web yok | ✅ |
| Web'de kusursuz | ✅ aynı build | ⚠️ | ⚠️ CanvasKit farkları | ❌ web Beta [53] | ❌ ayrı UI gerekir | ✅ |
| Kanban DnD | ✅ pointer tabanlı (§5.3) | ✅ (aynı web) | ⚠️ elle kurulur | ⚠️ elle kurulur | ❌ | ⚠️ |
| Tasarım sadakati | ✅✅ font-stretch/clip-path/SVG bildirimsel | ✅✅ | ⚠️ FontVariation+CustomPainter prosedürel [54] | ⚠️ | ❌ gerçek CSS değil | ✅✅ |
| Ekip becerisi uyumu | ✅ JS/TS | ❌ Rust+NDK+Xcode zinciri [51] | ❌ Dart öğrenimi | ❌ Kotlin+KMP | ⚠️ | ⚠️ Angular öğrenimi |
| Olgunluk/bakım | ✅ güncel sürümler | ⚠️ mobil hat gelişiyor | ✅ | ⚠️ web Beta | ⚠️ repo canlı ama Svelte 5 hattı RC, `latest` 1.0.32 [52] | ✅ |

Eleme özetleri: Tauri — mobil plugin olgunluğu düşük + Rust/NDK zinciri [51][55]. Flutter — ikinci seçenek; Dart öğrenme maliyeti [54]. Compose MP — web hedefi hâlâ Beta [53]. NativeScript-Svelte — repo canlı fakat Svelte 5 hattı RC etikette ve web hedefi için ayrı UI gerekir [52]. Ionic/Angular — kabuk aynı Capacitor olduğu için Angular'ın ek kazancı yoktur.

### 5.3 Kanban sürükle-bırak

HTML5 Drag and Drop API dokunmatik modalitede çalışmaz (fare temellidir) [58][59]. Bu yüzden Kanban **pointer tabanlı** `svelte-dnd-action` (0.9.81, doğrulandı) ile kurulur: sütun = dndzone, kart = item; dokunmatik destek ve `delayTouchStart` ile scroll/sürükleme çakışması yönetimi belgelenmiştir [60]. Alternatif `@dnd-kit/svelte` (0.5.3) daha genel API sunar ama 0.x'tedir. Kart bırakıldığında `finalize` olayında PATCH backend'e yazılır; hata olursa iyimser güncelleme geri alınır.

### 5.4 Token saklama (güvenlik kararı, spike'ta kapanır)

- `@capacitor/preferences` şifresizdir (iOS UserDefaults / Android SharedPreferences); resmî doküman şifreleme için secure storage yollarını gösterir [61].
- Mobilde JWT token'ları için aday: `@aparajita/capacitor-secure-storage` (8.0.1, doğrulandı) — Capacitor 9 uyumu spike'ta doğrulanır. Web'de SPA mimarisinde httpOnly cookie zor olduğundan kısa ömürlü access token + refresh deseni bilinçli kabul edilir.

### 5.5 İlk hafta spike'ı ve kaçış planı

**Spike (1 gün, zorunlu kapı):** Applications/Kanban tek ekranında `svelte-dnd-action` dokunmatik sürükleme + Django'ya PATCH + Capacitor Android build. Token saklama kararı ve secure-storage uyumu bu spike'ta kapanır.

**Kaçış planı:** (1) Web kurtarılır — aynı SPA build bağımsız web ürünü olarak yaşar, mobil ertelenir. (2) Kabuk değişir — Tauri 2 mobile veya PWABuilder/Bubblewrap (Android-only) denenir. (3) Son çare Flutter — yalnızca WebView performansı veya mağaza engeli kanıtlanırsa; tasarım dili ve REST sözleşmesi korunur, UI Dart'ta yeniden yazılır.

### 5.6 Ekran bazlı dil matrisi (korunan kararların özeti)

| Ekran | Baskın dil | Tipografi | Şekil/renk |
|---|---|---|---|
| Login | Deco vitrin + Konstrüktivist başlık | Cinzel başlık (veya Archivo Expanded), mono etiketler | Navy hero bloğu, pirinç ince çerçeve + sunburst halkası (inline SVG), kırmızı submit |
| Register | İsviçre ızgara | Archivo gövde, mono etiket | Kâğıt/ink, kırmızı submit; Deco yok |
| CompanyProfile | Deco vitrin | Cinzel şirket adı, Archivo form | Pirinç baskın süs, basamaklı çerçeve, form sade |
| IMAPSettings | Saf İsviçre + mono | Mono alan adları/host | Kama durum göstergesi, süs yok |
| TestEmail | Editoryal Konstrüktivist | Archivo Expanded başlık, mono meta | Kırmızı gönder, diyagonal kesme |
| Applications — Kanban | İsviçre ızgara + Konstrüktivist sütun başlığı | Expanded sütun başlığı + mono sayaç | Düz renk sütun bloğu; kategori değişiminde diyagonal kama süpürmesi (`clip-path` wipe) |
| Applications — Liste | İsviçre tablo disiplini | Tabular/mono meta sütunları | Sol kenar kama göstergesi |
| Kategori seçimi | De Stijl blok | Mono kısa etiketler | Kalın çerçeveli düz renk bloklar |
| Kart detay | Editoryal | Expanded başlık, mono metaveri sütunu | Kırpılmış görsel üst alan, kama durumu |

Hareket dili: Varsayılan ızgara kilitli kısa geçişler; Konstrüktivist anlar (kategori değişimi, TestEmail sonucu) diyagonal kama süpürmesiyle; Deco açılışı yalnızca Login'de. Fütürist harf dağılımı ve Memphis deseni yalnızca boş/success anlarında mikro-animasyon olarak; içerik metninde asla (erişilebilirlik sınırı).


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
- Test-email: `POST /api/test-emails/` sentetik başvuruyu sınıflandırıp kaydeder (classifier Adapter-1 bu fazda eklenir; pipeline orkestrasyonu B3'te tamamlanır).
- IMAP config modeli (host/port/username/şifreli password/folder/use_ssl/last_sync_at; şifre Fernet ile, API'de maskeli): `GET/PUT /api/mailbox/settings/`, `POST /api/mailbox/test-connection/`, `POST /api/mailbox/sync/`.
- **Kabul:** Frontend servisleri gerçek modda hatasız bağlanır.

### Faz B3 — Pipeline + NLP seam'i
- Classifier interface: `siniflandir(metin) -> (kategori, guven)`. Adapter-1 kural tabanlı (frontend classify mantığının backend karşılığı); Adapter-2 Hugging Face (`ml/` klasörü + Macro-F1 raporu).
- Pipeline: fetch → temizleme → sınıflandırma → unique Message-ID ile kayıt; `connect()`e retry/backoff.
- `PredictionHistory` modeli (auto/manual, kullanıcı, zaman).
- **Kabul:** Sahte transport ile uçtan uca test; ikinci senkronda tekrar kayıt olmaz; Adapter-2 F1 raporu üretildi (`ml/ADAPTER2_RAPORU.md`, Macro-F1 0.770) — Adapter-1 (1.000) karşısında üretimde Adapter-1 kalır kararı verildi.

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

## 7. Frontend düzeltme planı (SvelteKit + Capacitor)

Mevcut RN frontend'i (2063 satır) taşınmaz; yeni uygulama sıfırdan yazılır. Bu, kayıp değildir: taşınabilir iş mantığı ~290 satır (servis haritalama, classify kuralları) saf JS olarak aynen geçer; ekranların geri kalanı zaten TODO/mock durumundaydı. Backend sözleşmesi değişmez.

### Faz F0 — Proje iskeleti, token katmanı, fontlar
- SvelteKit projesi kurulur: `ssr = false`, `@sveltejs/adapter-static` + `fallback: 'index.html'` [49]. Klasör: `frontend/` altında yeni uygulama; eski RN uygulaması (ve snack prototipi) bu fazın sonunda arşive alınır/silinir (F4).
- `src/lib/theme.css`: Bölüm 3-4 token'larının tamamı CSS custom property olarak (`--paper`, `--ink`, `--signal`, `category-*`, spacing, radius: 0).
- Fontlar: Değişken Archivo woff2 self-host (Google Fonts variable dosyası), başlıklarda `font-stretch: 125%` ile Expanded Black efekti [62] — RN'deki statik örneğe çevirme hilesi web'de gerekmez. Gövde aynı dosyada dar genişlik; IBM Plex Mono ve Cinzel statik ağırlıklarla. Font yükleme `font-display: swap` + splash.
- SVG poster bileşenleri: kama, halka, sunburst, basamaklı çerçeve (inline SVG component'leri); kategori ikon seti aynı geometri sözlüğünden.
- **Kabul:** Token'lar tek dosyada; hardcoded hex yok; Türkçe glifler ve tr-TR büyük harf etiketi doğru render edilir.

### Faz F1 — Kendi bileşen seti + Capacitor spike'ı (kapı)
- Bileşenler: Button (mono etiket, kırmızı/ink), TextInput (2px ink kenarlık, alan altı hata), Chip (kategori çipi: renk+metin+ikon), Modal/BottomSheet, Tabs — hepsi Svelte component, Paper/RN bileşeni yok.
- **Spike (Bölüm 5.5):** Kanban tek ekranında `svelte-dnd-action` dokunmatik sürükleme + Django'ya PATCH + `npx cap sync/build` ile Android APK. Token saklama kararı (secure-storage plugin uyumu) burada kapanır.
- **Kabul:** Spike yeşilse devam; kırmızıysa kaçış planı Aşama 1 (web-only) varsayılan olur.

### Faz F2 — Gerçek API bağlantısı (mock kaldırma)
- `fetch` wrapper'ı: access token interceptor, 401'de refresh-retry, refresh düşerse logout. Token saklama: mobilde secure-storage (spike kararı), web'de kısa ömürlü access token deseni.
- Session state'i tek store'da (Svelte store); `isLoggedIn` kalıcı oturumdan türer.
- Servisler gerçek modda: `apiService` (companies, test-emails), `imapService`, `applicationService`; alan eşlemesi tek `mapApplication` fonksiyonunda, B1 sonrası şemaya göre. `USE_MOCK` sabitleri silinir.
- **Kabul:** Login→CompanyProfile akışı mock'suz; backend kapalıyken anlaşılır hata; token düz metinde saklanmaz.

### Faz F3 — Kanban/Liste redesing (tasarımın vitrini)
- Mobil: tek sütun + yatay snap (scroll-snap); web: yan yana sütunlar. Sütun başlığı: Expanded kategor adı + mono sayaç + düz renk bloğu.
- Sürükleme: `svelte-dnd-action` [60]; ek olarak zorunlu "Şu kategoriye taşı…" menüsü. Kategori değişiminde diyagonal kama süpürmesi (`clip-path` wipe).
- Dashboard bandı (B4 summary ucu), arama, filtre çipleri satırı, pull-to-refresh (mobilde).
- Kart detay: foto-montaj kırpma üst alan (gerçek görsel), mono metaveri sütunu, durum rozeti (kama = kabul, kare = ret).
- Durumlar: skeleton, boş durum (Proun-benzeri yüzen geometri), hata (yeniden dene) — hepsi standart component.
- **Kabul:** Drag + menü yolu ikisi de çalışır; filtre aktifken sürükleme kısıtı açıklanır; sayılar mono/tabular hizalı.

### Faz F4 — Eski frontend'in kapatılması
- Expo/RN uygulaması ve snack prototipi repodan kaldırılır (git geçmişinde kalır); tek frontend SvelteKit uygulaması olur. README'deki teknoloji bölümü güncellenir.

### Faz F5 — Erişilebilirlik ve WebView kapısı
- Kontrast listesi (Bölüm 3) işaretlenir; 44pt dokunma hedefleri; klavye erişilebilirliği (DnD klavye alternatifi = taşı menüsü); odak halkası 2px ink.
- WebView performansı: Kanban'da 100+ kartla akıcılık ölçümü; sorun varsa kaçış planı devreye girer.
- **Kabul:** Ekran ekran kontrol listesi + performans ölçümü tamam.


---

## 8. Uygulama sırası ve bağımlılıklar

| Sıra | Faz | Bağımlılık | Kabul kapısı |
|---|---|---|---|
| 1 | B0 | — | env'siz check/test yeşil |
| 2 | B1 tek model | B0 | migration temiz |
| 3 | B2 endpointler | B1 | orkestra testi |
| 4 | F0 SvelteKit iskeleti + token/font/SVG | — (paralel) | hardcoded değer kalmaz, glifler doğru |
| 5 | F1 bileşen seti + Capacitor spike | F0 | Kanban drag+PATCH+Android build yeşil (yeşil değilse web-only kaçış planı) |
| 6 | F2 gerçek API | B2 + F1 | mock'suz akış |
| 7 | B3 pipeline + NLP-1 | B1, B2 | uçtan uca sahte IMAP testi |
| 8 | F3 Kanban redesign | F2, B3 | drag+menü+filtre çalışır |
| 9 | B4 arama/summary | B1 | dashboard bandı beslenir |
| 10 | B5 testler | B2-B4 | tam yeşil |
| 11 | F5 + B6 | hepsi | erişilebilirlik + docker |

---

## 9. Riskler ve açık sorular

1. **WebView performansı:** Kanban'da düşük cihazlarda takılma riski topluluk raporlarında var [55][56]; F1 spike'ında ölçülür, tutmazsa kaçış planı (web-only → kabuk değişimi → Flutter) devreye girer.
2. **Secure-storage uyumu:** `@aparajita/capacitor-secure-storage` 8.0.1'in Capacitor 9 ile uyumu spike'ta doğrulanır; tutmazsa Preferences + kısa ömürlü token deseni kullanılır [61].
3. **Türkçe büyük harf:** JS `toUpperCase()` Türkçe'yi bozar; tüm etiketler tr-TR helper'dan geçer. Font seçiminde İ/ı glifleri cmap ile doğrulandı.
4. **Model birleştirme verisi:** Mevcut DB varsa tek seferlik taşıma komutu gerekir.
5. **HF modeli:** Değerlendirildi (mDeBERTa-v3-base-mnli-xnli, Macro-F1 0.770). Üretimde Adapter-1 kalıyor; HF yolu daha büyük gerçek etiketli sette yeniden değerlendirilirse alınır (`ml/ADAPTER2_RAPORU.md`).
6. **IMAP OAuth:** H9'da "mümkünse" olarak geçiyor; app-password varsayılanı, OAuth kapsam dışı bırakılabilir.
7. **Kanban sürükleme:** HTML5 DnD dokunmada çalışmaz [58][59]; `svelte-dnd-action` pointer tabanlıdır ve dokunmada `delayTouchStart` ile scroll çakışmasını yönetir [60]. Menü yolu her zaman birincil alternatif olarak kalır.
8. **Mağaza incelemesi (Apple 4.2):** Repackaged-website eleştirisine karşı gömülü kod + görünür native özellikler (paylaşım/haptics) planlanır [57].
9. **Dark tema:** Sonraya bırakıldı; kâğıt/mürekkep sisteminin dark karşılığı (koyu mürekkep zemin + kâğıt metin) token yapısında kolayca türetilebilir.

---

## 11. Kapsam Denetimi ve Tamamlama Planı (Revizyon 4)

### 11.1 Backend ↔ UI eşleme matrisi (denetim anındaki gerçek durum)

| Yetenek | Backend | UI | Durum |
|---|---|---|---|
| Register / Login / Refresh | ✅ | ✅ | Tam |
| Profil görüntüleme (`GET /auth/me/`) | ✅ | ⚠️ Kısmi (yalnız oturum için okunuyor) | — |
| Profil güncelleme (`PATCH /auth/me/`) | ✅ | ❌ Yok | **G2** |
| Parola değiştirme/sıfırlama | ❌ Yok | ❌ Yok | **G2** |
| Şirket görüntüle/güncelle | ✅ | ✅ | Tam |
| Başvuru listeleme + arama/durum/kategori filtresi | ✅ | ✅ | Tam |
| Tarih aralığı filtresi (`date_from/date_to`) | ✅ | ❌ Yok | **G6** |
| Sıralama parametresi | ❌ Sabit sıralama | ❌ Yok | **G6** |
| Başvuru detayı | ✅ | ✅ (modal) | Tam |
| CV ek metni (PDF'ten çıkarılan) | ✅ | ✅ (modal bölümü) | Tam |
| Orijinal CV dosyası (saklama/görüntüleme/indirme) | ❌ Saklanmıyor | ❌ Yok | **G3** |
| Sınıflandırma gerekçesi (neden bu kategori?) | ❌ Yalnız güven skoru | ❌ Yok | **G4** |
| Durum değiştirme | ✅ | ✅ | Tam |
| Manuel kategori düzeltme | ✅ | ✅ | Tam |
| Toplu işlem (çoklu seçim + aksiyon) | ❌ Yok | ❌ Yok | **G5** |
| Summary: toplam + kategori dağılımı | ✅ | ✅ | Tam |
| Summary: durum dağılımı (`by_status`) | ✅ | ❌ Gösterilmiyor | **G6** |
| Summary: son senkron | ✅ | ✅ | Tam |
| Test başvurusu gönderme | ✅ | ✅ | Tam |
| Doğrudan başvuru oluşturma (`POST /applications/`) | ✅ | ⚠️ Kullanılmıyor (test-email yeterli) | Bilinçli |
| IMAP ayarları (kaydet/test) | ✅ | ✅ | Tam |
| IMAP senkron (özet sonuçları) | ✅ | ⚠️ Tek satır özet | Tam sayılır |
| Değişiklik geçmişi (`PredictionHistory`) | ⚠️ Yazılıyor, okunmuyor | ❌ Yok | **G1** |
| Yapılandırılmış aday alanları (tel/beceri/deneyim) | ❌ Yok | ❌ Yok | **G7** |
| Dışa aktarma (CSV) | ❌ Yok | ❌ Yok | **G8** |
| Notlar/etiketler | ❌ Yok | ❌ Yok | **G9** |
| Başvuru silme (KVKK talebi) | ❌ Yok | ❌ Yok | **G10** |
| Kaydedilmiş görünüm/filtre kalıcılığı | — | ❌ Yok | **G11** |
| "Yeni" göstergesi | — (created_at var) | ❌ Yok | **G11** |
| Ayrıştırılamayan ek uyarısı (taranmış PDF) | ⚠️ Boş metin ayırt edilemiyor | ❌ Yok | **G12** |
| Uyumluluk ucu `/api/emails/`, Django admin, health | ✅ | — | Bilinçli (dev/uyumluluk) |

Sonuç: Çekirdek akışın iki tarafı da tam; eksikler "görünürlük" katmanında (audit, gerekçe, dosya, toplu iş, profil/parola) ve ürün beklentisi katmanında (yapılandırılmış alan, ihrac, not, silme) toplanıyor.

### 11.2 Sektör ve kullanıcı beklentisi (araştırma özeti)

- **Açık kaynak ATS standardı:** Liste ekranında arama+filtre+sütun sıralama ve toplu seçim aksiyonları; CSV dışa aktarma rol kısıtlı [63][64].
- **Parser alan seti yerleşmiş durumda:** isim, e-posta, telefon, beceriler, toplam deneyim, okul/derece, unvan, şirketler [65]. Ticari parser'lar bunu 200+ alana çıkarır [66][67].
- **Aday paneli tek merkez:** iletişim, etiketler, aktiviteler, aşama geçmişi, dosyalar (CV sekmesi) ve aksiyonlar aynı ekranda; toplu inceleme modu (yalnızca-CV sekmesi, gerekçeli advance/reject) ayrı desendir [69][70]. Arama kaydetme/sabitleme ve toplu aksiyonlar standarttır [71].
- **Güven şeffaflığı:** Alan bazlı güven skoru + düşük güvende manuel inceleme kuyruğu [68]; forumlarda "gizemli sayı" skoruna güvensizlik ve gerekçe isteği baskın **görüş** [77]. Teamtailor kriter bazlı ✓/✕/– + gerekçe desenini belgeler [72].
- **Hacim yükü şikâyeti:** İK geri bildirimlerinde bir numaralı sorun başvuru hacmi ve toplu işleme isteğidir **görüş** [76]; spreadsheet'e dışa aktarma günlük iş akışının fiilî parçasıdır.
- **OCR sınırı:** Taranmış PDF'lerde metin katmanı yoksa ayrıştırma bozulur; ürünler bunu açıkça belgeler [82], forumlarda da uyarı konusu **görüş** [78].
- **Gizlilik hukuki çerçeve:** KVKK, saklama süresinin belirsiz bırakılmasını ve hukuki sebepsiz paylaşıma bulgularıyla işaretlemiştir [79][80] — silme/anonimleştirme ürün işlevi sayılmalıdır.
- **Render CV + orijinal indirme:** Benzer açık kaynak projelerde adayın render edilmiş CV sayfaları panelde gösterilir, orijinal kısa ömürlü bağlantıyla sunulur [81].

### 11.3 Tamamlama fazları

#### P0 — Bütünlük için olmazsa olmaz

**G1 — Audit izi görünürlüğü.** Backend: `GET /api/applications/<id>/history/` (tenant kapsamlı; kind, eski/yeni kategori+durum, güven, işlemi yapan e-postası, zaman). UI: detay modalında "Geçmiş" zaman çizelgesi. Kabul: Kerem kartının manuel düzeltmesi modalda görünür; izolasyon testi.

**G2 — Profil ve parola.** UI: Şirket sayfasına "Hesabım" bölümü (ad/soyad PATCH `/auth/me/` — backend hazır). Backend: `POST /api/auth/change-password/` (mevcut parola doğrulanır, yeni parola politikası mevcut validator'larla). UI: parola değiştir formu. Kabul: yanlış mevcut parolada 400; doğru parolada eski şifre geçersiz.

**G3 — CV dosyası saklama + görüntüleme.** Yeni model `ApplicationAttachment` (application FK, dosya adı, içerik tipi, boyut, FileField → `media/attachments/`). IMAP ekleri (PDF/TXT, ek başına 5 MB sınır) kaydedilir; mevcut akışa eklenir. Endpoint: `GET /api/applications/<id>/attachments/<aid>/` (tenant kapsamlı; `Content-Disposition: attachment` + `nosniff`). UI: modalda "CV'yi aç/indır" butonu (auth'lı fetch → blob URL). Kabul: senkronlanan CV indirilebilir; başka şirketin eki 404. Güvenlik: dosya adı sanitize, çalıştırılabilir içerik servisi yok.

**G4 — Açıklanabilir sınıflandırma.** Classifier interface'i `(kategori, güven, gerekçe[])` olur; gerekçe = eşleşen anahtar kelimeler (kategori bazında). Alan: `prediction_reason` (JSONField). IMAP/test-email kayıtları doldurur. UI: modalda TAHMİN satırında gerekçe çipleri. Kabul: unit testlerde gerekçe listesi; modalda görünür. (Forumdaki "gizemli sayı" şikâyetine doğrudan cevap [77].)

**G5 — Toplu seçim + toplu aksiyon.** Backend: `POST /api/applications/bulk/` (`{ids, status?, manual_category?}`; tenant filtresi — başka şirket id'leri sessizce atlanır, her kayda history). UI: Liste görünümünde satır checkbox'ları + toplu aksiyon barı (Kabul/Ret/Kategori seçimi), Kanban'da ikinci adım olarak aynı endpoint. Kabul: izolasyon testi; tarayıcıda 2 kart seç → toplu Kabul → summary güncellenir.

**G6 — Sıralama, tarih filtresi, durum özeti görseli.** Backend: `ordering` parametresi (whitelist: `-sent_at`, `sent_at`, `-confidence_score`, `-created_at`). UI: sıralama select'i + tarih başlangıç/bitiş inputları (backend zaten hazır) + summary bandında `by_status` mini dağılımı. Kabul: test + UI doğrulaması.

#### P1 — Günlük İK akışını tamamlayan

**G7 — Yapılandırılmış aday alanları (v1).** Backend: `extracted_data` JSONField; çıkarım: telefon (TR + uluslararası regex), beceriler (classifier sözlüğünden genişletilmiş ~60 beceri), deneyim yılı ("X yıl deneyim" regex). IMAP ve test-email kayıtlarında doldurulur. UI: modalda "Aday bilgileri" bölümü (telefon `tel:` bağlantısı, beceri çipleri). Kabul: unit testler (telefon/beceri örnekleri), modalda görünüm.

**G8 — Rol denetimli CSV dışa aktarma.** Backend: `GET /api/applications/export/` (güncel filtrelerle; yalnızca `role.code == "admin"` — OpenCATS deseninde CSV site-admin ile sınırlıdır [63]; Workable'da rapor dışa aktarma ürünün parçasıdır [74]). UI: Liste üstünde "CSV indir"; rol uygunsuzsa backend 403 banner'ı. Kabul: rol matrisi testi (user 403, admin 200 + CSV başlığı).

**G9 — Notlar.** Model `ApplicationNote` (application, author, text, created). Endpoint'ler: detay altında listele/ekle. UI: modalda not bölümü (ekle + liste). Kabul: test + UI.

**G10 — Başvuru silme (KVKK).** Backend: `DELETE /api/applications/<id>/` (tenant kapsamlı; attachment dosyaları da temizlenir). UI: modalda "Başvuruyu sil" (iki aşamalı onay). Gerekçe: KVKK saklama bulguları [79][80].

**G11 — Kaydedilmiş görünüm + "yeni" rozeti.** UI-only: filtre+sıralama localStorage'da kalıcı; son görülme zamanından yeni başvurulara "YENİ" rozeti (Kanban kartı + liste satırı). Bildirim desenleri (zil/okunmamış gruplama) Teamtailor standardıdır [73]. Kabul: yenilemede filtreler korunur.

**G12 — Ayrıştırma durumu görünürlüğü.** Model: `attachment_count` alanı (migration); ek var ama metin çıkmadıysa (taranmış PDF) modalda uyarı banner'ı: "CV metni çıkarılamadı — taranmış PDF olabilir" [78][82]. Kabul: metinsiz PDF'li test senaryosu.

#### P2 — Yol haritası notu (bu plan turunda uygulanmayacak)

OCR katmanı, JD uyum skoru, aday iletişimi (şablonlu e-posta), kaynak takibi alanı, anonim tarama modu, rapor paneli, yan yana karşılaştırma, ekip davet/rol yönetimi, otomatik senkron zamanlayıcısı (cron ile `sync_imap` komutu dokümantasyonu), çoklu posta kutusu, mükerrer tespiti (aynı e-posta/telefon aday işaretleme — Workable e-posta çapraz kontrolü deseni [75]). Gerekçeler Bölüm 11.2 kaynaklarında; kapsam kararı ürün sahibinde.

### 11.4 Uygulama sırası

G1 + G4 (aynı tur: history + gerekçe) → G3 (dosya saklama) → G2 (profil/parola) → G5 + G6 (toplu iş + sıralama/filtre) → G7 (yapılandırılmış alanlar) → G8/G9/G10/G11/G12. Her faz: backend testleri + tarayıcı E2E adımı + commit. Genel kabul ölçütü: Bölüm 11.1 matrisinde "Yok" hücresi kalmaması (bilinçli istisnalar hariç) ve her P0/P1 maddesinin test + tarayıcı kanıtıyla kapanması.

---

## 12. Kaynaklar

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
[41] Linear Docs — Triage. https://linear.app/docs/triage
[42] Lever Help — Fast Resume Review. https://help.lever.co/hc/en-us/articles/20087348852893-Operating-the-Applicant-section-of-the-pipeline
[43] Lever Help — Pipeline stages. https://help.lever.co/hc/en-us/articles/20087316568477-Understanding-pipeline-stages
[44] Trello Help — Move cards or lists. https://support.atlassian.com/trello/docs/moving-cards-or-lists

**Framework kaynakları (Revizyon 3):**
[49] SvelteKit dokümanı — Single-page apps (ssr=false + adapter-static). https://svelte.dev/docs/kit/single-page-apps
[50] Capacitor dokümanı — Workflow (cap sync/build). https://capacitorjs.com/docs/basics/workflow
[51] Tauri dokümanı — Prerequisites (Rust/NDK/Xcode zinciri). https://v2.tauri.app/start/prerequisites/
[52] npm — @nativescript-community/svelte-native (latest 1.0.32; Svelte 5 hattı RC). https://registry.npmjs.org/%40nativescript-community%2Fsvelte-native/latest
[53] Compose Multiplatform README (web Beta). https://github.com/JetBrains/compose-multiplatform/blob/master/README.md
[54] Flutter dokümanı — Typography (FontVariation) + blog. https://docs.flutter.dev/ui/design/text/typography
[55] Deneyim raporu — SvelteKit+Capacitor ile mağaza yayını (Khromov). https://khromov.se/how-i-published-a-gratitude-journaling-app-for-ios-and-android-using-sveltekit-and-capacitor/
[56] Reddit r/sveltejs — SvelteKit Capacitor deneyimleri (görüş). https://www.reddit.com/r/sveltejs/comments/10slkza/sveltekit_capacitor_spa/
[57] Apple — App Review Guidelines 4.2. https://developer.apple.com/app-store/review/guidelines/
[58] MDN — HTML Drag and Drop API. https://developer.mozilla.org/en-US/docs/Web/API/HTML_Drag_and_Drop_API
[59] HTML Standard — Drag and drop. https://html.spec.whatwg.org/multipage/dnd.html
[60] GitHub — svelte-dnd-action README. https://github.com/isaacHagoel/svelte-dnd-action
[61] Capacitor dokümanı — Preferences (şifreleme sınırı). https://capacitorjs.com/docs/apis/preferences
[62] MDN — font-stretch. https://developer.mozilla.org/en-US/docs/Web/CSS/font-stretch
Sürüm doğrulaması (10 Aralık 2026, npm registry): svelte 5.60.2, @sveltejs/kit 3.5.2, @capacitor/core 9.1.1, svelte-dnd-action 0.9.81, @dnd-kit/svelte 0.5.3, @aparajita/capacitor-secure-storage 8.0.1.

**Ürün araştırması kaynakları (Revizyon 4):**
[63] OpenCATS belgeleri — Screens in depth (toplu seçim, rol kısıtlı CSV). https://documentation.opencats.org/using-the-software/screens-in-depth
[64] OpenCATS — Genel özellikler ve toplu işlem uyarısı. https://documentation.opencats.org/introduction-and-overview
[65] GitHub — pyresparser (çıkarılan alan seti). https://github.com/OmkarPathak/pyresparser
[66] Affinda — Resume Parser ürün sayfası. https://affinda.com/resume-parser
[67] RChilli — Desteklenen özgeçmiş alanları (200+ alan). https://help.rchilli.com/hc/en-us/articles/61520309257753-What-resume-fields-are-supported-by-RChilli-Resume-Parser
[68] RChilli — Confidence Score (alan bazlı güven, QA kuyruğu). https://help.rchilli.com/hc/en-us/articles/19136594954905-What-is-a-Confidence-Score-in-RChilli
[69] Ashby — Candidate Profile belgeleri. https://docs.ashbyhq.com/candidate-profile
[70] Ashby — Application Review belgeleri (toplu inceleme modu). https://docs.ashbyhq.com/application-review
[71] Ashby — Candidate Search belgeleri (kaydedilmiş aramalar, toplu aksiyonlar). https://docs.ashbyhq.com/candidate-search
[72] Teamtailor — Co-pilot screening (kriter gerekçesi). https://support.teamtailor.com/en/articles/10209597-co-pilot-candidate-screening
[73] Teamtailor — Bildirimler. https://support.teamtailor.com/en/articles/865056-change-your-notifications
[74] Workable — Özellikler (roller, audit, dışa aktarma). https://workable.com/features
[75] Workable blogu — Toplu CV yükleme ve mükerrer kontrolü. https://resources.workable.com/backstage/bulk-resume-upload
[76] Reddit r/recruiting — ATS kullanmayanlar için toplu tarama arayışı (görüş). https://www.reddit.com/r/recruiting/comments/1h6pbd9/ats_for_systems_that_dont_use_it
[77] Reddit r/SaaS — "Gizemli sayı" skoruna karşı şeffaflık isteği (görüş). https://www.reddit.com/r/SaaS/comments/1vidlhr/i_built_a_ai_resume_screening_for_recruiters_please/
[78] Reddit r/Recruitment — PDF metin katmanı/OCR uyarısı (görüş). https://www.reddit.com/r/Recruitment/comments/1ljmpr5/how_much_does_formatting_matter_with_ats_systems/
[79] KVKK Kurul Kararı 2021/670 (saklama muğlaklığı bulgusu). https://kvkk.gov.tr/Icerik/7136/2021-670
[80] KVKK İçerik/5410 (hukuki sebepsiz paylaşım tespiti). https://kvkk.gov.tr/Icerik/5410/Is-Basvurusu-Surecinde-Islenen-Kisisel-Verilerin-Hukuka-Aykiri-Sekilde-Paylasilmasi
[81] GitHub — ai-resume-screener-ats-platform (render CV, audit, bildirim). https://github.com/mominalix/ai-resume-screener-ats-platform
[82] Ashby — Bulk/email import (taranmış PDF ayrıştırılamaması belgesi). https://docs.ashbyhq.com/bulk-import-email-import

*Not: Renk hex'leri, oran kuralları ve ekran matrisi tasarım önerisidir (tarihsel iddia değildir). Font subset/ağırlık/lisans iddiaları 10 Aralık 2026'da API+cmap ile doğrulanmıştır. Reddit/forum görüşleri olgu değil deneyim anlatımıdır; üretici yüzdeleri üretici iddiasıdır. Bu belge plandır; kod değişikliği içermez.*
