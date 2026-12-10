<script>
  import { STATUS_LABELS, effectiveCategoryKey } from '../categories.js';
  import { formatDateTime, formatPercent } from '../tr.js';
  import CategoryChip from './CategoryChip.svelte';
  import CategoryIcon from './CategoryIcon.svelte';

  let { items = [], onopen = () => {}, selectedIds = $bindable([]), isNew = () => false } = $props();

  function toggle(id) {
    selectedIds = selectedIds.includes(id)
      ? selectedIds.filter((x) => x !== id)
      : [...selectedIds, id];
  }

  const allSelected = $derived(items.length > 0 && items.every((i) => selectedIds.includes(i.id)));

  function toggleAll() {
    selectedIds = allSelected ? [] : items.map((i) => i.id);
  }
</script>

<div class="list" role="list">
  <div class="row header-row">
    <label class="select-cell" aria-label="Tümünü seç">
      <input type="checkbox" checked={allSelected} onchange={toggleAll} />
    </label>
    <span class="mono-label header-label">Başvuru</span>
    <span class="mono-meta header-meta">Tarih</span>
    <span class="mono-meta header-meta">Güven</span>
    <span class="mono-meta header-meta">Durum</span>
  </div>
  {#each items as item (item.id)}
    <div class="row cat-{effectiveCategoryKey(item)}" class:selected={selectedIds.includes(item.id)}>
      <label class="select-cell" aria-label={`${item.subject || 'Başvuru'} seç`}>
        <input
          type="checkbox"
          checked={selectedIds.includes(item.id)}
          onchange={() => toggle(item.id)}
        />
      </label>
      <button type="button" class="row-main-btn" onclick={() => onopen(item)}>
        <CategoryChip
          categoryValue={item.manual_category === 'unclassified'
            ? ''
            : item.manual_category || item.predicted_category}
          small
        />
        <span class="row-main">
          <span class="row-subject">
            {item.subject || '(konusuz)'}
            {#if isNew(item)}<span class="new-badge">YENİ</span>{/if}
          </span>
          <span class="row-sender mono-meta">
            {item.sender_name || item.sender_email}
            {#if item.attachment_count > 0}
              · <CategoryIcon icon="clip" size={12} /> {item.attachment_count} ek
            {/if}
            {#if item.has_duplicate}
              · <span class="dup-badge">mükerrer olabilir</span>
            {/if}
          </span>
        </span>
        <span class="row-date mono-meta">{formatDateTime(item.sent_at || item.created_at)}</span>
        <span class="row-conf mono-meta">{formatPercent(item.confidence_score)}</span>
        <span
          class="row-status mono-meta"
          class:status-accepted={item.status === 'accepted'}
          class:status-rejected={item.status === 'rejected'}
        >
          <span class="status-mark" aria-hidden="true"></span>
          {STATUS_LABELS[item.status] ?? item.status}
        </span>
      </button>
    </div>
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
    align-items: stretch;
    border-bottom: 1px solid var(--hairline);
    border-left: 8px solid var(--ink);
  }

  .row:last-child {
    border-bottom: 0;
  }

  .row.selected {
    background: var(--paper);
  }

  .header-row {
    align-items: center;
    border-left-color: var(--ink);
    background: var(--paper);
    min-height: 44px;
  }

  .header-label {
    flex: 1;
    padding-left: var(--space-2);
  }

  .header-meta {
    color: var(--muted);
    padding-right: var(--space-4);
    text-transform: uppercase;
    font-size: 11px;
    letter-spacing: 0.06em;
  }

  .select-cell {
    display: flex;
    align-items: center;
    justify-content: center;
    min-width: 52px;
    cursor: pointer;
  }

  .select-cell input {
    width: 22px;
    height: 22px;
    accent-color: var(--signal);
    cursor: pointer;
  }

  .row-main-btn {
    display: flex;
    align-items: center;
    gap: var(--space-3);
    flex: 1;
    min-width: 0;
    min-height: 64px;
    padding: var(--space-3) var(--space-4) var(--space-3) 0;
    background: transparent;
    border: 0;
    color: var(--ink);
    text-align: left;
    border-radius: 0;
  }

  .cat-frontend { border-left-color: var(--cat-frontend-solid); }
  .cat-backend { border-left-color: var(--cat-backend-solid); }
  .cat-data { border-left-color: var(--cat-data-solid); }
  .cat-network { border-left-color: var(--cat-network-solid); }
  .cat-unclassified { border-left-color: var(--cat-unclassified-solid); }
  .cat-mobile { border-left-color: var(--cat-mobile-solid); }
  .cat-devops { border-left-color: var(--cat-devops-solid); }
  .cat-qa { border-left-color: var(--cat-qa-solid); }
  .cat-uiux { border-left-color: var(--cat-uiux-solid); }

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
    display: inline-flex;
    align-items: center;
    gap: var(--space-2);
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

  .dup-badge {
    border: 2px solid var(--warning-text);
    background: var(--warning-bg);
    color: var(--warning-text);
    padding: 0 4px;
    font-size: 10px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.04em;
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
    min-width: 96px;
    justify-content: flex-end;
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
    .row-date,
    .header-meta {
      display: none;
    }
  }
</style>
