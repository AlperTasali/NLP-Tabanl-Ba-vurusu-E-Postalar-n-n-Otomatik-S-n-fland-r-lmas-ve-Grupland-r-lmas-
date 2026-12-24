import { TOKEN_KEYS, storageGet, storageRemove, storageSet } from './storage.js';

const isNative =
  typeof window !== 'undefined' &&
  typeof window.Capacitor?.isNativePlatform === 'function' &&
  window.Capacitor.isNativePlatform();

const platform = typeof window !== 'undefined' ? window.Capacitor?.getPlatform?.() : '';

// Not: Vite yalnizca VITE_ önekli değişkenleri import.meta.env'e verir.
export const API_BASE =
  import.meta.env.VITE_PUBLIC_API_BASE_URL ??
  import.meta.env.PUBLIC_API_BASE_URL ??
  (isNative && platform === 'android'
    ? 'http://10.0.2.2:8000/api' // Android emülatörde host loopback'i
    : 'http://localhost:8000/api');

export class ApiError extends Error {
  constructor(status, detail, data) {
    super(detail);
    this.status = status;
    this.detail = detail;
    this.data = data;
  }
}

let onSessionExpired = () => {};
export function setSessionExpiredHandler(handler) {
  onSessionExpired = handler;
}

let refreshPromise = null;

