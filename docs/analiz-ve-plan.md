# UI ve Backend Analiz + Düzeltme Planı

**Proje:** NLP tabanlı iş başvurusu e-postalarının otomatik sınıflandırılması ve gruplandırılması (SaaS)
**Tarih:** 10 Aralık 2026
**Kapsam:** (1) Mevcut sistemin denetimi — PROJECT_PLAN.md ve README.md'de vaat edilenler ile gerçek kodun karşılaştırılması. (2) İnternet araştırması — kanıtlanmış tasarım ilkeleri, renk paleti, tipografi, React Native UI kütüphanesi seçimi (Context7 ile doğrulanmış). (3) Eksikleri kapatacak, uygulanabilir ve kabul kriterli plan.
**Yöntem notu:** Kod denetimi dosya dosya yapıldı; backend doğrulaması 7/7 test ve Django system check ile, frontend 26 dosyada parse + 49 göreli import kontrolü ile tekrarlandı. Tasarım iddiaları birincil kaynaklara dayanır; kaynak numaraları `[n]` ile gösterilir ve Bölüm 13'te listelenir. Kaynaksız yorumlar "(öneri)" olarak işaretlenmiştir.

---

## 0. Yönetici özeti

Sistem bugün "çalışır çekirdek + çalışmayan kabuk" durumundadır:

- **Backend çekirdeği çalışıyor:** JWT auth akışı (register/login/refresh/profile) testleriyle çalışıyor; IMAP ayrıştırma/temizleme kodu var; başvuru listeleme uçları var.
- **Vaat edilen sistemin büyük kısmı yok:** NLP modeli yok (`ml/` klasörü bile yok), şirket API'si yok, IMAP ayarları/test e-postası uçları yok, otomatik pipeline'ın çağıranı yok, durum/kategori güncelleme ucu yok.
- **Frontend demo durumunda:** Login/Register API'ye bağlı değil (TODO + `console.log`), ana ekranlar mock veriyle çalışıyor, `isLoggedIn` sabit `false`.
- **UI'ın "iğrenç" bulunmasının kök nedeni ölçülebilir:** font hiç yüklenmemiş, ikon seti yok, her dosya kendi `StyleSheet`'ini ve yer yer kendi hex renklerini tanımlıyor; tasarım sistemi yok.
- **Veri modeli ikiye bölünmüş:** `applications` ve `mailbox` uygulamalarında aynı kavram için iki farklı `EmailApplication` modeli var; frontend'in beklediği alanlar (`predicted_category`, `manual_category`) iki modelde de yok.

**Alınan tasarım kararları (bu planın önerisi):**

| Karar | Seçim | Gerekçe (özet) |
|---|---|---|
| Tasarım ilkeleri | Material Design 3 + NNGroup dashboard ilkeleri | Rol/token mimarisi hazır [6]; dashboard "tek bakışta karar" ilkesi [1] |
| Renk paleti | M3 rol şemasına oturtulmuş light palet, primary `#1D4ED8` | Tüm metin çiftleri WCAG AA ≥4.5:1 hesaplandı [7] |
| Font | **Inter** (400/500/600/700) | Ekran okunabilirliği + tabular numbers [12] |
| UI kütüphanesi | **React Native Paper** (MD3 tema override) + özel Kanban | Form/liste bileşenleri hazır; SDK 57 smoke testi kapısı şart |
| Kanban deseni | Mobilde tek sütun + yatay snap; sürüklemeye ek "kategoriye taşı" menüsü zorunlu | NNGroup + Trello/Topluluk kanıtı [1][29][33] |

---

## 1. Mevcut durum denetimi

### 1.1 Backend: vaat (PROJECT_PLAN.md) vs gerçek

| Hafta vaadi | Durum | Kanıt / açıklama |
|---|---|---|
| H1: Django+DRF, custom User, PostgreSQL, ER | ✅ Var | `backend/accounts`, `backend/companies`, `database/schema` |
| H2: Register/Login/Refresh/Profile API, JWT | ✅ Var + testli | `backend/accounts/urls.py`; 7 test geçiyor |
| H3: Company servisleri + şirket bazlı erişim | ❌ Yok | `companies/` uygulamasında views yok (stub), `config/urls.py`'de companies rotası yok. Frontend `GET/PATCH /companies/:id/` çağırıyor → kesin 404 |
| H3: SMTP test maili simülatörü | ❌ Yok | Backend ucu yok; frontend `POST /test-emails/` bekliyor |
| H4: IMAP bağlantısı, MIME ayrıştırma | ⚠️ Kısmi | `mailbox/imap_service.py` ayrıştırma/temizleme/kayıt yapıyor **ama çağıran yok**: endpoint de management command de yok. Fonksiyon ölü kod durumunda |
| H4: Application tablosu + Message-ID Unique | ⚠️ İkiye bölünmüş | Hem `applications.EmailApplication` hem `mailbox.EmailApplication` var; unique constraint sadece mailbox modelinde |
| H5: Hugging Face NLP modeli + Macro-F1 ölçümü | ❌ Yok | `ml/` klasörü yok; model, inference kodu, değerlendirme scripti yok |
| H6: Otomatik pipeline (IMAP→temizleme→NLP→kayıt), retry | ❌ Yok | Pipeline orkestrasyonu yok; NLP adımı olmadığı için kurulamaz durumda |
| H6: Kabul/Ret/Beklemede aksiyonları + audit/history | ❌ Yok | Durum güncelleme ucu yok; history/audit modeli yok |
| H7: Arama/filtre/pagination API | ⚠️ Kısmi | Pagination ayarı var; mailbox liste görünümünde yalnızca `status` filtresi + konu araması var; applications görünümünde arama yok; frontend'de arama arayüzü de yok |
| H8: NLP inference API, confidence, manuel düzeltme | ❌ Yok | Inference yok; `confidence_score` alanı var ama üreten kod yok; manuel kategori alanı modelde yok; `PATCH /applications/:id/` ucu yok (ListCreate only) |
| H9: Dinamik IMAP ayarları, şifreli kimlik bilgisi | ❌ Yok | Şirket IMAP config modeli yok; şifreleme yok; frontend'in beklediği `/mailbox/settings/` ve `/mailbox/test-connection/` uçları yok |
| H10: Tenant izolasyon + XSS testleri, sentetik veri scripti | ❌ Yok | İzolasyon kodu kısmen var (queryset filtreleri) ama testi yok; CSV/SMTP scripti yok |
| H11: API testleri, logging, performans | ⚠️ Yetersiz | Yalnızca accounts testleri var (7 test); mailbox/applications/companies testleri stub; özel LOGGING ayarı yok |
| H12: Docker production, APK | ❌ Yok | Backend Dockerfile yok; compose'da yalnızca PostgreSQL servisi var |

