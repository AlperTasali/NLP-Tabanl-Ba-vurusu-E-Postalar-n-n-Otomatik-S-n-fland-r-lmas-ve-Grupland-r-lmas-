// Aktif çalışma alanı profilinin taksonomisi (hr | student).
// /discover auth'suz olduğu için categories.js içindeki statik HR meta haritası
// public yedek olarak korunur; burası oturum açmış uygulama ekranlarını besler.
import { writable } from 'svelte/store';

import { api } from './api.js';
import { CATEGORIES as HR_CATEGORIES } from './categories.js';

const UNCLASSIFIED_COLUMN = {
  key: 'unclassified',
  groupKey: 'unclassified',
  code: 'unclassified',
  name: '',
  short: 'Sınıflandırılmamış',
  icon: 'unknown',
  colorKey: 'unclassified',
};

const ICON_BY_COLOR_KEY = {
  frontend: 'monitor',
  backend: 'server',
  mobile: 'mobile',
  data: 'database',
  devops: 'devops',
  qa: 'qa',
  uiux: 'uiux',
  network: 'network',
  exam: 'exam',
  assignment: 'assignment',
  career: 'career',
  club: 'club',
  admin: 'admin',
  noise: 'noise',
  unclassified: 'unknown',
};

function slug(value) {
  return String(value ?? '')
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-|-$/g, '');
}

function toColumn(category) {
  const colorKey = category.color_key || category.code;
  return {
    key: colorKey, // CSS renk sınıfları için (çakışabilir)
    groupKey: `g-${slug(category.code) || colorKey}`, // benzersiz gruplama kimliği
    code: category.code,
    name: category.code,
    short: category.label || category.code,
    description: category.description || '',
    icon: ICON_BY_COLOR_KEY[colorKey] ?? 'unknown',
    colorKey,
  };
}

export function buildColumns(taxonomy) {
  return [...(taxonomy?.categories ?? []).map(toColumn), UNCLASSIFIED_COLUMN];
}

export const HR_FALLBACK = {
  profile: 'hr',
  loaded: false,
  categories: HR_CATEGORIES.map((c) => ({
    code: c.name,
    label: c.short,
    description: '',
    color_key: c.key,
  })),
  unclassified: {
    code: 'unclassified',
    label: 'Sınıflandırılmamış',
    description: '',
    color_key: 'unclassified',
  },
};

export const taxonomy = writable(HR_FALLBACK);

export function resetTaxonomy() {
  taxonomy.set(HR_FALLBACK);
}

export async function loadTaxonomy() {
  try {
    const data = await api.taxonomy.get();
    taxonomy.set({
      profile: data.profile,
      loaded: true,
      categories: data.categories ?? [],
      unclassified: data.unclassified,
    });
    return data;
  } catch {
    // Oturum yoksa veya ağ hatasında HR yedeğine dön (discover davranışı bozulmaz)
    taxonomy.set(HR_FALLBACK);
    return HR_FALLBACK;
  }
}

// Bilinmeyen kategori (örn. profil değişti, eski kartlar kaldı): patlama yok,
// nötr rozet + ham kod; gruplama Sınıflandırılmamış şeridine düşer.
export function metaFor(t, code) {
  if (!code || code === 'unclassified') return UNCLASSIFIED_COLUMN;
  const found = (t?.categories ?? []).find((c) => c.code === code);
  if (found) return toColumn(found);
  return {
    ...UNCLASSIFIED_COLUMN,
    short: code,
    unknown: true,
  };
}

export function groupKeyFor(t, item) {
  const manual = item?.manual_category;
  if (manual === 'unclassified') return 'unclassified';
  const code = manual || item?.predicted_category || '';
  return metaFor(t, code).groupKey;
}

export function effectiveKeyFor(t, item) {
  const manual = item?.manual_category;
  if (manual === 'unclassified') return 'unclassified';
  const code = manual || item?.predicted_category || '';
  return metaFor(t, code).key;
}
