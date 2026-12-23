<script>
  import { STATUS_LABELS } from '../categories.js';
  import { effectiveKeyFor, taxonomy } from '../taxonomy.js';
  import { formatDateTime, formatPercent } from '../tr.js';
  import CategoryChip from './CategoryChip.svelte';
  import CategoryIcon from './CategoryIcon.svelte';
  import PhotoAvatar from './PhotoAvatar.svelte';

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

  function initialsFor(item) {
    return (item.sender_name || item.sender_email || '?')
      .trim()
      .split(/\s+/)
      .slice(0, 2)
      .map((w) => w[0])
      .join('')
      .toLocaleUpperCase('tr-TR');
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
    <div class="row" class:selected={selectedIds.includes(item.id)} role="listitem">
      <label class="select-cell" aria-label={`${item.subject || 'Başvuru'} seç`}>
        <input
          type="checkbox"
          checked={selectedIds.includes(item.id)}
          onchange={() => toggle(item.id)}
        />
      </label>
      <button type="button" class="row-main-btn" onclick={() => onopen(item)}>
        <PhotoAvatar
          applicationId={item.id}
          attachmentId={item.photo_attachment_id}
          tone="var(--ink)"
          initials={initialsFor(item)}
        />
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
              · <CategoryIcon icon="clip" size={11} /> {item.attachment_count} ek
            {/if}
            {#if item.has_duplicate}
              · <span class="dup-badge">mükerrer</span>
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
    border: 1px solid var(--hairline);
    background: var(--card);
  }

  .row {
    display: flex;
    align-items: stretch;
    border-bottom: 1px solid var(--hairline);
  }

  .row:last-child {
    border-bottom: 0;
  }

  .row.selected {
    background: var(--paper);
  }

  .header-row {
    align-items: center;
    background: var(--paper);
    min-height: 40px;
    border-bottom: 1px solid var(--ink);
  }

  .header-label {
    flex: 1;
    padding-left: var(--space-2);
    color: var(--muted);
    font-size: 10.5px;
  }

  .header-meta {
    color: var(--muted);
    width: 132px;
    text-align: right;
    padding-right: 16px;
    text-transform: uppercase;
    font-size: 10px;
    letter-spacing: 0.05em;
  }

  .header-meta:nth-last-child(2) {
    width: 56px;
  }

  .header-meta:last-child {
    width: 96px;
    padding-right: 16px;
  }

  .select-cell {
    display: flex;
    align-items: center;
    justify-content: center;
    min-width: 48px;
    cursor: pointer;
  }

  .select-cell input {
    width: 18px;
    height: 18px;
  }

  .row-main-btn {
    display: flex;
    align-items: center;
    gap: 10px;
    flex: 1;
    min-width: 0;
    min-height: 62px;
    padding: 10px 16px 10px 0;
    background: transparent;
    border: 0;
    color: var(--ink);
    text-align: left;
    border-radius: 0;
  }

  .row-main-btn:hover .row-subject {
    text-decoration: underline;
    text-underline-offset: 3px;
  }

  .row-main {
    display: flex;
    flex-direction: column;
    gap: 2px;
    min-width: 0;
    flex: 1;
  }

  .row-subject {
    font-weight: 600;
    font-size: 14px;
    line-height: 1.3;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    display: inline-flex;
    align-items: center;
    gap: 6px;
  }

  .row-sender {
    color: var(--muted);
    font-size: 11px;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .row-date,
  .row-conf {
    color: var(--muted);
    font-size: 11px;
    white-space: nowrap;
    text-align: right;
  }

  .row-date {
    width: 132px;
    flex: 0 0 132px;
    padding-right: 16px;
  }

  .row-conf {
    width: 56px;
    flex: 0 0 56px;
    padding-right: 16px;
  }

  .row-status {
    display: inline-flex;
    align-items: center;
    justify-content: flex-end;
    gap: 6px;
    width: 96px;
    flex: 0 0 96px;
    color: var(--muted);
    text-transform: uppercase;
    letter-spacing: 0.04em;
    font-size: 10px;
    font-weight: 600;
  }

  .status-mark {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: currentColor;
  }

  .status-accepted {
    color: var(--success-text);
  }

  .status-rejected {
    color: var(--error-text);
  }

  .new-badge {
    background: var(--signal);
    color: #fff;
    font-family: var(--font-mono);
    font-size: 9px;
    font-weight: 600;
    letter-spacing: 0.05em;
    padding: 1px 5px;
    flex: 0 0 auto;
  }

  .dup-badge {
    color: var(--warning-text);
    font-family: var(--font-mono);
    font-size: 9.5px;
    text-transform: uppercase;
    letter-spacing: 0.04em;
  }

  @media (max-width: 860px) {
    .row-date,
    .row-conf,
    .header-meta {
      display: none;
    }

    .row-subject {
      white-space: normal;
      display: block;
    }

    .row-status {
      width: auto;
      flex: 0 0 auto;
      min-width: 0;
      font-size: 9px;
    }

    .row-main-btn {
      padding-right: 10px;
      gap: 8px;
    }

    .select-cell {
      min-width: 42px;
    }
  }
</style>
