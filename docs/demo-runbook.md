# Demo / Sunum Runbook

Yarınki sunum için sitenin çalışır hâlde gösterilmesi için gereken her şey.
Tüm akış localhost'ta çalışır; internet gerekmez (demo verisi ve model artifact'ları yereldir).

## 1. Hızlı başlangıç (sunumdan 10 dakika önce kontrol edin)

```bash
# Node 26 (nvm varsayılanı değilse):
nvm use 26.15.0   # veya: export PATH=$HOME/.nvm/versions/node/v26.15.0/bin:$PATH

# Backend (PostgreSQL + Django, Docker/Podman compose):
cd database && cp -n .env.example .env
# .env.example yerel geliştirme için DJANGO_DEBUG=True ve DJANGO_SECRET_KEY içerir.
BACKEND_PORT=18000 podman compose up -d --build
curl http://localhost:18000/api/health/   # {"status":"success",...} görmelisiniz

# Frontend (geliştirme sunucusu):
cd ../frontend/app
npm run dev        # http://localhost:5173
```

- Frontend, API adresini `./.env.local` içindeki
  `VITE_PUBLIC_API_BASE_URL=http://localhost:18000/api` değerinden okur
  (8000 portu makinede dolu olduğu için backend 18000'de).
- Tarayıcıda sayfa eski görünürse **Ctrl+Shift+R** ile sert yenileyin.

**Demo hesabı:** `demo@basvuru.test` / `GucluParola123!`
(Demo Şirketi A.Ş. — içinde 8 örnek başvuru hazır: 4 kategoriye dağılmış,
1 sınıflandırılmamış, 1 manuel düzeltilmiş, durumlar: 1 Kabul, 1 Mülakat,
1 İncelendi, kalanı Yeni.)

## 2. Sunum akışı (önerilen sıra, ~7 dakika)

1. **Giriş** — Lacivert Deco vitrin açılışı; demo hesabıyla girin.
   Anlatım: "İK başvuruları tek ekranda, otomatik sınıflandırılmış geliyor."
2. **Dashboard bandı** — Toplam, sınıflandırılmamış, durum dağılımı ve son senkron.
   Kategori dağılım çubukları için **Analitik** sekmesine geçin. Anlatım: "NLP her
   başvuruyu pozisyonuna atıyor; güveni olmayanlar Sınıflandırılmamış kuyruğuna
   düşüyor (Linear triage deseni)."
3. **Kanban sürükle-bırak** — Bir kartı başka kategoriye sürükleyin
   (örn. Zeynep'i Data sütununa). Anlatım: "Yanlış tahmin canlı düzeltiliyor;
   kayıt backend'e anında yazılıyor." (Sürükleme çalışmazsa yedek: kart
   detayından "Şu kategoriye taşı" — aynı işi yapar.)
4. **Kart detayı** — Kerem Öztürk'ün kartını açın: "MANUEL: Backend" rozetini
   gösterin (tahmin Frontend'di, insan düzeltti). "Kabul" durum rozetini
   (Selin Arda) gösterin. Anlatım: "Her düzeltme geçmişe (audit) yazılıyor."
5. **Liste + arama** — Liste sekmesine geçin, arama kutusuna bir isim yazıp
   Ara'ya basın. Anlatım: "Aktif filtre çipleri üstte görünür, tek tıkla kalkar."
6. **Test e-postası (canlı)** — Test E-postası ekranından yeni bir aday
   gönderin (örn. "React ile frontend geliştirdim" yazın) → kart oluşur,
   kategori + güven çipi görünür. Anlatım: "Sistemin kalbi: metin girer,
   sınıflandırılmış kart çıkar."
7. **IMAP ekranı (gerçek mail akışı)** — IMAP ayarları yalnızca **şirket
   yöneticisine** açıktır; paylaşılan demo hesapları yazma/silme/senkron
   işlemlerinden `demo_guard` ile korunur ve demo hesabında hazır IMAP
   yapılandırması **otomatik gelmez**. Yerel GreenMail hızlı başlangıçta
   açılmaz; denemek için `cd database && podman compose --profile demo up -d`
   ile başlatın (host=`mail`, IMAP 3143). Demo dışı bir yönetici hesabıyla
   IMAP ayarlarını kaydedip `python3 ml/seed_demo_mail.py` ile kutuya mail
   düşürün, ardından **"Şimdi senkronize et"**e basın (özet Türkçe satır olarak
   gösterilir). Başvurulara dönün: yeni kartlar PDF CV metniyle
   sınıflandırılmış görünür; kart detayında **"CV metni (PDF ekinden
   çıkarıldı)"** bölümünü açıp gösterin. Anlatım: "Mail kutudan IMAP ile
   çekilir, MIME ayrıştırılır, PDF eki okunur, metin temizlenir,
   sınıflandırılır ve karta dönüşür."

   **Gerçek @gmail.com ile çalışma:** Sistem hazırdır — Gmail seçin (host
   otomatik `imap.gmail.com:993`, SSL açık), kullanıcı adı olarak Gmail
   adresinizi, şifre olarak Google'ın ürettiği 16 haneli **uygulama
   şifresini** girin (önce Google hesabında 2 adımlı doğrulamayı açın:
   myaccount.google.com → Güvenlik → Uygulama şifreleri). Normal Gmail
   şifresi IMAP'te kabul edilmez; hata alırsanız uygulama ekranı ve API
   cevabı bu ipucunu gösterir. OAuth2 akışı mevcut değildir. Sunucu adresi
   değişince güvenlik için yeni şifre gerekir; yerel/özel ağ adresleri
   (localhost, 127.0.0.1, özel IP'ler) IMAP hedefi olarak reddedilir.
8. **Şirket profili** — Bir alanı değiştirip Kaydet'e basın, başarı
   banner'ını gösterin. Kapatın.
9. **İşlem Günlüğü** (üst menü) — Model kartlarını gösterin: aktif model
   Adapter-3 (TF-IDF, gerçek veri setiyle eğitildi, testte Macro-F1 0.917;
   kurallar Adapter-1 0.229, HF zero-shot Adapter-2 0.770 sentetik sette).
   Adapter-1 kartı da görünür; öğrenci profilinde Adapter-5, custom profilde
   Adapter-6 kartı gelir. Veri seti kartında 9.600 örneklemin sınıf
   dağılımını anlatın. Sol listeden Mert'in mail kartını seçin:
   zaman çizelgesinde çekme→ayrıştırma→PDF çıkarma→temizleme→sınıflandırma
   adımları görünür.

## 3. İşlev envanteri

| Ekran / işlev | Ne yapıyor | Backend karşılığı |
|---|---|---|
| Kayıt ol | Yeni kullanıcı + yeni şirket oluşturur | `POST /api/auth/register/` |
| Giriş yap | JWT oturumu, refresh ile süreklilik | `POST /api/auth/login/`, `/refresh/` |
| Dashboard bandı | Toplam, sınıflandırılmamış, durum dağılımı, son senkron (kategori çubukları Analitik'te) | `GET /api/applications/summary/` |
| Canlı Sergi / Pipeline | `/exhibition`: canlı terminal akışı (pipeline olayları), son sınıflandırılan kart (adapter/güven/gerekçe/beceri), kategori sayaçları, son gelen 6 kart, posta/QR alanı (mailto veya ziyaretçi QR'ı), yönetici kontrolleri (ziyaretçi QR, oto vitrin, örnek fırlat, temizle, duraklat, tam ekran) | `GET /api/applications/activity/`, `GET/POST /api/applications/stand/*`, `POST /api/test-emails/` |
| Alanını Bul | `/discover`: girişsiz metin/PDF CV analizi, "Alan karnesi", PNG indirme, paylaş/kopyala; DB'ye yazmaz | `POST /api/applications/discover/` |
| Sergi standı | `/stand?t=<token>`: QR ile sade ziyaretçi mesajı gönderimi; token yok/geçersizse yönlendirici mesaj | `GET /api/applications/stand/<token>/`, `POST .../submit/` |
| Kanban | Sürükle-bırakla kategori değiştirme | `PATCH /api/applications/<id>/` |
| Liste | Satır görünümü, durum/etiketler | `GET /api/applications/` |
| Arama + filtreler | Konu/gönderen araması, durum+kategori filtresi, aktif filtre çipleri | aynı liste ucu (query parametreleri) |
| Sayfalama | 20 kayıt/sayfa; arayüz sayfalar bitene kadar çeker (güvenlik sınırı 500 sayfa / 10.000 kayıt) | DRF PageNumberPagination |
| Kart detayı | Gövde, meta bilgiler, tahmin+manuel rozetleri | `GET /api/applications/<id>/` |
| Durum aksiyonları | Yeni/İncelendi/Mülakat/Kabul/Ret | PATCH + history kaydı |
| Manuel kategori düzeltme | Tahmini geçersiz kılma (zorla sınıflandırılmamış dahil) | PATCH + history kaydı |
| Test e-postası | Sentetik başvuru → sınıflandırma → kart | `POST /api/test-emails/` |
| Şirket profili | Şirket bilgisi düzenleme (yalnız kendi şirketi) | `GET/PATCH /api/companies/<id>/` |
| IMAP ayarları | Sağlayıcı önayarları, şifreli şifre saklama; yalnızca şirket yöneticisi | `GET/PUT /api/mailbox/settings/` |
| IMAP test bağlantısı | Kaydedilen sunucuya canlı deneme | `POST /api/mailbox/test-connection/` |
| IMAP senkron | Yeni postaları çek → MIME ayrıştır → PDF ek metnini çıkar → temizle → sınıflandır → kaydet | `POST /api/mailbox/sync/` + `sync_imap` komutu |
| CV PDF analizi | PDF/TXT eklerinden metin çıkarılır, sınıflandırma girdisine katılır, kart detayında gösterilir | `mailbox/imap_service.py` (pypdf) |
| Oturum yönetimi | Access 60 dk, refresh 7 gün; rotasyon + blacklist, parola değişiminde eski token'lar iptal | SimpleJWT `token_blacklist` |
| Mobil uygulama | Aynı build Android APK (imzalı; `/downloads/tasnif.apk`) | Capacitor (`frontend/app/SIGNING.md`) |

## 4. Kapasite (ölçülmüş değerler + sınırlar)

Ölçüm, 10 Aralık 2026'da 206 başvuru yüklüyken yapıldı:

| Kalem | Değer | Not |
|---|---|---|
| API cevap süresi (summary, liste) | ~14 ms | Yerel compose ortamında |
| Kanban render kapasitesi | Sayfa sayfa tümü | 20 kayıt/sayfa; güvenlik sınırı 500 sayfa / 10.000 kayıt |
| Sayfalama | 20 kayıt/sayfa; arayüz tüm sayfaları çeker | `PAGE_SIZE` ayarı |
| IMAP senkron | 100 yeni posta / çalıştırma | UID-tabanlı artımlı; tekrar basınca kaldığı yerden devam |
| Sınıflandırıcı | 8 kategori + sınıflandırılmamış | Adapter-3 TF-IDF+LR (gerçek veri setiyle eğitildi, test Macro-F1 0.917); kurallar yedek; HF zero-shot 0.770 (sentetik sette, üretimde değil). Dil: EN eğitimi + TR probunda %77 |
| Çok kiracılık | Şirket bazlı tam izolasyon | Her sorgu kullanıcının şirketiyle sınırlı; izolasyon testleri yeşil |
| Veritabanı | PostgreSQL (compose) / sqlite (yerel) | İndeksli: şirket+durum, şirket+kategori, şirket+tarih |
| Oturum | JWT 60 dk access / 7 gün refresh | Refresh rotasyonu + blacklist; parola değişimi eski token'ları iptal eder; pasif şirket reddedilir |
| Mobil | İmzalı release APK (~1.5 MB) | `frontend/app/static/downloads/tasnif.apk` (build çıktısı: `build/downloads/tasnif.apk`); Play Store öncesi üretim keystore'u ayrıca saklanmalı |

## 4b. Sergi Güncelleme & 60 Saniyelik Stant Akışı

### VDS güncelleme sırası (sergi öncesi tek sefer)

```bash
# 1) Sunucuda kodu güncelle
cd ~/basvuru && git pull

# 2) Backend imajını yeniden kur (ml_artifacts dahil; student_inbox.joblib imajdadır)
podman build -t localhost/database_backend:latest backend/

# 3) Backend'i yeniden başlat (CMD otomatik migrate eder)
podman restart nlp-backend

# 4) Öğrenci demo verisini oluştur (idempotent; ikinci kez atlar)
podman exec nlp-backend python manage.py seed_student_demo

# 5) Frontend (yerelde, API göreli):
cd frontend/app
VITE_PUBLIC_API_BASE_URL=/api npm run build
rsync -az --delete build/ vds:basvuru-frontend/   # build/ içinde downloads/tasnif.apk da gider

# 6) Yalnız Caddyfile değiştiyse:
sudo caddy validate --config /etc/caddy/Caddyfile && sudo systemctl reload caddy
tmux attach -t basvuru   # günlükler
```

### Yayına alındıktan sonra 3 hızlı smoke testi

```bash
# a) Herkese açık analiz ucu (200 beklenir)
curl -s -o /dev/null -w "discover %{http_code}\n" -X POST \
  https://tasnif.yilmazcs.xyz/api/applications/discover/ \
  -H 'Content-Type: application/json' -d '{"text":"React ile arayüz geliştirdim"}'

# b) Taksonomi ucu (token'sız 401 = uç ayakta ve auth zorunlu; token'la 200)
TOKEN=$(curl -s -X POST https://tasnif.yilmazcs.xyz/api/auth/login/ \
  -H 'Content-Type: application/json' \
  -d '{"email":"demo@basvuru.test","password":"GucluParola123!"}' | python3 -c 'import sys,json;print(json.load(sys.stdin)["access"])')
curl -s -o /dev/null -w "taxonomy %{http_code}\n" \
  -H "Authorization: Bearer $TOKEN" https://tasnif.yilmazcs.xyz/api/applications/taxonomy/

# c) APK indirmesi (200 + Content-Length + apk içerik tipi beklenir)
curl -sI https://tasnif.yilmazcs.xyz/downloads/tasnif.apk | grep -iE "^HTTP|content-length|content-type"
```

### 60 saniyelik stant akışı

| Sn | Ne yapılır | Ekran |
|---|---|---|
| 0-10 | Ziyaretçi masa kartındaki QR ile `/discover`'ı telefonunda açar, 2 cümle yazar (veya hazır çipe dokunur) | Telefon |
| 10-25 | Sonuç karnesi: ana alan + arketip + en yakın 3 alan + sıradaki 3 beceri; PNG karne indirme / paylaş / kopyala | Telefon |
| 25-40 | Monitörde `/exhibition`: solda canlı **terminal akışı** (IMAP→PARSE→ML→DB satırları akar), sağda son sınıflandırılan kart + kategori sayaçları + son gelen kartlar; üstte posta/QR alanı ve admin kontrolleri (Örnek Fırlat ile örnek mail, oto vitrin 25 sn'de bir yeni kart ekler, ziyaretçi gelince durur) | Monitör |
| 40-52 | Admin "Ziyaretçi QR: Kapalı → Açık" → telefonda `/stand?t=<token>` formu; mesaj gönderilir, terminalde IN→ML→DB satırları akar ve kart duvarda belirir; "Bir tane daha gönder" bekleme süresiyle çalışır | Telefon + Monitör |
| 52-60 | Profil geçişi: Öğrenci demo (6 kategori) ↔ İK demo (8 kategori) farkı; Android telefonda `tasnif.apk`'yı göster | Monitör + Telefon |

### Güncel APK üretimi (sergi öncesi)

Tek komut (özyineleme koruması dahildir: sync öncesi `build/downloads` temizlenir):

```bash
cd frontend/app
export JAVA_HOME=/usr/lib/jvm/java-25-openjdk
export PATH=$ANDROID_HOME/build-tools/36.0.0:$PATH   # apksigner
set -a; source /var/tmp/opencode/release-credentials.env; set +a

npm run apk:build
# eşdeğeri: npm run apk:prepare && cap build ... && cp ... && VITE_PUBLIC_API_BASE_URL=/api vite build
```

Yalnız hazırlık (imzasız, sync'e kadar): `npm run apk:prepare`
(production API URL'i ile build alır, `build/downloads`'ı temizler, `cap sync android`).

Notlar: `apk:prepare` API adresini `APK_API_BASE` ortam değişkeninden okur
(varsayılan `https://tasnif.yilmazcs.xyz/api`). Script sonunda web build'i
göreli `/api` ile yeniden üretir, çünkü VDS'e giden frontend göreli adres kullanır.

## 5. Sorun çıkarsa

| Belirti | Çözüm |
|---|---|
| Sayfa açılmıyor / boş | Önce backend sağlık: `curl http://localhost:18000/api/health/`. Sunucuları Bölüm 1'deki gibi yeniden başlatın. |
| "Bağlantı kurulamadı." | Frontend `.env.local` içindeki API adresini ve backend portunu kontrol edin; sayfayı Ctrl+Shift+R ile yenileyin. |
| Giriş olamıyor | Demo hesabı Bölüm 1'de; hesap yoksa "Kayıt ol"dan yeni hesap açın (demo verisi o şirkete ait olmaz). |
| Sürükleme çalışmıyor | Yedek yol: kart detayı → "Şu kategoriye taşı". |
| İnternet yok | Sorun değil: tüm akış localhost; yalnızca IMAP test/senkron gerçek sunucu ister (sunumda basmayın). Demo hesabında IMAP önceden kurulu gelmez; IMAP ayarları admin hesabı ister. |
| Yedek plan | İmzalı APK telefonda, statik build `frontend/app/build/` içinde hazır. |

Sunum öncesi son kontrol listesi: ☐ health 200 ☐ giriş denendi
☐ bir kart sürüklendi ☐ bir test e-postası gönderildi ☐ tarayıcı tam ekran

## 6. VDS dağıtımı (tasnif.yilmazcs.xyz)

Canlı adres: **https://tasnif.yilmazcs.xyz** (demo hesabı Bölüm 1'dekiyle aynı).

Topoloji (VDS: Debian 13, rootless Podman, Caddy):

- Caddy: statik frontend (`~/basvuru-frontend`) + `/api/*` → `127.0.0.1:8000`.
  Blok şablonu: `docs/deploy/Caddyfile.basvuru.snippet` (Cloudflare korumalı desen;
  `try_files` tuzağına dikkat: `/api/*` ayrı `handle` içinde olmalı).
- PostgreSQL: `podman` ağında, host loopback `55432` portundan yayınlanır.
- Backend: host ağında, yalnızca `127.0.0.1:8000` dinler. Sebep: bu sunucuda
  yeni rootless ağ oluşturmak aardvark-dns çakışmasına takılıyor (10.89.0.1:53);
  diğer projeler önceden kurulmuş ağları kullandığı için etkilenmiyor.
  Bu yüzden VDS'te compose yerine aşağıdaki doğrudan çalıştırma kullanılır:

```bash
# PostgreSQL (bir kez; veri nlp_pgdata volume'unda kalıcı)
podman run -d --name nlp-postgres --restart unless-stopped --network podman \
  -e POSTGRES_PASSWORD=... -e POSTGRES_DB=ats_db -e POSTGRES_USER=postgres \
  -v nlp_pgdata:/var/lib/postgresql/data:Z \
  -p 127.0.0.1:55432:5432 docker.io/library/postgres:16-alpine

# Backend (backend/.env: POSTGRES_HOST=127.0.0.1 POSTGRES_PORT=55432, DJANGO_DEBUG=False, güçlü DJANGO_SECRET_KEY)
podman run -d --name nlp-backend --restart unless-stopped --network host \
  --env-file ~/basvuru/backend/.env \
  -v ~/basvuru/backend/media:/app/media:Z \
  -v ~/basvuru/backend/ml_artifacts:/app/ml_artifacts:ro \
  localhost/database_backend:latest \
  sh -c "python manage.py migrate --noinput && python manage.py runserver 127.0.0.1:8000"
```

Canlı container'ın doğrulanmış parametreleri (22 Aralık 2026, `podman inspect nlp-backend`):

- `NetworkMode: host`, port binding yok; süreç yalnızca `127.0.0.1:8000` dinliyor.
- CMD: `sh -c "python manage.py migrate --noinput && gunicorn config.wsgi:application --bind 127.0.0.1:8000 --workers 1 --threads 8 --timeout 60"`
  (restart otomatik migrate eder).
- Mount'lar: `~/basvuru/backend/media → /app/media`, `~/basvuru/backend/ml_artifacts → /app/ml_artifacts (ro)`.
- Env: `--env-file ~/basvuru/backend/.env` (`DJANGO_DEBUG=False`, `CLASSIFIER_ADAPTER=auto`,
  `POSTGRES_HOST=127.0.0.1`, `POSTGRES_PORT=55432`, `DJANGO_ALLOWED_HOSTS=tasnif.yilmazcs.xyz,...`).
- `RestartPolicy: unless-stopped`.

Güncelleme prosedürü (disk-güvenli + geri dönüşlü):

```bash
# --- SUNUCUDA (ssh vds) ---
cd ~/basvuru && git pull

# 0) Yedekler: DB + mevcut frontend
podman exec nlp-postgres pg_dump -U postgres ats_db > ~/basvuru-yedek-$(date +%F).sql
cp -a ~/basvuru-frontend ~/basvuru-frontend.prev

# 1) Acil geri dönüş için mevcut imajı etiketle
podman tag localhost/database_backend:latest localhost/database_backend:prev

# 2) Yeni imajı kur ve container'ı yeniden oluştur (CMD migrate + gunicorn)
podman build -t localhost/database_backend:latest backend/
podman stop nlp-backend && podman rm nlp-backend
podman run -d --name nlp-backend --restart unless-stopped --network host \
  --env-file ~/basvuru/backend/.env \
  -v ~/basvuru/backend/media:/app/media:Z \
  -v ~/basvuru/backend/ml_artifacts:/app/ml_artifacts:ro \
  localhost/database_backend:latest \
  sh -c "python manage.py migrate --noinput && gunicorn config.wsgi:application --bind 127.0.0.1:8000 --workers 1 --threads 8 --timeout 60"

# 3) Öğrenci demo verisi (idempotent; CMD zaten migrate etti)
podman exec nlp-backend python manage.py seed_student_demo

# --- YERELDE (bu makine) ---
cd frontend/app
VITE_PUBLIC_API_BASE_URL=/api npm run build
rsync -az --delete build/ vds:basvuru-frontend/

# --- SUNUCUDA: Caddy (yalnız Caddyfile değiştiyse) ---
sudo cp /etc/caddy/Caddyfile /etc/caddy/Caddyfile.bak-sergi
# docs/deploy/Caddyfile.basvuru.snippet içeriğini basvuru bloğuna uygula (/downloads/* handle'ı dahil)
sudo caddy validate --config /etc/caddy/Caddyfile && sudo systemctl reload caddy

# --- CANLI SMOKE (yerelde) ---
scripts/smoke_exhibition.sh https://tasnif.yilmazcs.xyz     # tümü PASS olmalı

# --- YER AÇMA (yalnız smoke PASS sonrası) ---
podman image prune -f    # dangling eski imajları siler; :prev etiketi korunur
```

Geri dönüş (rollback): smoke başarısızsa

```bash
podman stop nlp-backend && podman rm nlp-backend
podman run -d --name nlp-backend --restart unless-stopped --network host \
  --env-file ~/basvuru/backend/.env \
  -v ~/basvuru/backend/media:/app/media:Z \
  -v ~/basvuru/backend/ml_artifacts:/app/ml_artifacts:ro \
  localhost/database_backend:prev \
  sh -c "python manage.py migrate --noinput && python manage.py runserver 127.0.0.1:8000"
rsync -az --delete ~/basvuru-frontend.prev/ vds:basvuru-frontend/
# DB geri alınacaksa: podman exec -i nlp-postgres psql -U postgres ats_db < ~/basvuru-yedek-YYYY-MM-DD.sql
```

Sergi öncesi 30 saniyelik canlı kontrol listesi:

- ☐ `curl -s https://tasnif.yilmazcs.xyz/api/health/` → `{"status":"success"...}`
- ☐ `ogrenci@demo.test` ile canlı giriş → ÖĞRENCİ MODU rozeti ve 6 kategori
- ☐ `/exhibition` → terminal akışı akıyor mu, posta/QR alanı görünüyor mu, "Ziyaretçi QR" ile `/stand?t=...` açılıyor mu; `/discover` karne üretiyor mu
- ☐ Android telefonda güncel APK → bir kart sürükle-bırak
- ☐ `scripts/smoke_exhibition.sh https://tasnif.yilmazcs.xyz` → tümü PASS

Gerçek Gmail ile denemek için: IMAP ekranında Gmail sağlayıcısını seçip
kullanıcı adınız (Gmail adresi) ve **uygulama şifresi** ile kaydedin;
ayrıntılar Bölüm 2 adım 7'de. GreenMail demo servisi VDS'te kapalıdır
(`--profile demo` ile açılabilir, RAM kısıtı sebebiyle üretimde kapalı).
