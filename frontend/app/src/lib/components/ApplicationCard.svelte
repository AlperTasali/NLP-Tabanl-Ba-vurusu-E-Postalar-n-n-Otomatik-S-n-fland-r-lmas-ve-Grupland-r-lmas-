<script>
  import { effectiveCategoryKey, categoryMeta } from '../categories.js';
  import { formatDateTime, formatPercent } from '../tr.js';
  import CategoryChip from './CategoryChip.svelte';
  import CategoryIcon from './CategoryIcon.svelte';

  let { item, onopen = () => {}, isNewFlag = false } = $props();
  const meta = $derived(categoryMeta(item.manual_category || item.predicted_category));
</script>

<button type="button" class="card cat-{effectiveCategoryKey(item)}" onclick={() => onopen(item)}>
  <span class="card-top">
    <CategoryChip categoryValue={meta.name} small />
    {#if item.confidence_score !== null && item.confidence_score !== undefined}
      <span class="mono-meta conf">{formatPercent(item.confidence_score)}</span>
    {/if}
  </span>
  <span class="card-subject">
    {item.subject || '(konusuz)'}
    {#if isNewFlag}<span class="new-badge">YENİ</span>{/if}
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

  .card:active {
    transform: translate(2px, 2px);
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