### 1.2 Frontend ↔ backend uyumsuzlukları (uç bazında)

| Frontend çağrısı | Backend karşılığı | Sonuç |
|---|---|---|
| Login (`handleLogin`) | `POST /api/auth/login/` var ama çağrılmıyor — kod `console.log` TODO [LoginScreen.js] | Giriş hiç çalışmıyor |
| Register (`handleRegister`) | `POST /api/auth/register/` var ama çağrılmıyor — TODO [RegisterScreen.js] | Kayıt hiç çalışmıyor |
| `getCompany`, `updateCompany` (`apiService.js`) | companies API yok | 404 |
| `sendTestEmail` (`apiService.js`) | `/test-emails/` ucu yok | 404 |
| `getApplications` (gerçek mod) | `GET /api/applications/` var ✅ ama alan eşlemesi uyumsuz (frontend `sender_name`, `predicted_category`, `manual_category` bekler; modelde `predicted_position` var, diğerleri yok) | Veriler yanlış/boş görünür |
| `updateApplicationCategory` (gerçek mod) | `PATCH /api/applications/:id/` yok | 405/404 |
| `getImapSettings`, `saveImapSettings`, `testImapConnection` (gerçek mod) | `/mailbox/settings/`, `/mailbox/test-connection/` yok | 404 |
| — (frontend hiç çağırmıyor) | `GET /api/emails/` (mailbox viewset, tenant filtreli) var | Gerçek uç kullanılmıyor; ekranlar mock'ta |
| Token saklama | `setSession` var ama hiç çağrılmıyor; saklama `AsyncStorage` (şifresiz) | Oturum akışı ölü; refresh interceptor yok |

Ayrıca `applicationService` ve `imapService` dosyalarında `USE_MOCK = true` sabit; ekranlar 250-800 ms sahte gecikmeler ve `mockApplications` verisiyle besleniyor.

### 1.3 UI denetimi (ölçülebilir bulgular)

- **Font yüklenmemiş:** Tüm kaynakta `fontFamily` kullanımı sıfır. Expo-Go/sistem fontuna düşülüyor; tipografi hiyerarşisi yalnızca boyut/ağırlık değişimiyle kurulmaya çalışılmış (28/26/15/14/12 gibi dağınık değerler).
- **İkon yok:** `vector-icons` kullanımı sıfır; görsel dil yalnızca metin ve emojiden ibaret (örn. Login başlığında "👋").
- **Tasarım sistemi yok:** 13 dosyada ayrı ayrı `StyleSheet.create`. `constants/colors.js` dışında 9 dosyada hardcoded hex var (ApplicationCard, KanbanBoard, ImapSettingsScreen banner renkleri).
- **`ImapSettingsScreen.js` 469 satır**, kendi TextInput stillerini yeniden tanımlıyor; projedeki `CustomInput` bileşenini kullanmıyor.
- **Durumlar eksik:** skeleton/empty-state standardı yok, hata gösterimi ekran bazında farklı, pull-to-refresh ve arama yok.
- **Kanban etkileşimi yok:** Sürükle-bırak yok; kategori değişimi yalnızca modal ile yapılabiliyor.
- **İki frontend uygulaması:** `frontend/email-gruplama-app` (ana) ve `frontend/snack-auth-prototype` (zustand + secure-store kullanan prototip). Auth/state desenleri prototipte var, ana uygulamada yok.

### 1.4 Veri modeli sorunu

İki `EmailApplication` modeli çakışıyor:

| Alan | `applications.EmailApplication` | `mailbox.EmailApplication` |
|---|---|---|
| Gönderen | `sender_email` | `sender_name`, `sender_email` |
| Gövde | `body` | `body_text`, `body_html`, `clean_text` |
| Tahmin | `predicted_position`, `confidence_score` | yok |
| Durum enum | NEW/REVIEWED/INTERVIEW/REJECTED/ACCEPTED | NEW/PROCESSED/FAILED |
| IMAP kimliği | yok | `mailbox`, `uid_validity`, `uid`, `message_id` + unique'ler |
| Manuel kategori | yok | yok |

Frontend Kanban kategorileri (Frontend/Backend/Data/Network/Sınıflandırılmamış) iki modelin status enum'larıyla da eşleşmiyor; süreç aşaması (status) ile NLP kategorisi aynı eksende karıştırılmış [40 ilkesi, bkz. Bölüm 2.6].

---

## 2. Tasarım ilkeleri (araştırma bulguları)

### 2.1 Dashboard = tek bakışta karar ekranı

