import { writable } from 'svelte/store';

import { api, clearTokens, setSessionExpiredHandler } from './api.js';
import { TOKEN_KEYS, storageGet } from './storage.js';

export const session = writable({ user: null, ready: false });

setSessionExpiredHandler(() => {
  clearUserPrefs();
  session.set({ user: null, ready: true });
});

export async function initSession() {
  try {
    const token = await storageGet(TOKEN_KEYS.access);
    if (!token) return;
    const user = await Promise.race([
      api.auth.me(),
      new Promise((_, reject) =>
        setTimeout(() => reject(new Error('session restore timeout')), 8000),
      ),
    ]);
    session.set({ user, ready: true });
  } catch {
    try {
      await clearTokens();
    } catch {}
  } finally {
    // ready bayragi her durumda acilir: depolama/ag takilsa bile acilis ekrani kalmaz.
    session.update((s) => ({ ...s, ready: true }));
  }
}

export async function login(email, password) {
  const data = await api.auth.login(email, password);
  session.set({ user: data.user, ready: true });
  return data;
}

export async function register(payload) {
  const data = await api.auth.register(payload);
  session.set({ user: data.user, ready: true });
  return data;
}

export async function refreshUser() {
  const user = await api.auth.me();
  session.update((s) => ({ ...s, user }));
  return user;
}

const USER_PREFS_KEYS = ['applications.viewprefs', 'applications.lastSeen'];

function clearUserPrefs() {
  try {
    for (const key of USER_PREFS_KEYS) localStorage.removeItem(key);
  } catch {}
}

export async function logout() {
  await clearTokens();
  clearUserPrefs();
  session.set({ user: null, ready: true });
}
