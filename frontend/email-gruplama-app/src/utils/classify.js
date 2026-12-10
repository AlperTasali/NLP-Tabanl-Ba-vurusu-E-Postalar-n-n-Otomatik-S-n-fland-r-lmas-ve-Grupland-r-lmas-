export const CATEGORIES = [
  'Frontend Developer',
  'Backend Developer',
  'Data Scientist',
  'Network Engineer',
];
export const UNCLASSIFIED = 'Sınıflandırılmamış';
export const COLUMN_ORDER = [...CATEGORIES, UNCLASSIFIED];

export const CONFIDENCE_THRESHOLD = 0.5;

// Manuel seçim varsa her zaman önceliklidir; yoksa NLP tahmini + güven eşiği kontrol edilir
export const resolveCategory = (item) => {
  if (item.manual_category && COLUMN_ORDER.includes(item.manual_category)) {
    return item.manual_category;
  }

  const { predicted_category: cat, confidence_score: score } = item;
  if (!cat || !CATEGORIES.includes(cat)) return UNCLASSIFIED;
  if (typeof score !== 'number' || score < CONFIDENCE_THRESHOLD) return UNCLASSIFIED;
  return cat;
};

export const normalizeApplications = (items) =>
  items.map((item) => ({
    ...item,
    category: resolveCategory(item),
    isManual: Boolean(item.manual_category),
  }));

export const groupByCategory = (items) => {
  const groups = Object.fromEntries(COLUMN_ORDER.map((c) => [c, []]));
  items.forEach((item) => {
    const target = groups[item.category] ? item.category : UNCLASSIFIED;
    groups[target].push(item);
  });
  return groups;
};

export const formatDate = (iso) => {
  const d = new Date(iso);
  return Number.isNaN(d.getTime())
    ? '-'
    : d.toLocaleDateString('tr-TR', { day: '2-digit', month: 'short', year: 'numeric' });
};