// Başvuru durumları: şirket özelleştirmesi için API'den gelen listeyle kullanılır.
// API henüz yüklenmediyse varsayılanlar geçici olarak gösterilir.
export const DEFAULT_STATUSES = [
  { id: 'new', key: 'new', label: 'Yeni', tone: 'info', position: 1 },
  { id: 'reviewed', key: 'reviewed', label: 'İncelendi', tone: 'neutral', position: 2 },
  { id: 'interview', key: 'interview', label: 'Mülakat', tone: 'warning', position: 3 },
  { id: 'accepted', key: 'accepted', label: 'Kabul', tone: 'success', position: 4 },
  { id: 'rejected', key: 'rejected', label: 'Ret', tone: 'danger', position: 5 },
];

export const STATUS_TONES = [
  { key: 'neutral', label: 'Nötr' },
  { key: 'info', label: 'Bilgi' },
  { key: 'warning', label: 'Uyarı' },
  { key: 'success', label: 'Olumlu' },
  { key: 'danger', label: 'Olumsuz' },
];

export function statusLabel(list, key) {
  if (!key) return '-';
  const pool = Array.isArray(list) && list.length ? list : DEFAULT_STATUSES;
  return pool.find((item) => item.key === key)?.label ?? key;
}

export function statusTone(list, key) {
  if (!key) return 'neutral';
  const pool = Array.isArray(list) && list.length ? list : DEFAULT_STATUSES;
  return pool.find((item) => item.key === key)?.tone ?? 'neutral';
}
