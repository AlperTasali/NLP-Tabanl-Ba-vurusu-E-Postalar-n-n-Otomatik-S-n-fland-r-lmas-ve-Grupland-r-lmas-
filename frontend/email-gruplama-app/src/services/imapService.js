// Backend hazır olduğunda false yap ve kendi IP/URL adresini gir
const USE_MOCK = true;
const API_BASE_URL = 'http://10.0.2.2:8000/api';

let mockSavedSettings = {
  host: 'imap.gmail.com',
  port: '993',
  username: '',
  password: '',
  use_ssl: true,
  folder: 'INBOX',
};

export const getImapSettings = async () => {
  if (USE_MOCK) {
    return new Promise((resolve) =>
      setTimeout(() => resolve({ ...mockSavedSettings }), 300)
    );
  }

  const response = await fetch(`${API_BASE_URL}/mailbox/settings/`, {
    method: 'GET',
    headers: { 'Content-Type': 'application/json' },
  });

  if (!response.ok) {
    throw new Error(`IMAP ayarları alınamadı (HTTP ${response.status})`);
  }

  return response.json();
};

export const testImapConnection = async (settings) => {
  if (USE_MOCK) {
    return new Promise((resolve, reject) =>
      setTimeout(() => {
        if (settings.password.length < 4) {
          reject(new Error('Kimlik doğrulama başarısız. Şifreyi kontrol edin.'));
          return;
        }
        resolve({
          success: true,
          message: `${settings.host}:${settings.port} sunucusuna başarıyla bağlanıldı.`,
        });
      }, 800)
    );
  }

  const response = await fetch(`${API_BASE_URL}/mailbox/test-connection/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      ...settings,
      port: Number(settings.port),
    }),
  });

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || data.error || 'Bağlantı testi başarısız oldu.');
  }

  return {
    success: true,
    message: data.message || 'IMAP bağlantısı başarılı.',
  };
};

export const saveImapSettings = async (settings) => {
  if (USE_MOCK) {
    return new Promise((resolve) =>
      setTimeout(() => {
        mockSavedSettings = { ...settings };
        resolve({ success: true, data: mockSavedSettings });
      }, 500)
    );
  }

  const response = await fetch(`${API_BASE_URL}/mailbox/settings/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      ...settings,
      port: Number(settings.port),
    }),
  });

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || data.error || 'Ayarlar kaydedilemedi.');
  }

  return data;
};