import { MOCK_APPLICATIONS } from '../data/mockApplications';

// Backend hazır olduğunda false yap ve kendi IP/URL adresini gir
const USE_MOCK = true;
const API_BASE_URL = 'http://10.0.2.2:8000/api'; // Android Emulator için localhost

// Backend alan adlarını frontend formatına eşitler
const mapApiItem = (item) => ({
  id: item.id,
  aday_adi: item.aday_adi || item.sender_name || 'İsimsiz Aday',
  tarih: item.tarih || item.sent_at || item.created_at || '',
  predicted_category: item.predicted_category ?? null,
  confidence_score:
    typeof item.confidence_score === 'number' ? item.confidence_score : null,
  manual_category: item.manual_category ?? null,
});

export const getApplications = async () => {
  if (USE_MOCK) {
    return new Promise((resolve) =>
      setTimeout(() => resolve(MOCK_APPLICATIONS.map(mapApiItem)), 400)
    );
  }

  const response = await fetch(`${API_BASE_URL}/applications/`, {
    method: 'GET',
    headers: { 'Content-Type': 'application/json' },
  });

  if (!response.ok) {
    throw new Error(`Başvurular alınamadı (HTTP ${response.status})`);
  }

  const data = await response.json();
  const list = Array.isArray(data) ? data : data.results || [];
  return list.map(mapApiItem);
};

export const updateApplicationCategory = async (id, newCategory) => {
  if (USE_MOCK) {
    return new Promise((resolve) =>
      setTimeout(() => resolve({ id, manual_category: newCategory }), 250)
    );
  }

  const response = await fetch(`${API_BASE_URL}/applications/${id}/`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ manual_category: newCategory }),
  });

  if (!response.ok) {
    throw new Error(`Kategori güncellenemedi (HTTP ${response.status})`);
  }

  return response.json();
};