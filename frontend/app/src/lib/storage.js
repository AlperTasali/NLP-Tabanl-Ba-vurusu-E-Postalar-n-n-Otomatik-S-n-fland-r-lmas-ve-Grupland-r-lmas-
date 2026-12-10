// Token saklama katmanı.
// - Native (Capacitor): @aparajita/capacitor-secure-storage (şifreli)
// - Web: localStorage (kısa ömürlü access token deseniyle birlikte)
const isNative =
  typeof window !== 'undefined' &&
  typeof window.Capacitor?.isNativePlatform === 'function' &&
  window.Capacitor.isNativePlatform();

let secureStoragePromise = null;

async function secureStorage() {
  if (!secureStoragePromise) {
    secureStoragePromise = import('@aparajita/capacitor-secure-storage').then(
      (m) => m.SecureStorage,
    );
  }
  return secureStoragePromise;
}

// Bazi cihazlarda Android Keystore tabanli guvenli depolama get/set cagrisi
// hic donmeyebiliyor; acilis ekraninin sonsuza takilmamasi icin her cagri
// zaman asimina girer, asimda WebView localStorage'ina dusulur.
const NATIVE_TIMEOUT_MS = 3000;

function withTimeout(promise, ms) {
  return Promise.race([
    promise,
    new Promise((_, reject) => setTimeout(() => reject(new Error('native storage timeout')), ms)),
  ]);
}

function localGet(key) {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}

function localSet(key, value) {
  try {
    localStorage.setItem(key, value);
  } catch {}
}

function localRemove(key) {
  try {
    localStorage.removeItem(key);
  } catch {}
}

export async function storageGet(key) {
  if (isNative) {
    try {
      const storage = await withTimeout(secureStorage(), NATIVE_TIMEOUT_MS);
      const value = await withTimeout(storage.get(key), NATIVE_TIMEOUT_MS);
      return value ?? localGet(key);
    } catch {
      return localGet(key);
    }
  }
  return localGet(key);
}

export async function storageSet(key, value) {
  if (isNative) {
    try {
      const storage = await withTimeout(secureStorage(), NATIVE_TIMEOUT_MS);
      await withTimeout(storage.set(key, value), NATIVE_TIMEOUT_MS);
      return;
    } catch {
      localSet(key, value);
      return;
    }
  }
  localSet(key, value);
}

export async function storageRemove(key) {
  if (isNative) {
    try {
      const storage = await withTimeout(secureStorage(), NATIVE_TIMEOUT_MS);
      await withTimeout(storage.remove(key), NATIVE_TIMEOUT_MS);
    } catch {
      // yoksay; asagidaki local temizlik yine de calisir
    }
    localRemove(key);
    return;
  }
  localRemove(key);
}

export const TOKEN_KEYS = {
  access: 'access_token',
  refresh: 'refresh_token',
};
