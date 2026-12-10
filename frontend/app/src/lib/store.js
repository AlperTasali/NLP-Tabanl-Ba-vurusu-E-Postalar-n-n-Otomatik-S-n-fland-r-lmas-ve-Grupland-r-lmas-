import { writable } from 'svelte/store';

import { api, clearTokens, setSessionExpiredHandler } from './api.js';
import { TOKEN_KEYS, storageGet } from './storage.js';

export const session = writable({ user: null, ready: false });

setSessionExpiredHandler(() => {
  session.set({ user: null, ready: true });
});

export async function initSession() {
  const token = await storageGet(TOKEN_KEYS.access);
  if (!token) {
    session.set({ user: null, ready: true });
    return;
  }
  try {
    const user = await api.auth.me();
    session.set({ user, ready: true });
  } catch {
    await clearTokens();
    session.set({ user: null, ready: true });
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

export async function logout() {
  await clearTokens();
  session.set({ user: null, ready: true });
}
