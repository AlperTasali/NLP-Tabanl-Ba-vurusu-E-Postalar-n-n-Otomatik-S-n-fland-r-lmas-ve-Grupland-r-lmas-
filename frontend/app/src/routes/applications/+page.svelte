<script>
  import { onMount } from 'svelte';

  import Banner from '#lib/components/Banner.svelte';
  import Button from '#lib/components/Button.svelte';
  import CategoryChip from '#lib/components/CategoryChip.svelte';
  import CategoryIcon from '#lib/components/CategoryIcon.svelte';
  import EmptyState from '#lib/components/EmptyState.svelte';
  import FilterChip from '#lib/components/FilterChip.svelte';
  import KanbanBoard from '#lib/components/KanbanBoard.svelte';
  import ListView from '#lib/components/ListView.svelte';
  import Modal from '#lib/components/Modal.svelte';
  import SegmentedControl from '#lib/components/SegmentedControl.svelte';
  import Skeleton from '#lib/components/Skeleton.svelte';
  import { COLUMNS, STATUS_LABELS, effectiveCategoryKey } from '#lib/categories.js';
  import { api } from '#lib/api.js';
  import { formatDateTime, formatPercent } from '#lib/tr.js';

  let items = $state([]);
  let summary = $state(null);
  let loading = $state(true);
  let error = $state('');
  let view = $state('kanban');

  let searchDraft = $state('');
  let search = $state('');
  let statusFilter = $state('');
  let categoryFilter = $state('');

  let columns = $state({
    frontend: [],
    backend: [],
    data: [],
    network: [],
    unclassified: [],
  });

  let selected = $state(null);
  let detail = $state(null);
  let detailLoading = $state(false);
  let actionBusy = $state(false);

  function groupColumns(list) {
    const grouped = {
      frontend: [],
      backend: [],
      data: [],
      network: [],
      unclassified: [],
    };
    for (const item of list) grouped[effectiveCategoryKey(item)].push(item);
    return grouped;
  }

  async function load() {
    loading = true;
    error = '';
    try {
      const params = { search, status: statusFilter, category: categoryFilter };
      const [listData, summaryData] = await Promise.all([
        api.applications.listAll(params),
        api.applications.summary(),
      ]);
      items = listData;
      summary = summaryData;
      columns = groupColumns(listData);
    } catch (err) {
      error = err.message || 'Başvurular yüklenemedi.';
    } finally {
      loading = false;
    }
  }

  onMount(load);

  function applySearch(event) {
    event.preventDefault();
    search = searchDraft.trim();
    load();
  }

  async function handleMove(itemId, columnKey) {
    const item = items.find((i) => i.id === itemId);
    if (!item) return;
    if (effectiveCategoryKey(item) === columnKey) return; // aynı kolon: PATCH yok
    const meta = COLUMNS.find((c) => c.key === columnKey);
    const manualValue = columnKey === 'unclassified' ? 'unclassified' : meta.name;
    try {
      await api.applications.patch(itemId, { manual_category: manualValue });
      item.manual_category = manualValue;
      summary = await api.applications.summary();
    } catch (err) {
      error = `Kart taşınamadı: ${err.message}`;
      await load();
    }
  }

  async function openDetail(item) {
    selected = item;
    detail = null;
    detailLoading = true;
    try {
      detail = await api.applications.get(item.id);
    } catch (err) {
      error = err.message || 'Detay açılamadı.';
      selected = null;
    } finally {
      detailLoading = false;
    }
  }

  async function patchSelected(payload) {
    if (!detail) return;
    actionBusy = true;
    try {
      // PATCH cevabı yalnızca değiştirilen alanları içerir; tam detayı yeniden çek.
      await api.applications.patch(detail.id, payload);
      detail = await api.applications.get(detail.id);
      await load();
    } catch (err) {
      error = err.message || 'Güncelleme başarısız.';
    } finally {
      actionBusy = false;
    }
  }

  const totalForBar = $derived(summary?.total || 1);
</script>

<div class="page-head">
  <h1 class="display page-title">Başvurular</h1>
  <SegmentedControl
    bind:value={view}
    options={[
      { value: 'kanban', label: 'Kanban' },
      { value: 'liste', label: 'Liste' },
    ]}
  />
</div>