NNGroup dashboard'ı "hızla üzerinde eyleme geçilebilen, tek sayfalık görselleştirme koleksiyonu" olarak tanımlar; amaç keşif değil minimum bilişsel yükle hızlı tüketimdir [1]. Bu üründe Applications ana ekranı, toplam başvuru / kategoriye göre dağılım / sınıflandırılmamış sayısı / son IMAP senkron zamanı gibi az sayıda kritik sayıyı üstte göstermeli; detay ikinci seviyede olmalı (öneri).

### 2.2 Renk tek başına kategori göstermez

Uzunluk ve 2B konum miktarı en hızlı ileten preattentive niteliklerdir; renk ise kategorik gruplama içindir [1]. Renk körlüğü (~erkeklerde %8) yaygın olduğundan renk tek başına kullanılmamalı; her kategori çipi **renk + metin etiketi + sabit ikon** birlikte taşımalıdır. Pasta/donut gibi alan/açı grafikleri nicel ilişkiyi zayıf iletir; dağılım yatay bar + yüzde metniyle gösterilmelidir [1].

### 2.3 Filtre görünürlüğü (Baymard)

Aktif filtreler liste üzerinde özetlenmezse kullanıcı filtreyi unutur ve sonucu yanlış yorumlar; çözüm "Applied Filters Overview": aktif filtre çipleri + tek dokunuşla kaldırma [4]. Kartta gösterilen her alan için filtre sunulmalıdır; benchmark'ta sitelerin %38'i bunu yapmıyor ve kullanıcılar vazgeçiyor [5].

### 2.4 Karmaşık uygulama ilkeleri (NNGroup)

[2]: (1) Yaparak öğrenme — uzun işlemlerde ara sonuç göster (IMAP "test ediliyor → başarılı/başarısız"). (2) Staged disclosure — ileri ayarları (port/TLS) yalnızca ilgili olduğunda göster. (3) Birincil↔ikincil geçişi kolaylaştır — kart detayı ana ekrandan ayrılmadan bottom-sheet/peek ile açılsın. (4) Kargaşayı azaltmak bazen vurgulamaktan etkilidir.

### 2.5 Kullanılabilirlik sezgiselleri (NNGroup)

