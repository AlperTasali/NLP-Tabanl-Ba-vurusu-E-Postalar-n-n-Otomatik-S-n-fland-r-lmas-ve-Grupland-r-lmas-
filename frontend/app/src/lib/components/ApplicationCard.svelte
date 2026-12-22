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

<button type="button" class="card cat-{catKey}" onclick={() => onopen(item)}>
  <span class="card-top">
    <span class="card-top-main">
      <PhotoAvatar
        applicationId={item.id}
        attachmentId={item.photo_attachment_id}
        {initials}
        tone={`var(--cat-${catKey}-solid)`}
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
    {#if learned}<span class="learned-chip">DÜZELTMENDEN ÖĞRENİLDİ</span>{/if}
  </span>
  <span class="card-sender mono-meta">
    {item.sender_name || item.sender_email}
  </span>
  <span class="card-preview">{item.preview || ''}</span>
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
      · <CategoryIcon icon="clip" size={12} /> {item.attachment_count} ek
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
    gap: 4px;
    width: 100%;
    text-align: left;
    background: var(--card);
    border: var(--border);
    border-top: 6px solid var(--ink);
    border-radius: 0;
    padding: var(--space-3);
    color: var(--ink);
    min-height: 44px;
  }

  .card {
    transition:
      transform 0.14s var(--ease-out-expo),
      box-shadow 0.14s var(--ease-out-expo);
  }

  .card:hover {
    transform: translate(-2px, -2px);
    box-shadow: 4px 4px 0 var(--hard-shadow);
  }

  .card:active {
    transform: translate(2px, 2px);
    box-shadow: 0 0 0 var(--hard-shadow);
  }

  .avatar {
    width: 36px;
    height: 36px;
    flex: 0 0 36px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    border: 2px solid var(--ink);
    color: #fff;
    font-family: var(--font-body);
    font-weight: 900;
    font-stretch: 115%;
    font-size: 13px;
    letter-spacing: 0.02em;
  }

  .card-top-main {
    display: inline-flex;
    align-items: center;
    gap: var(--space-2);
    min-width: 0;
  }

  .cat-frontend {
    border-top-color: var(--cat-frontend-solid);
  }
  .cat-backend {
    border-top-color: var(--cat-backend-solid);
  }
  .cat-data {
    border-top-color: var(--cat-data-solid);
  }
  .cat-network {
    border-top-color: var(--cat-network-solid);
  }
  .cat-unclassified {
    border-top-color: var(--cat-unclassified-solid);
  }
  .cat-mobile {
    border-top-color: var(--cat-mobile-solid);
  }
  .cat-devops {
    border-top-color: var(--cat-devops-solid);
  }
  .cat-qa {
    border-top-color: var(--cat-qa-solid);
  }
  .cat-uiux {
    border-top-color: var(--cat-uiux-solid);
  }
  .cat-exam {
    border-top-color: var(--cat-exam-solid);
  }
  .cat-assignment {
    border-top-color: var(--cat-assignment-solid);
  }
  .cat-career {
    border-top-color: var(--cat-career-solid);
  }
  .cat-club {
    border-top-color: var(--cat-club-solid);
  }
  .cat-admin {
    border-top-color: var(--cat-admin-solid);
  }
  .cat-noise {
    border-top-color: var(--cat-noise-solid);
  }

  .card-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--space-2);
  }

  .conf {
    color: var(--muted);
  }

  .card-subject {
    font-weight: 600;
    font-size: 15px;
    line-height: 1.35;
  }

  .card-sender {
    color: var(--muted);
  }

  .card-preview {
    color: var(--muted);
    font-size: 13px;
    line-height: 1.45;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }

  .card-meta {
    color: var(--muted);
    margin-top: auto;
  }

  .card-subject {
    display: inline-flex;
    align-items: center;
    gap: var(--space-2);
    flex-wrap: wrap;
  }

  .new-badge {
    background: var(--signal);
    color: #fff;
    font-family: var(--font-mono);
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 0.06em;
    padding: 2px 6px;
  }

  .learned-chip {
    background: var(--brass);
    color: var(--ink);
    border: 2px solid var(--ink);
    font-family: var(--font-mono);
    font-size: 9px;
    font-weight: 600;
    letter-spacing: 0.04em;
    padding: 1px 4px;
  }

  .conf-bar {
    display: block;
    height: 6px;
    border: 2px solid var(--ink);
    background: var(--paper);
    margin-top: 2px;
  }

  .conf-fill {
    display: block;
    height: 100%;
    background: var(--ink);
  }

  .cat-frontend .conf-fill {
    background: var(--cat-frontend-solid);
  }
  .cat-backend .conf-fill {
    background: var(--cat-backend-solid);
  }
  .cat-data .conf-fill {
    background: var(--cat-data-solid);
  }
  .cat-network .conf-fill {
    background: var(--cat-network-solid);
  }
  .cat-unclassified .conf-fill {
    background: var(--cat-unclassified-solid);
  }
  .cat-frontend .avatar { background: var(--cat-frontend-solid); }
  .cat-backend .avatar { background: var(--cat-backend-solid); }
  .cat-mobile .avatar { background: var(--cat-mobile-solid); }
  .cat-data .avatar { background: var(--cat-data-solid); }
  .cat-devops .avatar { background: var(--cat-devops-solid); }
  .cat-qa .avatar { background: var(--cat-qa-solid); }
  .cat-uiux .avatar { background: var(--cat-uiux-solid); }
  .cat-network .avatar { background: var(--cat-network-solid); }
  .cat-unclassified .avatar { background: var(--cat-unclassified-solid); }

  .cat-mobile .conf-fill {
    background: var(--cat-mobile-solid);
  }
  .cat-devops .conf-fill {
    background: var(--cat-devops-solid);
  }
  .cat-qa .conf-fill {
    background: var(--cat-qa-solid);
  }
  .cat-uiux .conf-fill {
    background: var(--cat-uiux-solid);
  }
</style>
