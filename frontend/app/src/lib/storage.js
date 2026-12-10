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

export async function storageGet(key) {
  if (isNative) {
    try {
      const storage = await secureStorage();
      return (await storage.get(key)) ?? null;
    } catch {
      return null;
    }
  }
  return localStorage.getItem(key);
}

export async function storageSet(key, value) {
  if (isNative) {
    const storage = await secureStorage();
    await storage.set(key, value);
    return;
  }
  localStorage.setItem(key, value);
}

export async function storageRemove(key) {
  if (isNative) {
    try {
      const storage = await secureStorage();
      await storage.remove(key);
    } catch {
      // yoksay
    }
    return;
  }
  localStorage.removeItem(key);
}

export const TOKEN_KEYS = {
  access: 'access_token',
  refresh: 'refresh_token',
};