async function refreshAccessToken() {
  // Aynı anda düşen 401'ler tek refresh isteğine katılır.
  if (refreshPromise) return refreshPromise;
  refreshPromise = (async () => {
    const refresh = await storageGet(TOKEN_KEYS.refresh);
    if (!refresh) return false;
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 15000);
    try {
      const res = await fetch(`${API_BASE}/auth/refresh/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ refresh }),
        signal: controller.signal,
      });
      if (!res.ok) return false;
      const data = await res.json();
      await storageSet(TOKEN_KEYS.access, data.access);
      if (data.refresh) await storageSet(TOKEN_KEYS.refresh, data.refresh);
      return true;
    } catch {
      return false;
    } finally {
      clearTimeout(timer);
    }
  })();
  try {
    return await refreshPromise;
  } finally {
    refreshPromise = null;
  }
}

async function request(path, { method = 'GET', body, auth = true, retry = true, responseType = 'json' } = {}) {
  const isFormData = typeof FormData !== 'undefined' && body instanceof FormData;
  const headers = isFormData ? {} : { 'Content-Type': 'application/json' };
  if (auth) {
    const token = await storageGet(TOKEN_KEYS.access);
    if (token) headers.Authorization = `Bearer ${token}`;
  }

  let res;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 30000);
  try {
    res = await fetch(`${API_BASE}${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : isFormData ? body : JSON.stringify(body),
      signal: controller.signal,
    });
  } catch {
    throw new ApiError(0, 'Bağlantı kurulamadı. İnternet bağlantını kontrol edip tekrar dene.');
  } finally {
    clearTimeout(timer);
  }

  if (res.status === 401 && auth && retry) {
    const refreshed = await refreshAccessToken();
    if (refreshed) {
      return request(path, { method, body, auth, retry: false, responseType });
    }
    await clearTokens();
    onSessionExpired();
  }

  if (!res.ok) {
    const data = await res.json().catch(() => null);
    const detail = errorDetail(res.status, data);
    // Demo hesabı koruması: arayüz kırık hata yerine temiz uyarı gösterir
    if (res.status === 403 && typeof window !== 'undefined' && String(detail).includes('korumalı')) {
      window.dispatchEvent(new CustomEvent('demo-protected', { detail }));
    }
    throw new ApiError(res.status, detail, data);
  }
  if (responseType === 'blob') return res.blob();
  if (responseType === 'text') return res.text();
  if (res.status === 204) return null;
  return res.json().catch(() => null);
}

function errorDetail(status, data) {
  if (data?.detail) return data.detail;
  if (data && typeof data === 'object') {
    const messages = Object.values(data)
      .flat()
      .filter((v) => typeof v === 'string');
    if (messages.length) return messages.join(' ');
  }
  if (status === 401) return 'Oturumunuz sona erdi. Tekrar giriş yapın.';
  if (status === 403) return 'Bu işleme yetkiniz yok.';
  if (status === 404) return 'Kayıt bulunamadı.';
  return 'Beklenmeyen bir hata oluştu.';
}

export async function saveTokens({ access, refresh }) {
  if (access) await storageSet(TOKEN_KEYS.access, access);
  if (refresh) await storageSet(TOKEN_KEYS.refresh, refresh);
}

export async function clearTokens() {
  await storageRemove(TOKEN_KEYS.access);
  await storageRemove(TOKEN_KEYS.refresh);
}

export const api = {
  auth: {
    async login(email, password) {
      const data = await request('/auth/login/', {
        method: 'POST',
        body: { email, password },
        auth: false,
      });
      await saveTokens(data);
      return data;
    },
    async register(payload) {
      const data = await request('/auth/register/', {
        method: 'POST',
        body: payload,
        auth: false,
      });
      await saveTokens(data);
      return data;
    },
    me: () => request('/auth/me/'),
    updateMe: (payload) => request('/auth/me/', { method: 'PATCH', body: payload }),
    changePassword: (payload) =>
      request('/auth/change-password/', { method: 'POST', body: payload }),
  },

  company: {
    get: (id) => request(`/companies/${id}/`),
    update: (id, payload) =>
      request(`/companies/${id}/`, { method: 'PATCH', body: payload }),
  },

  applications: {
    list: (params = {}) => {
      const qs = new URLSearchParams(
        Object.entries(params).filter(([, v]) => v !== '' && v !== undefined && v !== null),
      ).toString();
      return request(`/applications/${qs ? `?${qs}` : ''}`);
    },
    async listAll(params = {}) {
      const items = [];
      const MAX_PAGES = 500;
      let page = 1;
      // Sayfalar tamamen bitene kadar topla; aşırı büyük veri için güvenlik sınırı 500 sayfa (10.000 kayıt).
      while (page <= MAX_PAGES) {
        const qs = new URLSearchParams({ ...params, page: String(page) }).toString();
        const data = await request(`/applications/?${qs}`);
        items.push(...data.results);
        if (!data.next) break;
        if (page === MAX_PAGES) {
          console.warn(`Başvuru listesi ${MAX_PAGES} sayfa sınırında kesildi; sonuç eksik olabilir.`);
        }
        page += 1;
      }
      return items;
    },
    get: (id) => request(`/applications/${id}/`),
    patch: (id, payload) =>
      request(`/applications/${id}/`, { method: 'PATCH', body: payload }),
    summary: () => request('/applications/summary/'),
    analytics: () => request('/applications/analytics/'),
    processingLog: (id) => request(`/applications/${id}/processing-log/`),
    activity: (after, limit = 100) =>
      request(
        `/applications/activity/?limit=${limit}${after ? `&after=${after}` : ''}`,
      ),
    create: (payload) => request('/applications/', { method: 'POST', body: payload }),
    exhibitionReset: () =>
      request('/applications/exhibition/reset/', { method: 'POST', body: {} }),
    history: (id) => request(`/applications/${id}/history/`),
    notes: (id) => request(`/applications/${id}/notes/`),
    addNote: (id, text) =>
      request(`/applications/${id}/notes/`, { method: 'POST', body: { text } }),
    bulk: (payload) =>
      request('/applications/bulk/', { method: 'POST', body: payload }),
    delete: (id) => request(`/applications/${id}/`, { method: 'DELETE' }),
    async exportCsv(params = {}) {
      const qs = new URLSearchParams(
        Object.entries(params).filter(([, v]) => v !== '' && v !== undefined && v !== null),
      ).toString();
      return request(`/applications/export/${qs ? `?${qs}` : ''}`, { responseType: 'blob' });
    },
    async attachmentUrl(applicationId, attachmentId) {
      const blob = await request(
        `/applications/${applicationId}/attachments/${attachmentId}/download/`,
        { responseType: 'blob' },
      );
      return URL.createObjectURL(blob);
    },
  },

  testEmail: {
    send: (payload) => request('/test-emails/', { method: 'POST', body: payload }),
  },

  mlInfo: () => request('/ml-info/'),

  // Özel çalışma alanı atölyesi (şerit/kural, filtre, şablonlar)
  workspace: {
    categories: () => request('/workspace/categories/'),
    createCategory: (payload) =>
      request('/workspace/categories/', { method: 'POST', body: payload }),
    updateCategory: (id, payload) =>
      request(`/workspace/categories/${id}/`, { method: 'PATCH', body: payload }),
    deleteCategory: (id) =>
      request(`/workspace/categories/${id}/`, { method: 'DELETE' }),
    settings: () => request('/workspace/settings/'),
    saveSettings: (payload) =>
      request('/workspace/settings/', { method: 'PATCH', body: payload }),
    templates: () => request('/workspace/templates/'),
    createTemplate: (payload) =>
      request('/workspace/templates/', { method: 'POST', body: payload }),
    updateTemplate: (id, payload) =>
      request(`/workspace/templates/${id}/`, { method: 'PATCH', body: payload }),
    deleteTemplate: (id) =>
      request(`/workspace/templates/${id}/`, { method: 'DELETE' }),
    applyTemplate: (key) =>
      request(`/workspace/templates/${key}/apply/`, { method: 'POST', body: {} }),
    resetLearning: () =>
      request('/workspace/learning/reset/', { method: 'POST', body: {} }),
  },

  statuses: {
    list: () => request('/applications/statuses/'),
    create: (payload) =>
      request('/applications/statuses/', { method: 'POST', body: payload }),
    update: (id, payload) =>
      request(`/applications/statuses/${id}/`, { method: 'PATCH', body: payload }),
    remove: (id) =>
      request(`/applications/statuses/${id}/`, { method: 'DELETE' }),
  },

  taxonomy: {
    get: () => request('/applications/taxonomy/'),
  },

  // Sergi stant köprüsü (ziyaretçi QR'ı → büyük ekran)
  stand: {
    info: (token) => request(`/applications/stand/${token}/`, { auth: false }),
    submit: (token, payload) =>
      request(`/applications/stand/${token}/submit/`, {
        method: 'POST',
        body: payload,
        auth: false,
      }),
    status: () => request('/applications/stand/status/'),
    toggle: (payload) =>
      request('/applications/stand/toggle/', { method: 'POST', body: payload }),
    clear: () =>
      request('/applications/stand/clear/', { method: 'POST', body: {} }),
    remove: (id) =>
      request(`/applications/stand/${id}/`, { method: 'DELETE' }),
  },

  // Girişsiz alan analizi: metin ve/veya PDF CV
  discover: {
    analyze: (text, file) => {
      if (file) {
        const form = new FormData();
        if (text) form.append('text', text);
        form.append('file', file);
        return request('/applications/discover/', {
          method: 'POST',
          body: form,
          auth: false,
        });
      }
      return request('/applications/discover/', {
        method: 'POST',
        body: { text },
        auth: false,
      });
    },
  },

  imap: {
    getSettings: () => request('/mailbox/settings/'),
    saveSettings: (payload) =>
      request('/mailbox/settings/', { method: 'PUT', body: payload }),
    testConnection: (payload) =>
      request('/mailbox/test-connection/', { method: 'POST', body: payload }),
    sync: () => request('/mailbox/sync/', { method: 'POST', body: {} }),
  },
};

export function mapApplication(item) {
  return {
    ...item,
    effectiveCategory: item.manual_category || item.predicted_category || '',
  };
}
