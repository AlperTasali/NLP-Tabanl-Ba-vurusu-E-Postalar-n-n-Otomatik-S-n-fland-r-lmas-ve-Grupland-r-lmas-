import { DEFAULT_STATUSES } from './statuses.js';

// Kategori sözlüğü: Kanban kolonları + chip renkleri (theme.css değişkenleriyle eşleşir).
export const CATEGORIES = [
  { key: 'frontend', name: 'Frontend Developer', short: 'Frontend', icon: 'monitor' },
  { key: 'backend', name: 'Backend Developer', short: 'Backend', icon: 'server' },
  { key: 'mobile', name: 'Mobile Developer', short: 'Mobil', icon: 'mobile' },
  { key: 'data', name: 'Data Scientist', short: 'Data', icon: 'database' },
  { key: 'devops', name: 'DevOps Engineer', short: 'DevOps', icon: 'devops' },
  { key: 'qa', name: 'QA Engineer', short: 'QA', icon: 'qa' },
  { key: 'uiux', name: 'UI/UX Designer', short: 'UI/UX', icon: 'uiux' },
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

export const STATUS_LABELS = Object.fromEntries(
  DEFAULT_STATUSES.map((status) => [status.key, status.label]),
);

// Şerit renk aileleri: kullanıcı 8 belirgin renk + nötr seçer. Şablonların
// kullandığı ek anahtarlar (exam, career, club...) aynı görsel aileye bağlanır.
export const COLOR_FAMILIES = [
  { key: 'frontend', label: 'Kobalt', aliases: ['frontend', 'admin'] },
  { key: 'backend', label: 'Vermilyon', aliases: ['backend'] },
  { key: 'mobile', label: 'Mor', aliases: ['mobile', 'exam'] },
  { key: 'data', label: 'Hardal', aliases: ['data'] },
  { key: 'devops', label: 'Turkuaz', aliases: ['devops', 'assignment'] },
  { key: 'qa', label: 'Pembe', aliases: ['qa'] },
  { key: 'uiux', label: 'Turuncu', aliases: ['uiux', 'club'] },
  { key: 'network', label: 'Yeşil', aliases: ['network', 'career'] },
  { key: 'unclassified', label: 'Nötr', aliases: ['unclassified', 'noise'] },
];

const FAMILY_BY_KEY = new Map(
  COLOR_FAMILIES.flatMap((family) => family.aliases.map((alias) => [alias, family])),
);

export function colorFamilyKey(colorKey) {
  return (FAMILY_BY_KEY.get(colorKey) ?? COLOR_FAMILIES[COLOR_FAMILIES.length - 1]).key;
}

export function colorFamilyLabel(colorKey) {
  return (FAMILY_BY_KEY.get(colorKey) ?? COLOR_FAMILIES[COLOR_FAMILIES.length - 1]).label;
}
