# Android Release İmzalama

`npx cap build android` imzalı üretim çıktısı (AAB/APK) üretir;
bunun için keystore ve dört ortam değişkeni gerekir. Hiçbiri repoya girmez.

## Keystore oluşturma (bir kez, üretim anahtarı özenle saklanır)

```bash
keytool -genkeypair -v \
  -keystore $HOME/.keystore/recruitflow-release.jks \
  -alias recruitflow -keyalg RSA -keysize 2048 -validity 10000 \
  -dname "CN=RecruitFlow Basvuru, O=RecruitFlow, C=TR"
```

Üretim keystore'unu şifreli yedekle; kaybedilirse uygulama güncellemesi yayınlanamaz.

## Build

İmzalama Capacitor CLI flag'leriyle yapılır (keystore build.gradle'a
yazılmaz). `apksigner` için SDK build-tools PATH'te olmalıdır.

```bash
export ANDROID_RELEASE_STORE_FILE=$HOME/.keystore/recruitflow-release.jks
export ANDROID_RELEASE_STORE_PASSWORD='...'   # keystore şifresi
export ANDROID_RELEASE_KEY_ALIAS=recruitflow
export ANDROID_RELEASE_KEY_PASSWORD='...'     # key şifresi
export PATH=$ANDROID_HOME/build-tools/36.0.0:$PATH   # apksigner için (sürümü uyarlayın)

npm run build
npx cap sync android
npx cap build android \
  --keystorepath "$ANDROID_RELEASE_STORE_FILE" \
  --keystorepass "$ANDROID_RELEASE_STORE_PASSWORD" \
  --keystorealias "$ANDROID_RELEASE_KEY_ALIAS" \
  --keystorealiaspass "$ANDROID_RELEASE_KEY_PASSWORD" \
  --androidreleasetype APK \
  --signing-type apksigner
```

Çıktı: `android/app/build/outputs/apk/release/app-release-signed.apk`
(AAB için `--androidreleasetype AAB` kullanın.)

İmza doğrulama:

```bash
$ANDROID_HOME/build-tools/*/apksigner verify --print-certs \
  android/app/build/outputs/apk/release/app-release-signed.apk
```

## Notlar

- Ortam değişkenleri yoksa release build imzasız kalır; `cap build`
  bu durumda imzalama hatası verir (bilinçli davranış).
- Debug APK için imzalama gerekmez: `cd android && ./gradlew assembleDebug`.
- Doğrulama tarihi: 10 Aralık 2026 — imzalı release APK, sistem JDK 25
  ve Node 24 ile üretildi ve `apksigner verify` geçti (bkz. docs/analiz-ve-plan.md).