[3]: Sistem durumu görünürlüğü (sonuçsuz işlem olmaz), tanıma > hatırlama (kategori seçeneklerinde açıklama görünür olsun), esneklik/verimlilik (toplu seçim, web'de kısayol), estetik ve minimalist tasarım.

### 2.6 Referans ürün desenleri

- **Linear:** Board ⇄ Liste aynı veri, tek tuşla geçiş [34]; Triage kuyruğu deseni — gelen iş önce triyajda bekler [35]. Bu, "Sınıflandırılmamış" kategorisinin birebir karşılığıdır (öneri).
- **Lever (ATS):** Pipeline aşamaları yatay şeritte listelenir ve listeyi filtreler [38]; toplu seçim + toplu aşama değişimi [39]; Fast Resume Review: tek kart, tek karar akışı [40]. Düşük güven skorlu tahminler için "insan düzeltme kuyruğu" olarak Fast Review deseni önerilir.
- **Trello:** Sürüklemeye ek olarak bağlam menüsünden "Move" zorunlu alternatiftir [29]; filtre aktifken sürükleme sınırlanır ve bu kullanıcıya açıklanır [37].
- **Notion:** Aynı veride board/table/list görünümleri filtre+sıralama ile var olur; kart yoğunluğu (küçük/orta/büyük) seçilebilir [36].
- **Aşama ≠ kategori:** Süreç aşaması (Yeni/İnceleniyor/...) ile NLP kategorisi (Frontend/Backend/...) farklı eksenlerdir; aynı Kanban ekseninde karıştırılmamalıdır (öneri).

### 2.7 Erişilebilirlik taban çizgileri

WCAG 2.2 AA: normal metin ≥4.5:1, büyük metin ≥3:1 [7]; anlam taşıyan UI öğeleri ≥3:1 [8]. Dokunma hedefi: Apple HIG varsayılan 44×44 pt [9]; WCAG yasal tabanı 24px [10]. Öneri: 44pt standardı benimsenir.

### 2.8 Token disiplini

Tasarım token'ı, ad+değerden oluşan küçük yeniden kullanılabilir tasarım kararıdır; hard-coded hex/fontFamily yerine token kullanılır [11]. Bu projedeki karşılığı: tek `theme.ts` (`colors`, `typography`, `spacing`, `radius`) — Bölüm 3-5 bu dosyanın içeriğidir.

---

## 3. Renk paleti (light tema, M3 rol şeması)

Palet, Material Design 3'ün 26 rol mimarisine [6] oturtulmuştur. Kontrastlar WCAG 2.2 formülüyle [7] hesaplandı. Renkler rol çiftleri hâlinde kullanılmalıdır; yanlış eşleşme kontrastı bozar [6].

### 3.1 Ana token'lar

| Token | Hex | Kullanım | Kontrast (hesaplandı) |
|---|---|---|---|
| `primary` | `#1D4ED8` | Ana buton, aktif durum, link | beyaz metinle 6.70:1 ✓ |
| `onPrimary` | `#FFFFFF` | primary üzeri metin/ikon | 6.70:1 ✓ |
| `primaryContainer` | `#DBEAFE` | Seçili çip, vurgu arka planı | `#1D4ED8` ile 5.49:1 ✓ |
| `onPrimaryContainer` | `#1E3A8A` | primaryContainer üzeri metin | 8.49:1 ✓ |
| `secondary` | `#0F766E` | İkincil eylem | beyaz metinle 5.47:1 ✓ |
| `secondaryContainer` | `#CCFBF1` | Tonal buton arka planı | `#115E59` ile 6.73:1 ✓ |
| `surface` | `#F8F9FC` | Ekran arka planı | onSurface ile 16.90:1 ✓ |
| `surfaceContainerLowest` | `#FFFFFF` | Kart arka planı | onSurfaceVariant ile 7.53:1 ✓ |
| `surfaceContainerLow` | `#F1F4F9` | Grup arka planı | — |
| `surfaceContainer` | `#EEF0F6` | Kanban sütun arka planı | — |
| `surfaceContainerHigh` | `#E5E8ED` | Sürükleme anı sütun vurgusu | — |
| `surfaceContainerHighest` | `#DDE3EA` | Disabled yüzeyi | — |
| `onSurface` | `#14181F` | Ana metin | 16.90:1 ✓ |
| `onSurfaceVariant` | `#4A5568` | İkincil/meta metin | 7.53:1 ✓ |
| `outline` | `#94A3B8` | Kenarlık | ≥3:1 [8] |
| `outlineVariant` | `#CBD5E1` | Hafif ayraç | — |
| `error` / `errorContainer` | `#B42318` / `#FEE4E2` | Hata metni/banner | birbiriyle 6.57:1 / 5.45:1 ✓ |
| `success` / `successContainer` | `#16794C` / `#DCFCE7` | Başarı ("IMAP bağlandı") | 5.42:1 / 6.49:1 ✓ |
| `warning` / `warningContainer` | `#B45309` / `#FEF3C7` | Uyarı ("sınıflandırılmamış: 12") | 5.02:1 / 6.37:1 ✓ |

Not: Mevcut `#4F46E5` indigo yerine `#1D4ED8` seçildi; ikisi de mavi ailede ama yeni değer semantic çiftleriyle (container kontrastları) tutarlı ve İK SaaS tonunda daha kurumsaldır (öneri).

### 3.2 Kategori token'ları

Kategori renkleri M3 rolü değildir; `category.*` altında ayrı tutulur, primary/secondary ile karıştırılmaz [6].

| Kategori | Metin | Arka plan | İkon/nokta | Kontrast (metin/arka plan) |
|---|---|---|---|---|
| Frontend | `#075985` | `#E0F2FE` | `#0284C7` | 6.59:1 ✓ |
| Backend | `#5B21B6` | `#EDE9FE` | `#7C3AED` | 7.57:1 ✓ |
| Data | `#065F46` | `#D1FAE5` | `#059669` | 6.78:1 ✓ |
| Network | `#9A3412` | `#FFEDD5` | `#EA580C` | 6.38:1 ✓ |
| Sınıflandırılmamış | `#334155` | `#E2E8F0` | `#64748B` | 8.40:1 ✓ |

Zorunlu eşlik: her çipte kategori adı (metin) + sabit ikon (örn. monitor/server/database/network/help-circle) birlikte bulunur [1].

### 3.3 Dark tema

İlk sürümde yalnız light tema yapılır; light token seti tamamlanmadan dark'a geçilmez (öneri). Dark token karşılıkları hazırdır: `surface #0B1220`, `surfaceContainer #131C2E`, `onSurface #F8FAFC` (17.89:1 ✓), `onSurfaceVariant #94A3B8` (7.30:1 ✓), `primary #60A5FA` + koyu `onPrimary`, kategori tint'leri `#7DD3FC/#C4B5FD/#6EE7B7/#FDBA74/#CBD5E1` (9.46-11.76:1 ✓).

---

## 4. Tipografi

**Ana font: Inter.** Üreticisi, ekranlar için tasarlandığını ve yüksek x-height ile küçük metin okunabilirliğini vurguladığını belirtir; tabular numbers sunar [12]. Liste/dashboard'da tarih/sayı hizalama titremesini önlemesi kritik değerdir. Tek font ailesi, bundle yükünü azaltır (öneri).

| Token | Boyut | Satır | Weight | Kullanım |
|---|---|---|---|---|
| `headlineSmall` | 24 | 32 | 600 | Ekran başlığı |
| `titleLarge` | 22 | 28 | 600 | Login/Register başlığı |
| `titleMedium` | 16 | 24 | 500 | Kart başlığı, bölüm başlığı |
| `titleSmall` | 14 | 20 | 500 | Liste satırı başlığı |
| `bodyLarge` | 16 | 24 | 400 | Form etiketi, gövde önizleme |
| `bodyMedium` | 14 | 20 | 400 | Kart gövdesi, meta |
| `bodySmall` | 12 | 16 | 400 | Zaman damgası |
| `labelLarge` | 14 | 20 | 500 | Buton metni |
| `labelMedium` | 12 | 16 | 500 | Çip etiketi |
| `labelSmall` | 11 | 16 | 500 | Rozet |

Ölçek, M3 type scale token'larından türetilmiştir [15]; `display*`/`headlineLarge` yoğun SaaS ekranında kullanılmaz (öneri).

**Expo kurulumu (Context7 ile doğrulandı [16]):**

```bash
npx expo install @expo-google-fonts/inter expo-font
```

- Her ağırlık **kendi alt yolundan** import edilir (`@expo-google-fonts/inter/Inter_400Regular` vb.); kök import kullanılmayan stilleri de bundle'a çeker.
- Yalnızca 4 ağırlık: `Inter_400Regular`, `Inter_500Medium`, `Inter_600SemiBold`, `Inter_700Bold`.
- Font asenkron yüklenir; splash/loading durumu yönetilir. React Native'de her ağırlık ayrı `fontFamily` adıdır.

---

## 5. UI kütüphanesi kararı: React Native Paper

| Kriter | React Native Paper | Tamagui | NativeWind | gluestack-ui |
|---|---|---|---|---|
| Yaklaşım | MD3 bileşen kütüphanesi [19] | Styling + derleyici [20] | Tailwind→RN [21] | Copy-paste bileşen [22] |
| npm güncel | 5.15.5 (3.78 MB) [23] | 3.3.3 (5.37 MB + ağaç) [24] | 4.2.7 (0.34 MB) [25] | Eski hat 1.1.73 [26] |
| Form/liste bileşenleri | Hazır (TextInput hata/float, Button, Chip) [19] | Hazır, eğri yüksek [20] | Yok, hepsi elle | Hazır (kopyala) [22] |
| Expo SDK 57 kanıtı | Peer geniş; SDK57'ye özgü resmi beyan yok — **smoke test şart** [23] | RN 0.88 devDep; derleyici+Metro plugin [20][24] | v5 Expo 57 dokümanı var ama stabil hat hâlâ 4.2.7; v5 RC [21][25] | İkincil duyuru kanıtı [27]; sürüm ikiliği riski [22][26] |
| Kanban/drag-drop | Yok → özel bileşen | Yok | Yok | Yok |

**Karar (öneri): React Native Paper + kendi token katmanı + özel Kanban.** Gerekçe: ekranların çoğunluğu form ve liste; Paper bunları erişilebilir hazır bileşenle verir ve tema `MD3LightTheme` spread'iyle Bölüm 3-4 token'larına tek noktadan bağlanır [19][6]. Tamagui'nin derleyici karmaşıklığı ve NativeWind'in bileşensizliği bu projenin zaman/beceri bütçesinde risk yaratır [20][21][25]. Kaçış planı: token isimleri sabit kaldığı için ileride NativeWind v4'e kademeli geçiş maliyeti sınırlıdır.

**Zorunlu kapı:** Kurulum öncesi `npx expo install --check` + RN 0.86 (SDK 57 [18]) ile web ve emülatör smoke testi; geçmeden Paper geçişine başlanmaz (risk, Bölüm 11).

**Kanban kütüphanesi:** `react-native-draggable-flatlist` (Reanimated + Gesture Handler; peer'lar SDK 57'de bundle'lı [18][28]). İç içe liste kullanımında performans uyarısı belgelenmiştir [28]; bu yüzden mobilde tek-sütun deseni tercih edilir (Bölüm 6). Topluluk görüşleri: 20'den fazla öğeli sürüklenebilir listenin UX sorunu olduğu [31], RN-web sürüklemede platform ayrımı gerektiği [33] — bu yüzden web'de sürükleme kritik yol yapılmaz.

---

## 6. Hedef Kanban/Liste deseni

1. **Mobil (dar ekran):** Her seferde 1 sütun tam genişlik + yatay swipe/snap. Sütun başlığı: kategori adı + ikon + sayaç + renk bandı [1].
2. **Geniş ekran/web:** Sütunlar yan yana; her sütun kendi scroll kabında.
3. **"Kategoriye taşı…" menüsü zorunlu:** Sürüklemeye ek olarak kart menüsünden taşıma her zaman sunulur [29]. Filtre aktifken sürükleme kısıtlanırsa nedeni açıklanır [37].
4. **Triage kuyruğu:** "Sınıflandırılmamış" ayrı kuyruk; düşük güven skorlu kartlar tek kart/tek karar (Fast Review) akışıyla hızlıca atanır [35][40].
5. **Filtre çipleri sürekli görünür:** Aktif filtreler başlık altında çiplerle gösterilir, tek dokunuşla kaldırılır [4]. Kartta görünen her alan filtrelenebilir [5].
6. **Durum görünürlüğü:** Sütun sayaçları toplamları her zaman görünür; boş sütunda boş-durum mesajı [3].
7. **Dashboard bandı:** Ekran üstünde az sayıda kritik sayı (toplam, dağılım yatay barı, sınıflandırılmamış sayısı, son senkron) [1].

---

## 7. Backend düzeltme planı

Tasarım dili (codebase-design): Her iş bir **modül**dür; küçük **interface**, derin **implementation**. Değişkenlik yalnızca gerçek seam'lerde (classifier, IMAP transport) tutulur; bir adapter'lı seam hipotetiktir.

### Faz B0 — Çalışma zemini (ön şart)
- `settings.py`: `POSTGRES_HOST` boşsa sqlite fallback (yerel geliştirme/test), doluysa mevcut Neon/Postgres davranışı. `DEBUG` varsayılanı üretimde güvenli değere çekilir (env zorlaması prod'da).
- `LOGGING` yapılandırması eklenir (H11 vaadi); `.env.example` güncel gerçek değişkenlerle yenilenir.
- **Kabul:** `.env` olmadan `manage.py check/test` sqlite ile geçer; env verildiğinde Postgres davranışı değişmez.

### Faz B1 — Tek başvuru modeli (veri modeli birleştirme)
- `mailbox.EmailApplication` ve `applications.EmailApplication` tek modelde birleşir: `applications.EmailApplication` kanonik olur; IMAP alanları (`mailbox`, `uid_validity`, `uid`, `message_id` + unique'ler, `sender_name`, `body_html`, `clean_text`) ve tahmin alanları (`predicted_category`, `manual_category`, `confidence_score`) aynı modelde toplanır. `status` (süreç: NEW/REVIEWED/INTERVIEW/REJECTED/ACCEPTED) ile `predicted_category` (NLP) ayrı alanlar olarak kalır (Bölüm 2.6 ilkesi).
- `mailbox` uygulaması modelden arındırılıp yalnızca IMAP **modülü**ne dönüşür (interface: `fetch_new_emails(company, config) -> ozet`; implementation: imap_service). Endpointler tek viewset'e bağlanır: `GET /api/applications/` (liste+detay), `PATCH` (status, manual_category).
- **Kabul:** Tek model; iki uygulama da `check` hatasız; mevcut testler + yeni model testleri geçer; veri göçü için migration yazar (mevcut DB'de mailbox tablosu varsa taşınır).

### Faz B2 — Eksik endpointler
- **Companies API:** `GET/PATCH /api/companies/<id>/` (yalnızca kendi şirketi; rol kontrolü), liste yok (multi-tenant).
- **Test-email:** `POST /api/test-emails/` — sentetik başvuruyu aynı pipeline'a sokar (kayıt + sınıflandırma); SMTP'ye gerçekten göndermez, arayüzde "test verisi" olarak işaretler.
- **IMAP ayarları:** Şirket başına config modeli (`ImapConfig`): host, port, username, şifreli password (uygulama anahtarıyla Fernet/benzeri şifreleme; düz metin asla DB'ye yazılmaz), folder, use_ssl, last_sync_at. Uçlar: `GET/PUT /api/mailbox/settings/`, `POST /api/mailbox/test-connection/` (imap_service.connect), `POST /api/mailbox/sync/` (B3 pipeline tetikleyicisi).
- **Kabul:** Frontend `apiService` ve `imapService` gerçek modda bu uçlara hatasız bağlanır; şifre DB'de şifreli, API cevabında maskeli (`••••`).

### Faz B3 — Pipeline + NLP seam'i
- **Classifier seam'i:** Interface: `siniflandir(metin) -> (kategori, guven_skori)`. Adapter-1: kural/anahtar-kelime tabanlı (mevcut frontend `classify.js` mantığının backend karşılığı; bugün için yeterli ve test edilebilir). Adapter-2: Hugging Face modeli (`ml/` klasörü: model dosyası/kartı + `train` ve `evaluate` scriptleri, Macro-F1 raporu). Seam değişiminde çağıranlar etkilenmez.
- **Pipeline modülü:** Interface: `senkronize_et(company) -> {cekilen, kaydedilen, atlanan, hata}`. Sıra: IMAP fetch → HTML temizleme → sınıflandırma → kayıt (unique Message-ID ile tekillik) → durum kaydı. `connect()` hata sınıflarına retry/backoff eklenir.
- **History:** `PredictionHistory` modeli: başvuru, eski tahmin, yeni tahmin, tip (auto/manual), kullanıcı, zaman. Manuel düzeltme (`PATCH manual_category`) buraya yazar.
- **Kabul:** Sahte IMAP sunucusuyla (birim testte mock transport) uçtan uca: mail → kayıt → kategori+confidence; ikinci senkronda aynı mail tekrar kaydolmaz; Macro-F1 raporu Adapter-2 için üretilir.

### Faz B4 — Arama, filtre, dashboard verisi
- Liste API: `search` (konu+gönderen), `category`, `status`, tarih aralığı parametreleri; sayfalama tutarlı (mevcut PAGE_SIZE).
- İndeksler: `(company, predicted_category)`, `(company, status)`, `(company, message_id)` (unique zaten var).
- Dashboard özet ucu: `GET /api/applications/summary/` → toplam, kategoriye göre dağılım, sınıflandırılmamış sayısı, son senkron zamanı.
- **Kabul:** Baymard [5] gereği kartta görünen her alan filtrelenebilir; summary ucu frontend dashboard bandını besler.

### Faz B5 — Testler (kusursuzluk kapısı)
- Tenant izolasyon testleri: A şirketi kullanıcısı B'nin başvurularına/şirketine erişemez (her endpointte; H10 vaadi).
- View testleri: companies, applications (CRUD+PATCH), mailbox settings/test-connection/sync (mock transport), test-emails.
- imap_service birim testleri: sahte MIME örnekleriyle parse/clean/unique davranışı, porto/TLS hata sınıfları.
- Classifier testleri: Adapter-1 için sınıf bazlı doğruluk; Adapter-2 için Macro-F1 eşiği.
- XSS kuralı: `body_html` frontend'de asla ham HTML render edilmez (yalnızca `clean_text` gösterilir); backend serializer'da `body_html` yalnızca detay ucunda ve işaretli döner.
- **Kabul:** `manage.py test` tamamı yeşil; izolasyon testleri her yeni uç için var.

### Faz B6 — Güvenlik ve deployment
- Secret yönetimi: `DJANGO_SECRET_KEY` zorunlu (prod); CORS origin'leri env'den; token ömürleri gözden geçirilir.
- Backend Dockerfile + compose'a backend servisi (H12); migration+backup adımları README'ye işlenir.
- **Kabul:** `docker compose up` ile full stack ayağa kalkar.

---

## 8. Frontend düzeltme planı

### Faz F0 — Token katmanı ve font (Paper öncesi, bağımsız)
- `src/theme.ts` oluşturulur: Bölüm 3-4'teki tüm token'lar (`colors`, `categoryColors`, `typography`, `spacing` 4'ün katları, `radius`).
- Inter kurulumu (Bölüm 4 komutları, subpath import'larla); `fontFamily` eşlemesi merkezi `typography` üzerinden.
- Hardcoded hex'ler (9 dosya) token'lara taşınır; ikon seti eklenir (`@expo/vector-icons`, Paper'ın ihtiyaç duyduğu MaterialCommunityIcons dahil — kurulumda doğrulanır).
- **Kabul:** Kaynakta hardcoded hex ve çıplak font değeri kalmaz; görsel fark yalnızca font/renk standardizasyonudur.

### Faz F1 — React Native Paper geçişi (SDK 57 kapılı)
- Önce kapı: `npx expo install --check` + Paper smoke testi (web'de Login ekranı render). Geçemezse durulur, alternatif (NativeWind v4 stabil [25]) değerlendirilir.
- Geçerse ekran ekran taşınır: Login/Register (Paper TextInput hata durumu) → CompanyProfile → IMAPSettings (Bölüm 2.4 staged disclosure: ileri alanlar collapsible) → TestEmail → Applications.
- `CustomButton`/`CustomInput` Paper bileşenleriyle değiştirilir veya Paper üzerine ince wrapper'a dönüşür; çakışan StyleSheet'ler silinir.
- **Kabul:** Tüm ekranlar Paper temasıyla render; form hataları alan altında `error` token'ıyla; 44pt dokunma hedefi [9].

### Faz F2 — Gerçek API bağlantısı (mock'ların kaldırılması)
- **Auth modülü** (interface: `login()`, `register()`, `logout()`, `refresh()`, `session`): token'lar `expo-secure-store`'da (prototipte denenmiş desen), access token axios interceptor'da, 401'de refresh retry, refresh de düşerse oturumu kapat. `App.js`'deki sabit `isLoggedIn` kalıcı session state'iyle değişir.
- Servisler gerçek modda: `apiService` (companies, test-emails), `imapService`, `applicationService` — alan eşlemesi B1 sonrası şemaya göre tek yerden (`mapApplication`) yapılır; `USE_MOCK` sabitleri ve `mockApplications` kaldırılır.
- `AsyncStorage` token saklama kaldırılır (şifresiz saklama güvenlik borcu).
- **Kabul:** Backend çalışırken login→session→CompanyProfile verisi; backend kapalıyken anlaşılır hata mesajı; hiçbir ekranda mock veri kalmaz.

### Faz F3 — Kanban/Liste yeniden tasarımı
- Bölüm 6 deseni: mobilde tek sütun + snap, web'de yan yana sütunlar; `react-native-draggable-flatlist` [28] + her kartta "kategoriye taşı…" menüsü [29].
- Dashboard bandı (B4 summary ucu), arama çubuğu, filtre çipleri satırı [4][5], pull-to-refresh.
- Kart detay: bottom-sheet/peek ile konu/gönderen/önizleme/confidence çipi (renk+metin+ikon [1]); durum aksiyonları: Kabul/Ret/Beklemede (PATCH status, H6 vaadi); toplu seçim web'de.
- Durumlar: skeleton loading, boş durum, hata durumu (yeniden dene) her ekranda standart.
- **Kabul:** Sürükleme ve menü yolu ikisi de çalışır; filtre aktifken sürükleme kısıtı açıklanır [37]; numaralar Inter tabular ile hizalı.

### Faz F4 — İki uygulama karmaşasının kapatılması
- `frontend/snack-auth-prototype` arşivlenir veya silinir; kanonik uygulama `email-gruplama-app` olur. Prototipteki değerli desenler (zustand store, secure-store) F2'de ana uygulamaya taşınarak tek kaynakta toplanır.

### Faz F5 — Erişilebilirlik ve cila kapısı
- Kontrast token'ları (Bölüm 3 hesapları) test edilir; 44pt hedefler denetlenir [9].
- Web'de klavye kısayolları/toplu işlem (esneklik ilkesi [3]); odak durumları görünür.
- Dinamik yazı büyüklüğüne saygı (RN'de allowFontScaling'in kritik metinlerde kapatılmaması).
- **Kabul:** Ekran ekran kontrol listesi (hedef boyutu, kontrast, durum geri bildirimi) işaretlenir.

---

## 9. Uygulama sırası ve bağımlılıklar

| Sıra | Faz | Bağımlılık | Kabul kapısı |
|---|---|---|---|
| 1 | B0 çalışma zemini | — | env'siz check/test yeşil |
| 2 | B1 tek model | B0 | tek model, migration temiz |
| 3 | B2 endpointler | B1 | companies/test-email/imap uçları çalışır orkestra testi |
| 4 | F0 token + font | — (paralel) | hardcoded değer kalmaz |
| 5 | F1 Paper smoke + geçiş | F0 | SDK57 smoke yeşil |
| 6 | F2 gerçek API | B2 + F1 | login→veri akışı mock'suz |
| 7 | B3 pipeline + NLP Adapter-1 | B1, B2 | sahte IMAP ile uçtan uca test |
| 8 | F3 Kanban redesign | F2, B3 (tahmin alanları) | drag + menü + filtreler çalışır |
| 9 | B4 arama + summary | B1 | summary ucu dashboard'u besler |
| 10 | B5 testler | B2-B4 | izolasyon dahil tam yeşil |
| 11 | F5 + B6 cila/deployment | hepsi | erişilebilirlik listesi + docker compose |

Backend uçları (B2), frontend mock kaldırmanın (F2) ön şartıdır; F0/F1 baştan paralel yürütülebilir.

---

## 10. Riskler ve açık sorular

1. **React Native Paper × Expo SDK 57 uyumu** resmen beyanlı değil [23]; F1 kapısı (smoke test) geçilmezse Paper yerine NativeWind v4 (stabil [25]) veya gluestack copy-paste hattı [22] değerlendirilir. Token katmanı (F0) her durumda yeniden kullanılacağı için kayıp sınırlıdır.
2. **Model birleştirme migration riski:** Mevcut DB'de veri varsa mailbox tablosundaki kayıtlar yeni modele taşınmalıdır; taşınamazsa tek seferlik yönetim komutu yazılır.
3. **Hugging Face modeli:** Boyut/lisans/eğitim verisi belirsiz. Adapter-1 (kural tabanlı) hattı kesintisiz çalışırken Adapter-2 sonra takılır; plan Adapter-1'in yeterli doğrulukta çalışmasını şart koşar.
4. **IMAP kimlik doğrulama:** Kullanıcı adı/şifre (app-password) varsayılanı; OAuth H9 vaadinde "mümkünse" olarak geçiyor — kapsam dışı bırakılabilir, karar ekipte.
5. **DraggableFlatList + web:** Topluluk, RN-web sürüklemede sorunlar bildiriyor [33]; web'de menü yolu birincil tutulur.
6. **Dark tema:** İkinci faza bırakıldı (Bölüm 3.3 token'ları hazır).

---

## 11. Kaynaklar

[1] NNGroup — Dashboards: Making Charts and Graphs Easier to Understand. https://www.nngroup.com/articles/dashboards-preattentive/
[2] NNGroup — 8 Design Guidelines for Complex Applications. https://www.nngroup.com/articles/complex-application-design/
[3] NNGroup — 10 Usability Heuristics for User Interface Design. https://www.nngroup.com/articles/ten-usability-heuristics/
[4] Baymard Institute — Filtering UX: Display "Applied Filters" in an Overview. https://baymard.com/research-articles/how-to-design-applied-filters
[5] Baymard Institute — Filter List Design: Have Filters for All Displayed List Item Info. https://baymard.com/research-articles/have-filters-for-list-item-info
[6] Material Design 3 — Color roles. https://m3.material.io/styles/color/roles
[7] W3C WCAG 2.2 — SC 1.4.3 Contrast (Minimum). https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html
[8] W3C WCAG 2.2 — SC 1.4.11 Non-text Contrast. https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html
[9] Apple HIG — Accessibility. https://developer.apple.com/design/human-interface-guidelines/accessibility
[10] W3C WCAG 2.2 — SC 2.5.8 Target Size (Minimum). https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html
[11] Material Design 3 — Design tokens. https://m3.material.io/foundations/design-tokens
[12] Inter typeface (üretici). https://rsms.me/inter/
[13] Manrope (Google Fonts deposu). https://github.com/googlefonts/manrope
[14] Plus Jakarta Sans bilgi sayfası. https://fontsource.org/fonts/plus-jakarta-sans/about
[15] Material Design 3 — Type scale tokens. https://m3.material.io/styles/typography/type-scale-tokens
[16] expo-google-fonts README (Context7). https://github.com/expo/google-fonts/blob/main/README.md
[17] React Native Paper — Fonts / configureFonts (Context7). https://oss.callstack.com/react-native-paper/docs/guides/fonts
[18] Expo SDK 57 changelog (RN 0.86, Reanimated 4.5, Gesture Handler 2.32). https://expo.dev/changelog/sdk-57
[19] React Native Paper docs — Theming (Context7). https://oss.callstack.com/react-native-paper/docs/guides/theming
[20] Tamagui docs — Expo kurulumu (Context7). https://github.com/tamagui/tamagui/blob/main/code/tamagui.dev/data/docs/guides/expo.mdx
[21] NativeWind v5 kurulum (Context7). https://www.nativewind.dev/v5/getting-started/installation
[22] gluestack-ui docs (Context7). https://github.com/gluestack/gluestack-ui
[23] npm — react-native-paper@5.15.5 metadata. https://registry.npmjs.org/react-native-paper/latest
[24] npm — tamagui@3.3.3 metadata. https://registry.npmjs.org/tamagui/latest
[25] npm — nativewind@4.2.7 metadata. https://registry.npmjs.org/nativewind/latest
[26] npm — @gluestack-ui/themed@1.1.73 metadata. https://registry.npmjs.org/@gluestack-ui/themed/latest
[27] gluestack resmi duyurusu (SDK 57). https://x.com/gluestack/status/2072629460470514053
[28] react-native-draggable-flatlist README. https://github.com/computerjazz/react-native-draggable-flatlist
[29] Trello Help — Move cards or lists. https://support.atlassian.com/trello/docs/moving-cards-or-lists
[30] Reddit r/reactnative — Drag and drop library (görüş). https://www.reddit.com/r/reactnative/comments/1h84x40/drag_and_drop_library
[31] Reddit r/reactnative — Large draggable list (görüş). https://www.reddit.com/r/reactnative/comments/1p306vq/large_draggable_list
[32] Reddit r/reactnative — Draggable Flatlist error (görüş). https://www.reddit.com/r/reactnative/comments/l7nfvk/react_native_draggable_flatlist_error
[33] Reddit r/reactnative — Swipeable/drag-drop + RN-web (görüş). https://www.reddit.com/r/reactnative/comments/tokkim/the_react_native_way_of_a_leftright_swipeable
[34] Linear Docs — Board layout. https://linear.app/docs/board-layout
[35] Linear Docs — Triage. https://linear.app/docs/triage
[36] Notion Help — Board view / Views, filters, sorts & groups. https://www.notion.com/help/boards , https://www.notion.com/help/views-filters-and-sorts
[37] Trello Help — Table view. https://support.atlassian.com/trello/docs/single-board-table-view
[38] Lever Help — Understanding pipeline stages. https://help.lever.co/hc/en-us/articles/20087316568477-Understanding-pipeline-stages
[39] Lever Help — Structure of your pipeline. https://help.lever.co/hc/en-us/articles/20087378017949-Understanding-the-structure-of-your-pipeline
[40] Lever Help — Operating the Applicant section (Fast Resume Review). https://help.lever.co/hc/en-us/articles/20087348852893-Operating-the-Applicant-section-of-the-pipeline

---

*Bu belge bir plandır; kod değişikliği içermez. Uygulama Bölüm 9 sırasıyla, her fazın kabul kapısı geçilerek yapılır.*
