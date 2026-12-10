// Türkçe duyarlı küçük yardımcılar.
// JS toUpperCase() locale-duyarsızdır ('i' -> 'I'); Türkçe metinlerde bunu kullanmayın.
export function trUpper(text) {
  return (text ?? '').toLocaleUpperCase('tr-TR');
}

export function formatDateTime(iso) {
  if (!iso) return '-';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '-';
  return d.toLocaleString('tr-TR', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export function formatPercent(value) {
  if (value === null || value === undefined) return '%-';
  return `%${Math.round(value * 100)}`;
}
