// Pipeline olaylarını görüntülemek için ortak yardımcılar
// (İşlem Günlüğü sayfası ve Sergi ekranı aynı formatı kullanır).
import { formatPercent } from './tr.js';

export const TERMINAL_PREFIX = {
  fetched: 'IMAP',
  received: 'IN',
  filtered: 'FILTRE',
  parsed: 'PARSE',
  attachment_extracted: 'EKOKU',
  cleaned: 'CLEAN',
  classified: 'ML',
  extracted: 'CV',
  saved: 'DB',
  manual_corrected: 'MANUEL',
  status_changed: 'DURUM',
};

export function timeOf(iso) {
  if (!iso) return '--:--:--';
  return new Date(iso).toLocaleTimeString('tr-TR', { hour12: false });
}

export function detailLines(event) {
  const d = event.detail ?? {};
  switch (event.step) {
    case 'fetched':
      return [
        `Posta kutusu: ${d.mailbox ?? '-'} · UID ${d.uid ?? '-'} · UIDVALIDITY ${d.uid_validity ?? '-'}`,
        d.host ? `Sunucu: ${d.host}` : null,
        d.filtered !== undefined ? `Filtre: ${d.filtered} elenen · ${d.kept ?? '-'} kalan` : null,
      ].filter(Boolean);
    case 'received':
      return [`Kanal: ${d.channel ?? d.source ?? '-'}`];
    case 'parsed':
      return [
        `Konu: ${d.subject ?? '-'}`,
        `Gönderen: ${d.sender_email ?? '-'}`,
        `Gövde: ${d.body_chars ?? 0} karakter · HTML: ${d.html_chars ?? 0} karakter`,
        d.language ? `Dil: ${d.language}` : null,
        d.message_id ? `Message-ID: ${d.message_id}` : null,
      ].filter(Boolean);
    case 'attachment_extracted':
      return [
        `${d.count ?? 0} ek işlendi · ${d.text_chars ?? 0} karakter metin çıkarıldı`,
        d.filenames?.length ? `Dosyalar: ${d.filenames.join(', ')}` : null,
      ].filter(Boolean);
    case 'cleaned':
      return [`Temiz metin: ${d.chars ?? 0} karakter`];
    case 'classified':
      return [
        `${d.adapter ?? ''}`,
        `Kategori: ${d.category ?? '-'} · Güven: ${formatPercent(d.confidence)}`,
        d.reasons?.length
          ? `Gerekçe: ${d.reasons.join(', ')}`
          : 'Gerekçe: eşleşen anahtar kelime yok',
      ];
    case 'extracted':
      return [
        `Telefon: ${d.phone_found ? 'bulundu' : 'bulunamadı'} · Beceri: ${d.skills_count ?? 0} · Deneyim: ${d.experience_years ? `${d.experience_years} yıl` : '-'}`,
      ];
    case 'saved':
      return [`Kaynak: ${d.source ?? '-'}`];
    case 'filtered':
      return [
        `Konu: ${d.subject ?? '-'}`,
        `Gönderen: ${d.sender_email || '-'}`,
        `Neden: ${d.reason ?? 'Alakasız mail'}`,
        'Kanban: eklenmedi',
      ];
    case 'manual_corrected':
      return [
        `${d.from ?? '-'} → ${d.to ?? '-'}${event.actor_email ? ` · ${event.actor_email}` : ''}`,
      ];
    case 'status_changed':
      return [
        `${d.from ?? '-'} → ${d.to ?? '-'}${event.actor_email ? ` · ${event.actor_email}` : ''}`,
      ];
    default:
      return Object.entries(d).map(
        ([k, v]) => `${k}: ${Array.isArray(v) ? v.join(', ') : v}`,
      );
  }
}

export function terminalLine(event) {
  const prefix = (TERMINAL_PREFIX[event.step] ?? 'LOG').padEnd(7, ' ');
  return `[${timeOf(event.created_at)}] ${prefix} ${detailLines(event).join(' · ')}`;
}
