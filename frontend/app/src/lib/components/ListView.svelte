<script>
  import { STATUS_LABELS, effectiveCategoryKey } from '../categories.js';
  import { formatDateTime, formatPercent } from '../tr.js';
  import CategoryChip from './CategoryChip.svelte';

  let { items = [], onopen = () => {} } = $props();
</script>

<div class="list" role="list">
  {#each items as item (item.id)}
    <button
      type="button"
      class="row cat-{effectiveCategoryKey(item)}"
      onclick={() => onopen(item)}
      role="listitem"
    >
      <CategoryChip
        categoryValue={item.manual_category === 'unclassified'
          ? ''
          : item.manual_category || item.predicted_category}
        small
      />
      <span class="row-main">
        <span class="row-subject">{item.subject || '(konusuz)'}</span>
        <span class="row-sender mono-meta">
          {item.sender_name || item.sender_email}
        </span>
      </span>
      <span class="row-date mono-meta">{formatDateTime(item.sent_at || item.created_at)}</span>
      <span class="row-conf mono-meta">
        {formatPercent(item.confidence_score)}
      </span>
      <span class="row-status mono-meta" class:status-accepted={item.status === 'accepted'} class:status-rejected={item.status === 'rejected'}>
        <span class="status-mark" aria-hidden="true"></span>
        {STATUS_LABELS[item.status] ?? item.status}
      </span>
    </button>
  {/each}
</div>

<style>
  .list {
    display: flex;
    flex-direction: column;
    border: var(--border);
    background: var(--card);
  }

  .row {
    display: flex;
    align-items: center;
    gap: var(--space-3);
    width: 100%;
    min-height: 64px;
    padding: var(--space-3) var(--space-4);
    background: transparent;
    border: 0;
    border-left: 8px solid var(--ink);
    border-bottom: 1px solid var(--hairline);
    color: var(--ink);
    text-align: left;
    border-radius: 0;
  }

  .row:last-child {
    border-bottom: 0;
  }

  .row:active {
    background: var(--paper);
  }

  .cat-frontend { border-left-color: var(--cat-frontend-solid); }
  .cat-backend { border-left-color: var(--cat-backend-solid); }
  .cat-data { border-left-color: var(--cat-data-solid); }
  .cat-network { border-left-color: var(--cat-network-solid); }
  .cat-unclassified { border-left-color: var(--cat-unclassified-solid); }

  .row-main {
    display: flex;
    flex-direction: column;
    min-width: 0;
    flex: 1;
  }

  .row-subject {
    font-weight: 600;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .row-sender,
  .row-date,
  .row-conf {
    color: var(--muted);
    white-space: nowrap;
  }

  .row-status {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    font-size: 11px;
    font-weight: 600;
  }

  .status-mark {
    width: 0;
    height: 0;
    border-left: 6px solid transparent;
    border-right: 6px solid transparent;
    border-bottom: 10px solid var(--muted);
  }

  .status-accepted .status-mark {
    border-bottom-color: var(--signal);
  }

  .status-rejected .status-mark {
    border-bottom-color: var(--ink);
  }

  @media (max-width: 720px) {
    .row-date {
      display: none;
    }
  }
</style>
