// Kategori sözlüğü: Kanban kolonları + chip renkleri (theme.css değişkenleriyle eşleşir).
export const CATEGORIES = [
  { key: 'frontend', name: 'Frontend Developer', short: 'Frontend', icon: 'monitor' },
  { key: 'backend', name: 'Backend Developer', short: 'Backend', icon: 'server' },
  { key: 'data', name: 'Data Scientist', short: 'Data', icon: 'database' },
  { key: 'network', name: 'Network Engineer', short: 'Network', icon: 'network' },
];

export const UNCLASSIFIED = {
  key: 'unclassified',
  name: '',
  short: 'Sınıflandırılmamış',
  icon: 'unknown',
};

export const COLUMNS = [...CATEGORIES, UNCLASSIFIED];

export function categoryMeta(apiValue) {
  if (!apiValue) return UNCLASSIFIED;
  return CATEGORIES.find((c) => c.name === apiValue) ?? UNCLASSIFIED;
}

export function effectiveCategoryKey(item) {
  const value = item.manual_category || item.predicted_category || '';
  return categoryMeta(value).key;
}

export const STATUS_LABELS = {
  new: 'Yeni',
  reviewed: 'İncelendi',
  interview: 'Mülakat',
  accepted: 'Kabul',
  rejected: 'Ret',
};