{#if summary}
  <section class="summary-band" aria-label="Özet">
    <div class="stat">
      <span class="stat-num display">{summary.total}</span>
      <span class="mono-label">toplam başvuru</span>
    </div>
    <div class="stat">
      <span class="stat-num display" class:stat-alert={summary.unclassified > 0}>
        {summary.unclassified}
      </span>
      <span class="mono-label">sınıflandırılmamış</span>
    </div>
    <div class="dist" aria-label="Kategori dağılımı">
      {#each COLUMNS as col (col.key)}
        {@const count =
          col.key === 'unclassified'
            ? (summary.unclassified ?? 0)
            : (summary.by_category?.[col.name] ?? 0)}
        <div class="dist-row">
          <span class="dist-label mono-meta">
            <CategoryIcon icon={col.icon} size={13} />
            {col.key === 'unclassified' ? 'Sınıflandırılmamış' : col.short}
          </span>
          <span class="dist-bar"><span class="dist-fill fill-{col.key}" style="width: {Math.round((count / totalForBar) * 100)}%"></span></span>
          <span class="mono-meta dist-count">{count}</span>
        </div>
      {/each}
    </div>
    <p class="mono-meta last-sync">
      Son senkron: {summary.last_sync_at ? formatDateTime(summary.last_sync_at) : 'henüz yok'}
    </p>
  </section>
{/if}

<form class="toolbar" onsubmit={applySearch} role="search">
  <label class="search-box">
    <span class="mono-label">Ara</span>
    <input
      type="search"
      placeholder="Konu, gönderen ara…"
      bind:value={searchDraft}
      aria-label="Başvurularda ara"
    />
  </label>
  <Button type="submit" variant="ink">Ara</Button>
  <label class="select-box">
    <span class="mono-label">Durum</span>
    <select bind:value={statusFilter} onchange={load} aria-label="Duruma göre filtrele">
      <option value="">Tümü</option>
      {#each Object.entries(STATUS_LABELS) as [value, label]}
        <option {value}>{label}</option>
      {/each}
    </select>
  </label>
  <label class="select-box">
    <span class="mono-label">Kategori</span>
    <select bind:value={categoryFilter} onchange={load} aria-label="Kategoriye göre filtrele">
      <option value="">Tümü</option>
      <option value="unclassified">Sınıflandırılmamış</option>
      {#each COLUMNS.filter((c) => c.key !== 'unclassified') as col}
        <option value={col.name}>{col.name}</option>
      {/each}
    </select>
  </label>
</form>

{#if search || statusFilter || categoryFilter}
  <div class="active-filters">
    <span class="mono-label">Filtreler:</span>
    {#if search}
      <FilterChip
        label={`arama: ${search}`}
        onremove={() => {
          search = '';
          searchDraft = '';
          load();
        }}
      />
    {/if}
    {#if statusFilter}
      <FilterChip
        label={`durum: ${STATUS_LABELS[statusFilter]}`}
        onremove={() => {
          statusFilter = '';
          load();
        }}
      />
    {/if}
    {#if categoryFilter}
      <FilterChip
        label={`kategori: ${categoryFilter === 'unclassified' ? 'Sınıflandırılmamış' : categoryFilter}`}
        onremove={() => {
          categoryFilter = '';
          load();
        }}
      />
    {/if}
  </div>
{/if}

{#if error}
  <Banner kind="error" title="Hata">{error}</Banner>
{/if}

<div class="content">
  {#if loading}
    <Skeleton rows={4} />
  {:else if items.length === 0}
    <EmptyState
      title="Başvuru yok"
      hint="Bu filtrelerle başvuru bulunamadı veya IMAP senkronu henüz çalışmadı. IMAP ayarlarından senkron başlatmayı dene."
    >
      <Button variant="outline" onclick={() => (window.location.href = '/imap')}>
        IMAP ayarlarına git
      </Button>
    </EmptyState>
  {:else if view === 'kanban'}
    <KanbanBoard bind:columns onmove={handleMove} onopen={openDetail} />
    <p class="mono-meta drag-hint">
      Kartı sürükleyerek veya kart detayından “Şu kategoriye taşı” ile kategoriyi değiştir.
    </p>
  {:else}
    <ListView {items} onopen={openDetail} />
  {/if}
</div>

<Modal open={!!selected} title="Başvuru detayı" onclose={() => (selected = null)}>
  {#if detailLoading}
    <Skeleton rows={3} />
  {:else if detail}
    <h3 class="detail-subject headline">{detail.subject || '(konusuz)'}</h3>

    <div class="meta-grid mono-meta">
      <span>Gönderen</span>
      <span>{detail.sender_name ? `${detail.sender_name} ` : ''}&lt;{detail.sender_email}&gt;</span>
      <span>Tarih</span>
      <span>{formatDateTime(detail.sent_at || detail.created_at)}</span>
      <span>Tahmin</span>
      <span>
        <CategoryChip categoryValue={detail.predicted_category} small />
        {#if detail.confidence_score !== null}
          {formatPercent(detail.confidence_score)}
        {/if}
      </span>
      <span>Manuel</span>
      <span>
        {#if detail.manual_category}
          <CategoryChip
            categoryValue={detail.manual_category === 'unclassified' ? '' : detail.manual_category}
            small
          />
        {:else}
          -
        {/if}
      </span>
      <span>Durum</span>
      <span>{STATUS_LABELS[detail.status] ?? detail.status}</span>
    </div>

    <div class="detail-body">
      {(detail.clean_text || detail.body_text || '').trim() || 'Gövde metni yok.'}
    </div>

    {#if detail.attachment_text}
      <h4 class="mono-label section-label">CV metni (PDF ekinden çıkarıldı)</h4>
      <div class="detail-body attachment-body">{detail.attachment_text}</div>
    {/if}

    <h4 class="mono-label section-label">Şu kategoriye taşı</h4>
    <div class="picker">
      {#each COLUMNS as col (col.key)}
        <button
          type="button"
          class="picker-block pick-{col.key}"
          class:active={effectiveCategoryKey(detail) === col.key}
          disabled={actionBusy}
          onclick={() =>
            patchSelected({
              manual_category: col.key === 'unclassified' ? 'unclassified' : col.name,
            })}
        >
          <CategoryIcon icon={col.icon} size={18} />
          <span>{col.key === 'unclassified' ? 'Sınıflandırılmamış' : col.name}</span>
        </button>
      {/each}
    </div>

    <h4 class="mono-label section-label">Durum</h4>
    <div class="status-actions">
      {#each Object.entries(STATUS_LABELS) as [value, label]}
        <button
          type="button"
          class="status-btn"
          class:active={detail.status === value}
          disabled={actionBusy}
          onclick={() => patchSelected({ status: value })}
        >
          {#if value === 'accepted'}
            <span class="wedge" aria-hidden="true"></span>
          {:else if value === 'rejected'}
            <span class="square-mark" aria-hidden="true"></span>
          {/if}
          {label}
        </button>
      {/each}
    </div>
  {/if}
</Modal>

<style>
  .page-head {
    display: flex;
    align-items: flex-end;
    justify-content: space-between;
    gap: var(--space-4);
    flex-wrap: wrap;
    margin-bottom: var(--space-4);
  }

  .page-title {
    font-size: 34px;
  }

  .summary-band {
    border: var(--border);
    background: var(--card);
    padding: var(--space-4);
    display: grid;
    grid-template-columns: auto auto 1fr;
    gap: var(--space-5);
    align-items: start;
    margin-bottom: var(--space-4);
  }

  .stat {
    display: flex;
    flex-direction: column;
    gap: 2px;
  }

  .stat-num {
    font-size: 40px;
    line-height: 1;
  }

  .stat-alert {
    color: var(--signal-text);
  }

  .dist {
    display: flex;
    flex-direction: column;
    gap: 6px;
    min-width: 220px;
  }

  .dist-row {
    display: grid;
    grid-template-columns: 150px 1fr 36px;
    align-items: center;
    gap: var(--space-2);
  }

  .dist-label {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    font-size: 11px;
    font-weight: 600;
  }

  .dist-bar {
    display: block;
    height: 12px;
    border: 2px solid var(--ink);
    background: var(--paper);
  }

  .dist-fill {
    display: block;
    height: 100%;
  }

  .fill-frontend { background: var(--cat-frontend-solid); }
  .fill-backend { background: var(--cat-backend-solid); }
  .fill-data { background: var(--cat-data-solid); }
  .fill-network { background: var(--cat-network-solid); }
  .fill-unclassified { background: var(--cat-unclassified-solid); }

  .dist-count {
    text-align: right;
  }

  .last-sync {
    grid-column: 1 / -1;
    color: var(--muted);
    margin: 0;
  }

  .toolbar {
    display: flex;
    gap: var(--space-3);
    flex-wrap: wrap;
    align-items: flex-end;
    margin-bottom: var(--space-3);
  }

  .search-box,
  .select-box {
    display: flex;
    flex-direction: column;
    gap: 4px;
  }

  .search-box {
    flex: 1;
    min-width: 220px;
  }

  .search-box input,
  .select-box select {
    border: var(--border);
    background: var(--card);
    border-radius: 0;
    min-height: 48px;
    padding: 0 var(--space-3);
    font-size: 15px;
    color: var(--ink);
  }

  .active-filters {
    display: flex;
    align-items: center;
    gap: var(--space-2);
    flex-wrap: wrap;
    margin-bottom: var(--space-3);
  }

  .content {
    display: flex;
    flex-direction: column;
    gap: var(--space-3);
  }

  .drag-hint {
    color: var(--muted);
    margin: 0;
  }

  .detail-subject {
    font-size: 22px;
    margin-bottom: var(--space-4);
  }

  .meta-grid {
    display: grid;
    grid-template-columns: 110px 1fr;
    gap: 6px var(--space-3);
    border: var(--border);
    background: var(--card);
    padding: var(--space-3);
    margin-bottom: var(--space-4);
  }

  .meta-grid > span:nth-child(odd) {
    color: var(--muted);
    text-transform: uppercase;
    letter-spacing: 0.06em;
    font-size: 11px;
    font-weight: 600;
  }

  .detail-body {
    white-space: pre-wrap;
    line-height: 1.6;
    border: var(--border);
    background: var(--card);
    padding: var(--space-4);
    margin-bottom: var(--space-5);
    max-height: 320px;
    overflow-y: auto;
  }

  .section-label {
    margin-bottom: var(--space-2);
    display: block;
  }

  .attachment-body {
    background: var(--cat-data-tint);
    color: var(--cat-data-text);
    font-size: 13px;
    margin-bottom: var(--space-5);
  }

  .picker {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
    gap: var(--space-2);
    margin-bottom: var(--space-5);
  }

  .picker-block {
    display: flex;
    align-items: center;
    gap: var(--space-2);
    border: var(--border);
    border-radius: 0;
    padding: var(--space-3);
    min-height: 56px;
    font-weight: 600;
    font-size: 14px;
    text-align: left;
  }

  .picker-block.active {
    outline: 3px solid var(--ink);
    outline-offset: -3px;
  }

  .picker-block:disabled {
    opacity: 0.6;
  }

  .pick-frontend { background: var(--cat-frontend-tint); color: var(--cat-frontend-text); }
  .pick-backend { background: var(--cat-backend-tint); color: var(--cat-backend-text); }
  .pick-data { background: var(--cat-data-tint); color: var(--cat-data-text); }
  .pick-network { background: var(--cat-network-tint); color: var(--cat-network-text); }
  .pick-unclassified { background: var(--cat-unclassified-tint); color: var(--cat-unclassified-text); }

  .status-actions {
    display: flex;
    flex-wrap: wrap;
    gap: var(--space-2);
  }

  .status-btn {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    border: var(--border);
    background: var(--card);
    border-radius: 0;
    min-height: 48px;
    padding: 0 var(--space-3);
    font-family: var(--font-mono);
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    color: var(--ink);
  }

  .status-btn.active {
    background: var(--ink);
    color: var(--paper);
  }

  .status-btn:disabled {
    opacity: 0.6;
  }

  .wedge {
    width: 0;
    height: 0;
    border-left: 7px solid transparent;
    border-right: 7px solid transparent;
    border-bottom: 12px solid var(--signal);
  }

  .square-mark {
    width: 12px;
    height: 12px;
    background: var(--ink);
  }

  @media (max-width: 900px) {
    .summary-band {
      grid-template-columns: 1fr 1fr;
    }

    .dist {
      grid-column: 1 / -1;
    }
  }
</style>
