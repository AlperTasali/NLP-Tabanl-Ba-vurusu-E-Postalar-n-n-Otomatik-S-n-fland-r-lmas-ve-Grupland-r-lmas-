<script>
  import { effectiveKeyFor, metaFor, taxonomy } from '../taxonomy.js';
  import { formatDateTime, formatPercent } from '../tr.js';
  import CategoryChip from './CategoryChip.svelte';
  import CategoryIcon from './CategoryIcon.svelte';
  import PhotoAvatar from './PhotoAvatar.svelte';

  let { item, onopen = () => {}, isNewFlag = false, learned = false } = $props();
  const meta = $derived(metaFor($taxonomy, item.manual_category === 'unclassified' ? '' : item.manual_category || item.predicted_category));
  const catKey = $derived(effectiveKeyFor($taxonomy, item));
  const initials = $derived(
    (item.sender_name || item.sender_email || '?')
      .trim()
      .split(/\s+/)
      .slice(0, 2)
      .map((w) => w[0])
      .join('')
      .toLocaleUpperCase('tr-TR'),
  );
</script>

<button type="button" class="card cat-{catKey}" data-cat={catKey} onclick={() => onopen(item)}>
  <span class="card-top">
    <span class="card-top-main">
      <PhotoAvatar
        applicationId={item.id}
        attachmentId={item.photo_attachment_id}
        {initials}
        tone="var(--ink)"
      />
      <CategoryChip categoryValue={meta.unknown ? meta.short : meta.name} small />
    </span>
    {#if item.confidence_score !== null && item.confidence_score !== undefined}
      <span class="mono-meta conf">{formatPercent(item.confidence_score)}</span>
    {/if}
  </span>
  <span class="card-subject">
    {item.subject || '(konusuz)'}
    {#if isNewFlag}<span class="new-badge">YENİ</span>{/if}
    {#if learned}<span class="learned-chip">ÖĞRENİLDİ</span>{/if}
  </span>
  <span class="card-sender mono-meta">
    {item.sender_name || item.sender_email}
  </span>
  {#if item.preview}
    <span class="card-preview">{item.preview}</span>
  {/if}
  {#if item.confidence_score !== null && item.confidence_score !== undefined}
    <span class="conf-bar" aria-hidden="true">
      <span class="conf-fill" style="width: {Math.round(item.confidence_score * 100)}%"></span>
    </span>
  {/if}
  <span class="card-meta mono-meta">
    {formatDateTime(item.sent_at || item.created_at)}
    {#if item.manual_category && item.manual_category !== 'unclassified'}
      · manuel
    {/if}
    {#if item.attachment_count > 0}
      · <CategoryIcon icon="clip" size={11} /> {item.attachment_count} ek
    {/if}
    {#if item.has_duplicate}
      · mükerrer olabilir
    {/if}
  </span>
</button>

<style>
  .card {
    display: flex;
    flex-direction: column;
    gap: 5px;
    width: 100%;
    text-align: left;
    background: var(--card);
    border: 1px solid var(--hairline);
    border-left: 3px solid var(--cat-color-solid, var(--ink));
    border-radius: 0;
    padding: 11px 12px 11px 10px;
    color: var(--ink);
    min-height: 44px;
    transition: border-color 0.12s ease, background-color 0.12s ease;
  }

  .card:hover,
  .card:focus-visible {
    border-color: var(--ink);
    border-left-color: var(--cat-color-solid, var(--ink));
    background: var(--paper);
  }

  .card-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--space-2);
  }

  .card-top-main {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    min-width: 0;
  }

  .conf {
    color: var(--muted);
    font-size: 10.5px;
    white-space: nowrap;
  }

  .card-subject {
    font-weight: 600;
    font-size: 14px;
    line-height: 1.3;
    overflow-wrap: anywhere;
  }

  .card-sender {
    color: var(--muted);
    font-size: 11px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .card-preview {
    color: var(--muted);
    font-size: 12px;
    line-height: 1.4;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }

  .conf-bar {
    display: block;
    height: 2px;
    background: var(--hairline);
    margin-top: 1px;
  }

  .conf-fill {
    display: block;
    height: 100%;
    background: var(--ink);
  }

  .card-meta {
    color: var(--muted);
    font-size: 10px;
    margin-top: 1px;
  }

  .new-badge,
  .learned-chip {
    display: inline-block;
    font-family: var(--font-mono);
    font-size: 9px;
    font-weight: 600;
    letter-spacing: 0.05em;
    padding: 1px 5px;
    margin-left: 5px;
    vertical-align: 1px;
    line-height: 1.4;
  }

  .new-badge {
    background: var(--signal);
    color: #fff;
  }

  .learned-chip {
    border: 1px solid var(--ink);
    color: var(--ink);
  }
</style>
