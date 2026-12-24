<script>
  import { onDestroy } from 'svelte';

  import Banner from '#lib/components/Banner.svelte';
  import Button from '#lib/components/Button.svelte';
  import CategoryChip from '#lib/components/CategoryChip.svelte';
  import CategoryIcon from '#lib/components/CategoryIcon.svelte';
  import EmptyState from '#lib/components/EmptyState.svelte';
  import FilterChip from '#lib/components/FilterChip.svelte';
  import KanbanBoard from '#lib/components/KanbanBoard.svelte';
  import ListView from '#lib/components/ListView.svelte';
  import Modal from '#lib/components/Modal.svelte';
  import PhotoAvatar from '#lib/components/PhotoAvatar.svelte';
  import SegmentedControl from '#lib/components/SegmentedControl.svelte';
  import Skeleton from '#lib/components/Skeleton.svelte';
  import StatusManager from '#lib/components/StatusManager.svelte';
  import { initialsOf } from '#lib/initials.js';
  import { DEFAULT_STATUSES, statusLabel, statusTone } from '#lib/statuses.js';
  import { buildColumns, effectiveKeyFor, groupKeyFor, metaFor, taxonomy } from '#lib/taxonomy.js';
  import { api } from '#lib/api.js';
  import { session } from '#lib/store.js';
  import { formatDateTime, formatPercent } from '#lib/tr.js';

  let items = $state([]);
  let summary = $state(null);
  let loading = $state(true);
  let error = $state('');
  let view = $state((() => {
    try {
      return JSON.parse(localStorage.getItem('applications.viewprefs') ?? '{}').view ?? 'kanban';
    } catch {
      return 'kanban';
    }
  })());

  const PREFS_KEY = 'applications.viewprefs';
  const LAST_SEEN_KEY = 'applications.lastSeen';
  const savedPrefs = (() => {
    try {
      return JSON.parse(localStorage.getItem(PREFS_KEY) ?? '{}');
    } catch {
      return {};
    }
  })();

  let searchDraft = $state(savedPrefs.search ?? '');
  let search = $state(savedPrefs.search ?? '');
  let statusFilter = $state(savedPrefs.statusFilter ?? '');
  let categoryFilter = $state(savedPrefs.categoryFilter ?? '');
  let ordering = $state(savedPrefs.ordering ?? '');
  let dateFrom = $state(savedPrefs.dateFrom ?? '');
  let dateTo = $state(savedPrefs.dateTo ?? '');
  let refreshing = $state(false);
  let filtering = $state(false);
  let bulkCategory = $state('');
  let bulkStatus = $state('');
  let resultCount = $state(0);
  let statuses = $state(DEFAULT_STATUSES);
  let statusManagerOpen = $state(false);

  const hasActiveFilters = $derived(
    !!(search || statusFilter || categoryFilter || dateFrom || dateTo),
  );
  const categoryFilterLabel = $derived(
    categoryFilter ? metaFor($taxonomy, categoryFilter).short : '',
  );

  let selectedIds = $state([]);
  let actionMessage = $state('');
  let moveToast = $state(null);
  let learnedIds = $state(new Set());
  let moveToastTimer = null;

  function showMoveToast(toast) {
    moveToast = toast;
    clearTimeout(moveToastTimer);
    moveToastTimer = setTimeout(() => (moveToast = null), 6500);
  }

  onDestroy(() => {
    clearTimeout(loadTimer);
    clearTimeout(moveToastTimer);
  });
  let bulkBusy = $state(false);
  let exportBusy = $state(false);
  let syncBusy = $state(false);
  let learningResetBusy = $state(false);

  async function syncNow() {
    syncBusy = true;
    error = '';
    try {
      const res = await api.imap.sync();
      actionMessage = `Senkron tamamlandı: ${res.saved} yeni başvuru eklendi (${res.fetched} posta çekildi, ${res.duplicates} mükerrer atlandı, ${res.failed} hatalı).`;
      await load(currentParams());
    } catch (err) {
      error = err.message || 'Senkron başarısız.';
    } finally {
      syncBusy = false;
    }
  }
  let newIds = $state(new Set());

  $effect(() => {
    try {
      localStorage.setItem(
        PREFS_KEY,
        JSON.stringify({ search, statusFilter, categoryFilter, view, ordering, dateFrom, dateTo }),
      );
    } catch {
      // depolama kapalı/dolu olabilir; tercih yazımı sayfayı bozmamalı
    }
  });

  function isNew(item) {
    return !!item?.id && newIds.has(item.id);
  }

  const columnDefs = $derived(buildColumns($taxonomy));
  const filteredGroupKey = $derived(
    categoryFilter
      ? categoryFilter === 'unclassified'
        ? 'unclassified'
        : metaFor($taxonomy, categoryFilter).groupKey
      : '',
  );
  let columns = $state({});

  let selected = $state(null);
  let detail = $state(null);
  let detailHistory = $state([]);
  let detailNotes = $state([]);
  let noteText = $state('');
  let deleteConfirm = $state(false);
  let detailLoading = $state(false);
  let actionBusy = $state(false);
  let modalError = $state('');
  let detailSeq = 0;
  let analytics = $state(null);
  let analyticsBusy = $state(false);

  async function loadAnalytics() {
    analyticsBusy = true;
    try {
      analytics = await api.applications.analytics();
    } catch (err) {
      error = err.message || 'Analitik yüklenemedi.';
    } finally {
      analyticsBusy = false;
    }
  }

  $effect(() => {
    if (view === 'analitik') loadAnalytics();
  });

  let loadTimer = null;
  let loadSeq = 0;
  let initializedNewIds = false;

  function currentParams() {
    return {
      search: search.trim(),
      status: statusFilter,
      category: categoryFilter,
      ordering,
      date_from: dateFrom,
      date_to: dateTo,
    };
  }

  function groupColumns(list) {
    const grouped = Object.fromEntries(columnDefs.map((c) => [c.groupKey, []]));
    for (const item of list) {
      const key = groupKeyFor($taxonomy, item);
      (grouped[key] ?? (grouped[key] = [])).push(item);
    }
    return grouped;
  }

  async function load(params = currentParams()) {
    const seq = ++loadSeq;
    error = '';
    if (params.date_from && params.date_to && params.date_from > params.date_to) {
      filtering = false;
      error = 'Başlangıç tarihi bitiş tarihinden sonra olamaz.';
      return;
    }
    if (!items.length) loading = true;
    else refreshing = true;
    try {
      const [listData, summaryData, statusData] = await Promise.all([
        api.applications.listAll(params),
        api.applications.summary(),
        api.statuses.list().catch(() => null),
      ]);
      if (seq !== loadSeq) return;
      items = listData;
      summary = summaryData;
      if (Array.isArray(statusData) && statusData.length) {
        statuses = statusData;
        if (statusFilter && !statusData.some((item) => item.key === statusFilter)) {
          statusFilter = '';
        }
      }
      resultCount = listData.length;
      columns = groupColumns(listData);
      selectedIds = selectedIds.filter((id) => listData.some((i) => i.id === id));

      if (!initializedNewIds) {
        initializedNewIds = true;
        try {
          const lastSeenRaw = localStorage.getItem(LAST_SEEN_KEY);
          if (lastSeenRaw) {
            const lastSeen = Number(lastSeenRaw);
            newIds = new Set(
              listData
                .filter((i) => i.created_at && new Date(i.created_at).getTime() > lastSeen)
                .map((i) => i.id),
            );
          } else {
            newIds = new Set();
          }
          localStorage.setItem(LAST_SEEN_KEY, String(Date.now()));
        } catch {
          newIds = new Set();
        }
      }
    } catch (err) {
      if (seq !== loadSeq) return;
      error = err.message || 'Başvurular yüklenemedi.';
    } finally {
      if (seq === loadSeq) {
        loading = false;
        refreshing = false;
        filtering = false;
      }
    }
  }

  function scheduleLoad() {
    filtering = true;
    clearTimeout(loadTimer);
    loadTimer = setTimeout(() => load(currentParams()), 140);
  }

  // Arama yazarken kısa debounce; diğer filtreler anında bu effect üzerinden yenilenir.
  $effect(() => {
    const value = searchDraft.trim();
    if (value === search) return;
    const timer = setTimeout(() => {
      search = value;
    }, 280);
    return () => clearTimeout(timer);
  });

  $effect(() => {
    // Bağımlılıkları açıkça oku: filtre değişince istek yenilenir.
    const params = currentParams();
    clearTimeout(loadTimer);
    if (params.date_from && params.date_to && params.date_from > params.date_to) {
      error = 'Başlangıç tarihi bitiş tarihinden sonra olamaz.';
      filtering = false;
      return;
    }
    error = '';
    scheduleLoad();
    return () => clearTimeout(loadTimer);
  });

  $effect(() => {
    // Taksonomi (profil) sonradan yüklendiğinde Kanban sütunlarını eşle.
    const profile = $taxonomy.profile;
    const categoryCount = $taxonomy.categories?.length ?? 0;
    if (items.length) columns = groupColumns(items);
  });

  function applySearch(event) {
    event.preventDefault();
    const value = searchDraft.trim();
    if (value === search) load(currentParams());
    else search = value;
  }

  function clearFilters() {
    searchDraft = '';
    search = '';
    statusFilter = '';
    categoryFilter = '';
    dateFrom = '';
    dateTo = '';
  }

  function columnShort(columnKey) {
    if (columnKey === 'unclassified') return 'Sınıflandırılmamış';
    return columnDefs.find((c) => c.groupKey === columnKey)?.short ?? columnKey;
  }

  async function moveItemTo(itemId, manualValue, targetColumn, { undo = false } = {}) {
    const item = items.find((i) => i.id === itemId);
    if (!item) return;
    const previousManual = item.manual_category ?? '';
    const previousColumn = groupKeyFor($taxonomy, item);
    if (!undo && previousColumn === targetColumn && previousManual === manualValue) return;
    const targetLabel = columnShort(targetColumn);
    try {
      await api.applications.patch(itemId, { manual_category: manualValue });
      item.manual_category = manualValue;
      columns = groupColumns(items);
      if ($taxonomy.profile === 'custom') {
        const learned =
          !!manualValue && manualValue !== 'unclassified' && manualValue !== item.predicted_category;
        if (learned) learnedIds = new Set([...learnedIds, itemId]);
        else learnedIds = new Set([...learnedIds].filter((id) => id !== itemId));
      }
      summary = await api.applications.summary();

      let text;
      if (undo) {
        text = `Taşıma geri alındı · kart "${targetLabel}" şeridine döndü.`;
      } else if ($taxonomy.profile === 'custom') {
        const learned =
          !!manualValue && manualValue !== 'unclassified' && manualValue !== item.predicted_category;
        text = learned
          ? `Kart "${targetLabel}" şeridine taşındı · model bu karttan öğrendi.`
          : `Kart "${targetLabel}" şeridine döndü · öğrenme örneği kaldırıldı.`;
      } else {
        text = `Kart "${targetLabel}" şeridine taşındı · yalnızca bu kartın kategorisi değişti (model eğitilmedi).`;
      }
      showMoveToast({
        text,
        undo: undo ? null : { itemId, previousManual, previousColumn },
      });
    } catch (err) {
      error = `Kart taşınamadı: ${err.message}`;
      await load(currentParams());
    }
  }

  async function handleMove(itemId, columnKey) {
    const item = items.find((i) => i.id === itemId);
    if (!item) return;
    if (groupKeyFor($taxonomy, item) === columnKey) return; // aynı kolon: PATCH yok
    const meta = columnDefs.find((c) => c.groupKey === columnKey);
    if (!meta) return;
    const manualValue = columnKey === 'unclassified' ? 'unclassified' : meta.code;
    await moveItemTo(itemId, manualValue, columnKey);
  }

  async function undoMove() {
    const pending = moveToast?.undo;
    if (!pending) return;
    moveToast = null;
    clearTimeout(moveToastTimer);
    await moveItemTo(pending.itemId, pending.previousManual, pending.previousColumn, {
      undo: true,
    });
  }

  async function resetLearning() {
    if (learningResetBusy) return;
    if (
      !window.confirm(
        'Tüm öğrenme örnekleri silinsin mi? Şeritler, durumlar ve giriş ayarları değişmez.',
      )
    )
      return;
    learningResetBusy = true;
    error = '';
    try {
      const res = await api.workspace.resetLearning();
      learnedIds = new Set();
      summary = await api.applications.summary();
      actionMessage = `${res.cleared ?? 0} öğrenme örneği sıfırlandı.`;
    } catch (err) {
      error = err.message || 'Öğrenme örnekleri sıfırlanamadı.';
    } finally {
      learningResetBusy = false;
    }
  }

  async function handleStatusesChanged(list) {
    statuses = list;
    if (statusFilter && !list.some((item) => item.key === statusFilter)) {
      statusFilter = '';
    }
    await load(currentParams());
  }

  function closeModal() {
    detailSeq += 1;
    selected = null;
    detail = null;
    detailHistory = [];
    detailNotes = [];
    detailLoading = false;
    modalError = '';
    deleteConfirm = false;
  }

  async function openDetail(item) {
    const seq = ++detailSeq;
    selected = item;
    detail = null;
    detailHistory = [];
    detailNotes = [];
    noteText = '';
    deleteConfirm = false;
    modalError = '';
    detailLoading = true;
    try {
      const [detailData, historyData, notesData] = await Promise.all([
        api.applications.get(item.id),
        api.applications.history(item.id).catch(() => ({ results: [] })),
        api.applications.notes(item.id).catch(() => ({ results: [] })),
      ]);
      if (seq !== detailSeq) return;
      detail = detailData;
      detailHistory = historyData.results ?? historyData;
      detailNotes = notesData.results ?? notesData;
    } catch (err) {
      if (seq !== detailSeq) return;
      error = err.message || 'Detay açılamadı.';
      selected = null;
    } finally {
      if (seq === detailSeq) detailLoading = false;
    }
  }

  async function refreshDetailExtras() {
    if (!detail) return;
    const seq = detailSeq;
    const detailId = detail.id;
    const [historyData, notesData] = await Promise.all([
      api.applications.history(detailId).catch(() => ({ results: detailHistory })),
      api.applications.notes(detailId).catch(() => ({ results: detailNotes })),
    ]);
    if (seq !== detailSeq) return;
    detailHistory = historyData.results ?? historyData;
    detailNotes = notesData.results ?? notesData;
  }

  async function addNote() {
    const text = noteText.trim();
    if (!text || !detail) return;
    const seq = detailSeq;
    modalError = '';
    actionBusy = true;
    try {
      await api.applications.addNote(detail.id, text);
      if (seq !== detailSeq) return;
      noteText = '';
      await refreshDetailExtras();
    } catch (err) {
      if (seq !== detailSeq) return;
      modalError = err.message || 'Not eklenemedi.';
    } finally {
      actionBusy = false;
    }
  }

  async function openAttachment(attachment) {
    const seq = detailSeq;
    modalError = '';
    try {
      const url = await api.applications.attachmentUrl(detail.id, attachment.id);
      window.open(url, '_blank');
      setTimeout(() => URL.revokeObjectURL(url), 60000);
    } catch (err) {
      if (seq !== detailSeq) return;
      modalError = err.message || 'CV dosyası açılamadı.';
    }
  }

  async function deleteSelected() {
    if (!detail) return;
    const seq = detailSeq;
    modalError = '';
    actionBusy = true;
    try {
      await api.applications.delete(detail.id);
      if (seq !== detailSeq) return;
      closeModal();
      await load(currentParams());
    } catch (err) {
      if (seq !== detailSeq) return;
      modalError = err.message || 'Başvuru silinemedi.';
    } finally {
      actionBusy = false;
    }
  }

  async function applyBulk(payload) {
    if (!selectedIds.length) return;
    bulkBusy = true;
    try {
      const res = await api.applications.bulk({ ids: [...selectedIds], ...payload });
      error = '';
      selectedIds = [];
      bulkCategory = '';
      bulkStatus = '';
      await load(currentParams());
      actionMessage = `${res.updated} kayıt güncellendi${res.skipped ? `, ${res.skipped} atlandı` : ''}.`;
    } catch (err) {
      error = err.message || 'Toplu işlem başarısız.';
    } finally {
      bulkBusy = false;
    }
  }

  async function exportCsv() {
    exportBusy = true;
    try {
      const blob = await api.applications.exportCsv({
        search,
        status: statusFilter,
        category: categoryFilter,
        ordering,
        date_from: dateFrom,
        date_to: dateTo,
      });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'basvurular.csv';
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 1500);
      error = '';
    } catch (err) {
      error = err.message || 'CSV indirilemedi.';
    } finally {
      exportBusy = false;
    }
  }

  async function patchSelected(payload) {
    if (!detail) return;
    const seq = detailSeq;
    modalError = '';
    actionBusy = true;
    try {
      // PATCH cevabı yalnızca değiştirilen alanları içerir; tam detayı yeniden çek.
      await api.applications.patch(detail.id, payload);
      const updated = await api.applications.get(detail.id);
      if (seq !== detailSeq) return;
      detail = updated;
      await load(currentParams());
      await refreshDetailExtras();
    } catch (err) {
      if (seq !== detailSeq) return;
      modalError = err.message || 'Güncelleme başarısız.';
    } finally {
      actionBusy = false;
    }
  }

  function categoryLabel(code) {
    if (!code) return '-';
    if (code === 'unclassified') return 'Sınıflandırılmamış';
    const meta = metaFor($taxonomy, code);
    return meta.unknown ? code : meta.short;
  }

</script>

<svelte:head>
  <title>Başvurular — TASNİF</title>
</svelte:head>


<div class="page-head">
  <h1 class="display page-title">Başvurular</h1>
  <SegmentedControl
    bind:value={view}
    options={[
      { value: 'kanban', label: 'Kanban' },
      { value: 'liste', label: 'Liste' },
      { value: 'analitik', label: 'Analitik' },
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
      <span class="stat-num display" class:stat-alert={summary.unclassified > 0}>{summary.unclassified}</span>
      <span class="mono-label">sınıflandırılmamış</span>
    </div>
    <div class="stat stat-status">
      <span class="mono-label">Durum dağılımı</span>
      <span class="stat-meta mono-meta">
        {Object.entries(summary.by_status ?? {})
          .map(([key, count]) => `${statusLabel(statuses, key)} ${count}`)
          .join(' · ') || '—'}
      </span>
    </div>
    <div class="stat stat-info">
      <span class="mono-label">Son senkron</span>
      <span class="stat-meta mono-meta">{summary.last_sync_at ? formatDateTime(summary.last_sync_at) : 'Henüz senkron yok'}</span>
    </div>
  </section>
{/if}

<form class="toolbar" onsubmit={applySearch} role="search">
  <div class="toolbar-row toolbar-primary">
    <label class="search-box">
      <span class="mono-label">Arama</span>
      <input
        type="search"
        placeholder="Konu, gönderen veya e-posta ara…"
        bind:value={searchDraft}
        aria-label="Başvurularda ara"
      />
    </label>
    <label class="select-box">
      <span class="mono-label">Durum</span>
      <select bind:value={statusFilter} aria-label="Duruma göre filtrele">
        <option value="">Tümü</option>
        {#each statuses as status (status.key)}
          <option value={status.key}>{status.label}</option>
        {/each}
      </select>
    </label>
    <label class="select-box">
      <span class="mono-label">Kategori</span>
      <select bind:value={categoryFilter} aria-label="Kategoriye göre filtrele">
        <option value="">Tümü</option>
        <option value="unclassified">Sınıflandırılmamış</option>
        {#each columnDefs.filter((c) => c.groupKey !== 'unclassified') as col}
          <option value={col.code}>{col.short}</option>
        {/each}
      </select>
    </label>
    <Button type="submit" variant="ink">Ara</Button>
  </div>
  <div class="toolbar-row toolbar-secondary">
    <label class="select-box">
      <span class="mono-label">Başlangıç</span>
      <input type="date" bind:value={dateFrom} aria-label="Başlangıç tarihi" />
    </label>
    <label class="select-box">
      <span class="mono-label">Bitiş</span>
      <input type="date" bind:value={dateTo} aria-label="Bitiş tarihi" />
    </label>
    <label class="select-box">
      <span class="mono-label">Sırala</span>
      <select bind:value={ordering} aria-label="Sıralama">
        <option value="">Tarih (yeni→eski)</option>
        <option value="sent_at">Tarih (eski→yeni)</option>
        <option value="-confidence_score">Güven (yüksek→düşük)</option>
        <option value="confidence_score">Güven (düşük→yüksek)</option>
      </select>
    </label>
    <span class="result-count mono-meta" aria-live="polite">
      {filtering || refreshing ? 'Yükleniyor…' : `${resultCount} sonuç`}
    </span>
    <div class="toolbar-actions">
      <Button type="button" variant="outline" onclick={() => (statusManagerOpen = true)}>
        Durumları düzenle
      </Button>
      {#if $session.user?.role_code === 'admin'}
        <Button type="button" variant="outline" loading={exportBusy} onclick={exportCsv}>CSV indir</Button>
      {/if}
      <Button type="button" variant="outline" eye loading={syncBusy} onclick={syncNow}>Senkronize et</Button>
    </div>
  </div>
</form>

{#if actionMessage}
  <Banner kind="success" title="Tamam">{actionMessage}</Banner>
{/if}

{#if selectedIds.length}
  <div class="bulk-bar" role="region" aria-label="Toplu işlemler">
    <span class="mono-label bulk-count">{selectedIds.length} seçili</span>
    <label class="bulk-cat">
      <span class="mono-label">Durum</span>
      <select bind:value={bulkStatus} aria-label="Toplu durum">
        <option value="">Seç…</option>
        {#each statuses as status (status.key)}
          <option value={status.key}>{status.label}</option>
        {/each}
      </select>
    </label>
    <Button
      type="button"
      variant="ink"
      loading={bulkBusy}
      disabled={!bulkStatus}
      onclick={() => applyBulk({ status: bulkStatus })}
    >
      Durum uygula
    </Button>
    <label class="bulk-cat">
      <span class="mono-label">Kategori</span>
      <select bind:value={bulkCategory} aria-label="Toplu kategori">
        <option value="">Seç…</option>
        <option value="unclassified">Sınıflandırılmamış</option>
        {#each columnDefs.filter((c) => c.groupKey !== 'unclassified') as col}
          <option value={col.code}>{col.short}</option>
        {/each}
      </select>
    </label>
    <Button
      type="button"
      variant="primary"
      loading={bulkBusy}
      disabled={!bulkCategory}
      onclick={() => applyBulk({ manual_category: bulkCategory })}
    >
      Uygula
    </Button>
    <Button type="button" variant="ghost" onclick={() => (selectedIds = [])}>Temizle</Button>
  </div>
{/if}

{#if hasActiveFilters}
  <div class="active-filters">
    <span class="mono-label">Aktif filtreler</span>
    {#if search}
      <FilterChip
        label={`arama: ${search}`}
        onremove={() => {
          search = '';
          searchDraft = '';
        }}
      />
    {/if}
    {#if statusFilter}
      <FilterChip
        label={`durum: ${statusLabel(statuses, statusFilter)}`}
        onremove={() => (statusFilter = '')}
      />
    {/if}
    {#if categoryFilter}
      <FilterChip
        label={`kategori: ${categoryFilterLabel}`}
        onremove={() => (categoryFilter = '')}
      />
    {/if}
    {#if dateFrom || dateTo}
      <FilterChip
        label={`tarih: ${dateFrom || '…'} → ${dateTo || '…'}`}
        onremove={() => {
          dateFrom = '';
          dateTo = '';
        }}
      />
    {/if}
    <button type="button" class="clear-filters" onclick={clearFilters}>Tümünü temizle</button>
  </div>
{/if}

{#if error}
  <Banner kind="error" title="Hata">{error}</Banner>
{/if}

<div class="content">
  {#if view === 'analitik'}
    <section class="analytics" aria-label="Canlı analitik">
      {#if analyticsBusy}
        <Skeleton rows={3} />
      {:else if analytics}
        <div class="kpi-grid">
          <div class="kpi"><span class="kpi-num display">{analytics.summary.total_count}</span><span class="mono-label">Toplam E-posta</span></div>
          <div class="kpi"><span class="kpi-num display">{formatPercent(analytics.summary.avg_confidence)}</span><span class="mono-label">Ort. Güven</span></div>
          <div class="kpi"><span class="kpi-num display">{formatPercent(analytics.agreement.agreement_rate)}</span><span class="mono-label">Model-İnsan Uyumu</span></div>
          <div class="kpi"><span class="kpi-num display">{analytics.summary.avg_latency_ms ?? '-'}<small> ms</small></span><span class="mono-label">Ort. Hız</span></div>
        </div>

        <div class="analytics-cols">
          <div class="analytics-panel">
            <h3 class="mono-label panel-title">Kategori dağılımı</h3>
            {#each analytics.category_distribution as row (row.code)}
              <div class="dist-row">
                <span class="dist-label mono-meta">{row.label}</span>
                <span class="dist-bar">
                  <span class="dist-fill" style="width: {Math.round(row.share * 100)}%; background: var(--cat-{row.color_key}-solid, var(--ink))"></span>
                </span>
                <span class="mono-meta dist-count">{row.count} · {formatPercent(row.share)}</span>
              </div>
            {/each}
          </div>

          <div class="analytics-panel">
            <h3 class="mono-label panel-title">Adapter kırılımı</h3>
            <table class="an-table">
              <thead><tr><th>Adapter</th><th>Karar</th><th>Pay</th><th>Ort. güven</th></tr></thead>
              <tbody>
                {#each analytics.adapter_breakdown as row}
                  <tr>
                    <td>{row.adapter}</td>
                    <td>{row.count}</td>
                    <td>{formatPercent(row.share)}</td>
                    <td>{formatPercent(row.avg_confidence)}</td>
                  </tr>
                {/each}
              </tbody>
            </table>
            <h3 class="mono-label panel-title">Kaynak kırılımı</h3>
            <div class="chip-row">
              {#each analytics.source_breakdown as row}
                <span class="source-chip mono-meta">{row.source}: {row.count}</span>
              {/each}
            </div>
          </div>

          <div class="analytics-panel learning-panel">
            <h3 class="mono-label panel-title">Sürükle, Öğrensin</h3>
            <p class="learning-big display">{analytics.learning.learned_examples_count}</p>
            <p class="mono-label">öğrenilen örnek</p>
            <p class="mono-meta">{analytics.learning.feedback_predicted_count} kart geri bildirimle sınıflandırıldı.</p>
            {#each analytics.learning.by_category as row (row.code)}
              <div class="learning-row mono-meta">
                <span>{row.label}</span><span>{row.count}</span>
              </div>
            {:else}
              <p class="mono-meta muted-text">
                {analytics.profile === 'custom'
                  ? "Henüz örnek yok: Kanban'da bir kartı doğru şeride sürükle."
                  : 'Öğrenme yalnızca Atölye (özel) profilinde sayılır.'}
              </p>
            {/each}
          </div>
        </div>
      {/if}
    </section>
  {:else if loading}
    <Skeleton rows={4} />
  {:else if items.length === 0}
    <EmptyState
      title={hasActiveFilters ? 'Eşleşen kayıt yok' : 'Henüz başvuru yok'}
      hint={hasActiveFilters
        ? 'Seçili filtrelere uyan bir kayıt bulunamadı. Filtreleri temizleyip yeniden dene.'
        : 'IMAP senkronu henüz çalışmadı ya da kutu boş. IMAP ayarlarından bağlantıyı kontrol et.'}
    >
      {#if hasActiveFilters}
        <Button variant="outline" onclick={clearFilters}>Filtreleri temizle</Button>
      {:else}
        <Button variant="outline" onclick={() => (window.location.href = '/imap')}>IMAP ayarlarına git</Button>
      {/if}
    </EmptyState>
  {:else if view === 'kanban'}
    {#if $taxonomy.profile === 'custom' && !categoryFilter}
      <div class="learn-strip" aria-live="polite">
        <span class="learn-dot" class:pulse={(summary?.feedback_examples ?? 0) > 0}></span>
        <span class="mono-label learn-strip-text">
          {(summary?.feedback_examples ?? 0) > 0
            ? `ÖĞRENME AKTİF // ${summary.feedback_examples} ÖRNEK`
            : 'KART SÜRÜKLE → MODELİ EĞİT (0 ÖRNEK)'}
        </span>
        <Button
          type="button"
          variant="outline"
          loading={learningResetBusy}
          disabled={!(summary?.feedback_examples ?? 0) || learningResetBusy}
          onclick={resetLearning}
        >
          Öğrenmeyi sıfırla
        </Button>
      </div>
      <p class="learning-note mono-meta">
        Öğrenme, elle düzelttiğin kartlardan alınan etiketli örneklerdir; model benzer yeni
        kartlarda bu örnekleri kullanır. Yanlış taşımayı düzeltirsen örnek güncellenir veya
        kaldırılır; kalıcı yanlış örnek birikmez.
      </p>
    {/if}
    {#if categoryFilter}
      <p class="filter-note mono-meta">
        Kategori filtresi açık: yalnızca “{categoryFilterLabel}” şeridi gösteriliyor.
        Kart taşımak için filtreyi temizle veya kart detayını kullan.
      </p>
    {/if}
    <KanbanBoard
      bind:columns
      onlyGroupKey={filteredGroupKey}
      onmove={handleMove}
      onopen={openDetail}
      isNewFn={isNew}
      {learnedIds}
    />
    {#if moveToast}
      <div class="learn-toast" role="status">
        <span>{moveToast.text}</span>
        {#if moveToast.undo}
          <button type="button" class="toast-action" onclick={undoMove}>Geri al</button>
        {/if}
      </div>
    {/if}
    <details class="drag-help">
      <summary>Sürükleme ve öğrenme nasıl çalışır?</summary>
      <div class="help-grid">
        <section class="help-item">
          <h4>Kart taşımak ne yapar?</h4>
          <p>
            Kartı başka şeride bırakmak o kartın kategorisini manuel olarak değiştirir ve
            başvuru geçmişine yazar. Kartı açıp “Şu kategoriye taşı” bölümünü de kullanabilirsin.
          </p>
        </section>
        <section class="help-item">
          <h4>Öğrenme nedir, neden önemli?</h4>
          <p>
            Özel Atölye profilinde her düzeltme etiketli bir örnek olur; model benzer yeni
            kartları daha doğru sınıflandırmayı öğrenir. İK ve Öğrenci profillerinde taşıma
            yalnızca kartı düzenler, model eğitilmez.
          </p>
        </section>
        <section class="help-item">
          <h4>Yanlış taşırsam yanlış mı öğrenir?</h4>
          <p>
            Kalıcı yanlış örnek birikmez: her kart için tek örnek tutulur. Kartı doğru şeride
            taşıyınca örnek son etiketine güncellenir; tahmin edilen şeridine veya
            “Sınıflandırılmamış”a dönersen örnek kaldırılır. Bildirimdeki “Geri al” da bunu yapar.
          </p>
        </section>
        <section class="help-item">
          <h4>Sıfırlamalı mıyım?</h4>
          <p>
            Genelde gerekmez; yanlış taşımayı düzeltmek yeterlidir. Tüm öğrenilen örnekleri
            baştan temizlemek istersen “Öğrenmeyi sıfırla” düğmesi yalnızca örnekleri siler;
            şeritler, durumlar ve giriş ayarları korunur.
          </p>
        </section>
        <section class="help-item help-mobile">
          <h4>Telefonda kullanım</h4>
          <p>
            Şeritlerdeki diğer kartları görmek için kartın üzerinde yana doğru kaydır. Kart
            taşımak için kısa süre basılı tutup sürükle; böylece kaydırma sırasında yanlışlıkla
            kart taşınmaz.
          </p>
        </section>
      </div>
    </details>
  {:else}
    <ListView {items} statuses={statuses} onopen={openDetail} bind:selectedIds {isNew} />
  {/if}
</div>

<Modal open={!!selected} title="Başvuru detayı" onclose={closeModal}>
  {#if modalError}
    <Banner kind="error" title="Hata">{modalError}</Banner>
  {/if}
  {#if detailLoading}
    <Skeleton rows={3} />
  {:else if detail}
    <div class="detail-head">
      <PhotoAvatar
        applicationId={detail.id}
        attachmentId={detail.photo_attachment_id}
        senderAvatarUrl={detail.sender_avatar_url}
        initials={initialsOf(detail)}
        tone={`var(--cat-${effectiveKeyFor($taxonomy, detail)}-solid)`}
        large
      />
      <h3 class="detail-subject headline">{detail.subject || '(konusuz)'}</h3>
    </div>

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
      <span class="status-value" data-tone={statusTone(statuses, detail.status)}>
        <span class="status-mark" aria-hidden="true"></span>
        {statusLabel(statuses, detail.status)}
      </span>
      <span>Kaynak</span>
      <span>
        {detail.source === 'imap'
          ? 'E-posta (IMAP)'
          : detail.source === 'test'
            ? 'Test başvurusu'
            : 'Manuel / API'}
      </span>
      {#if detail.prediction_reason?.length}
        <span>Gerekçe</span>
        <span class="reason-chips">
          {#each detail.prediction_reason as reason}
            <span class="reason-chip">{reason}</span>
          {/each}
        </span>
      {/if}
      {#if detail.extracted_data?.phone}
        <span>Telefon</span>
        <span><a href={`tel:${detail.extracted_data.phone}`}>{detail.extracted_data.phone}</a></span>
      {/if}
      {#if detail.extracted_data?.skills?.length}
        <span>Beceriler</span>
        <span class="reason-chips">
          {#each detail.extracted_data.skills as skill}
            <span class="reason-chip">{skill}</span>
          {/each}
        </span>
      {/if}
      {#if detail.extracted_data?.experience_years}
        <span>Deneyim</span>
        <span>{detail.extracted_data.experience_years} yıl</span>
      {/if}
    </div>

    <h4 class="mono-label section-label">Karar Röntgeni</h4>
    {#if detail.decision_trace}
      <div class="xray">
        <div class="xray-meta mono-meta">
          <span>ADAPTER <strong>{detail.decision_trace.adapter}</strong></span>
          <span>SÜRE <strong>{detail.decision_trace.latency_ms} ms</strong></span>
          <span>DİL <strong>{detail.decision_trace.language}</strong></span>
        </div>
        <div class="xray-bars">
          {#each detail.decision_trace.top_matches as match, index (match.code)}
            <div class="xray-row">
              <span class="xray-rank mono">{index + 1}</span>
              <span class="xray-name">{match.label}</span>
              <span class="xray-bar">
                <span
                  class="xray-fill"
                  style="width: {Math.max(2, Math.round((match.score ?? 0) * 100))}%; background: var(--cat-{metaFor($taxonomy, match.code).key}-solid, var(--ink))"
                ></span>
              </span>
              <span class="xray-score mono-meta">{formatPercent(match.score)}</span>
            </div>
          {/each}
        </div>
        <div class="xray-signals mono-meta">
          {#if detail.decision_trace.signals?.rule_hits?.length}
            <span>Kural: {detail.decision_trace.signals.rule_hits.join(', ')}</span>
          {/if}
          <span>Model: {formatPercent(detail.decision_trace.signals?.ml_score)}</span>
          {#if detail.decision_trace.signals?.feedback_used}
            <span class="feedback-flag">
              DÜZELTMENDEN ÖĞRENİLDİ ({detail.decision_trace.signals.learned_examples} örnek)
            </span>
          {/if}
        </div>
      </div>
    {:else}
      <div class="xray xray-fallback">
        <p class="mono-meta">
          Karar izi yok (eski kayıt) · güven {formatPercent(detail.confidence_score)}
        </p>
        {#if detail.prediction_reason?.length}
          <div class="reason-chips">
            {#each detail.prediction_reason as reason}
              <span class="reason-chip">{reason}</span>
            {/each}
          </div>
        {/if}
      </div>
    {/if}

    {#if detail.category_feedback_count > 0}
      <Banner kind="success" title="Geri bildiriminden öğrenildi">
        Bu kategori {detail.category_feedback_count} düzeltme örneğiyle güçlendi (Sürükle, Öğrensin).
      </Banner>
    {/if}

    {#if detail.has_duplicate}
      <Banner kind="warning" title="Mükerrer olabilir">
        Aynı gönderen adresinden başka başvuru(lar) var. Detay için arama kutusunu kullanın.
      </Banner>
    {/if}

    <div class="detail-body">
      {(detail.clean_text || detail.body_text || '').trim() || 'Gövde metni yok.'}
    </div>

    {#if detail.attachment_text}
      <h4 class="mono-label section-label">CV metni (PDF ekinden çıkarıldı)</h4>
      <div class="detail-body attachment-body">{detail.attachment_text}</div>
    {:else if detail.attachment_count > 0}
      <h4 class="mono-label section-label">Ek(ler)</h4>
      <Banner kind="warning" title="Metin çıkarılamadı">
        Ek dosyada okunabilir metin bulunamadı (taranmış PDF olabilir). Orijinal dosyayı indirme butonundan inceleyin.
      </Banner>
    {/if}

    {#if detail.attachments?.length}
      <h4 class="mono-label section-label">Ek dosyalar</h4>
      <div class="attachment-list">
        {#each detail.attachments as attachment}
          <div class="attachment-row">
            <span class="attachment-name mono-meta">{attachment.filename}</span>
            <span class="mono-meta attachment-size">
              {Math.max(1, Math.round(attachment.size / 1024))} KB
            </span>
            <Button type="button" variant="outline" onclick={() => openAttachment(attachment)}>
              CV'yi aç / indir
            </Button>
          </div>
        {/each}
      </div>
    {/if}

    <h4 class="mono-label section-label">Şu kategoriye taşı</h4>
    <div class="picker">
      {#each columnDefs as col (col.groupKey)}
        <button
          type="button"
          class="picker-block pick-{col.key}"
          data-cat={col.key}
          class:active={effectiveKeyFor($taxonomy, detail) === col.key}
          disabled={actionBusy || effectiveKeyFor($taxonomy, detail) === col.key}
          onclick={() =>
            patchSelected({
              manual_category: col.groupKey === 'unclassified' ? 'unclassified' : col.code,
            })}
        >
          <CategoryIcon icon={col.icon} size={18} />
          <span>{col.groupKey === 'unclassified' ? 'Sınıflandırılmamış' : col.short}</span>
        </button>
      {/each}
    </div>

    <h4 class="mono-label section-label">Durum</h4>
    <div class="status-actions">
      {#each statuses as status (status.key)}
        <button
          type="button"
          class="status-btn"
          data-tone={status.tone}
          class:active={detail.status === status.key}
          disabled={actionBusy || detail.status === status.key}
          onclick={() => patchSelected({ status: status.key })}
        >
          <span class="status-mark" aria-hidden="true"></span>
          {status.label}
        </button>
      {/each}
    </div>

    <h4 class="mono-label section-label section-gap">Notlar</h4>
    <div class="notes-list">
      {#each detailNotes as note (note.id)}
        <div class="note-row">
          <p class="note-text">{note.text}</p>
          <p class="mono-meta note-meta">{note.author_email ?? 'sistem'} · {formatDateTime(note.created_at)}</p>
        </div>
      {:else}
        <p class="mono-meta notes-empty">Henüz not yok.</p>
      {/each}
    </div>
    <form
      class="note-form"
      onsubmit={(e) => {
        e.preventDefault();
        addNote();
      }}
    >
      <input
        type="text"
        placeholder="Not ekle…"
        bind:value={noteText}
        aria-label="Yeni not"
      />
      <Button type="submit" variant="ink" loading={actionBusy}>Ekle</Button>
    </form>

    <h4 class="mono-label section-label section-gap">Geçmiş</h4>
    <div class="history-list">
      {#each detailHistory as entry (entry.id)}
        <div class="history-row mono-meta">
          <span class="history-kind">{entry.kind === 'auto' ? 'OTOMATİK' : entry.kind === 'manual' ? 'MANUEL' : 'DURUM'}</span>
          <span>
            {#if entry.kind === 'status'}
              {statusLabel(statuses, entry.old_status)} → {statusLabel(statuses, entry.new_status)}
            {:else}
              {categoryLabel(entry.old_category)} → {categoryLabel(entry.new_category)}
            {/if}
          </span>
          <span class="history-meta">{formatDateTime(entry.created_at)}{entry.actor_email ? ` · ${entry.actor_email}` : ' · sistem'}</span>
        </div>
      {:else}
        <p class="mono-meta notes-empty">Geçmiş kaydı yok.</p>
      {/each}
    </div>

    <div class="danger-zone">
      {#if deleteConfirm}
        <p class="mono-label danger-text">Bu başvuru ve CV dosyası kalıcı silinecek. Emin misiniz?</p>
        <div class="danger-actions">
          <Button type="button" variant="primary" loading={actionBusy} onclick={deleteSelected}>
            Evet, sil
          </Button>
          <Button type="button" variant="outline" onclick={() => (deleteConfirm = false)}>
            Vazgeç
          </Button>
        </div>
      {:else}
        <Button type="button" variant="ghost" onclick={() => (deleteConfirm = true)}>
          Başvuruyu sil
        </Button>
      {/if}
    </div>
  {/if}
</Modal>

<Modal open={statusManagerOpen} title="Başvuru durumlarını düzenle" onclose={() => (statusManagerOpen = false)}>
  {#if statusManagerOpen}
    <StatusManager {statuses} onchanged={handleStatusesChanged} />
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
  .fill-mobile { background: var(--cat-mobile-solid); }
  .fill-devops { background: var(--cat-devops-solid); }
  .fill-qa { background: var(--cat-qa-solid); }
  .fill-uiux { background: var(--cat-uiux-solid); }
  .fill-exam { background: var(--cat-exam-solid); }
  .fill-assignment { background: var(--cat-assignment-solid); }
  .fill-career { background: var(--cat-career-solid); }
  .fill-club { background: var(--cat-club-solid); }
  .fill-admin { background: var(--cat-admin-solid); }
  .fill-noise { background: var(--cat-noise-solid); }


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

  .learn-strip {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: var(--space-2);
    border: var(--border);
    background: var(--brass);
    color: var(--ink);
    padding: var(--space-2) var(--space-3);
    align-self: flex-start;
    max-width: 100%;
    box-shadow: 4px 4px 0 var(--ink);
  }

  .learn-strip-text {
    flex: 1 1 auto;
    min-width: 0;
  }

  .learning-note {
    color: var(--muted);
    margin: 0;
    line-height: 1.45;
  }

  .learn-dot {
    width: 10px;
    height: 10px;
    background: var(--ink);
    display: inline-block;
  }

  .learn-dot.pulse {
    animation: learn-pulse 1.4s ease-in-out infinite;
  }

  @keyframes learn-pulse {
    0%, 100% { transform: scale(1); opacity: 1; }
    50% { transform: scale(1.6); opacity: 0.5; }
  }

  .learn-toast {
    position: fixed;
    left: var(--space-4);
    bottom: var(--space-4);
    z-index: 80;
    display: flex;
    align-items: center;
    gap: 12px;
    background: var(--signal);
    color: #ffffff;
    border: var(--border);
    box-shadow: 6px 6px 0 var(--ink);
    font-family: var(--font-mono);
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 0.05em;
    padding: var(--space-3) var(--space-4);
    animation: rise 0.25s ease-out;
  }

  .analytics {
    display: flex;
    flex-direction: column;
    gap: var(--space-4);
  }

  .kpi-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
    gap: var(--space-3);
  }

  .kpi {
    border: var(--border);
    background: var(--card);
    padding: var(--space-3);
    display: flex;
    flex-direction: column;
    gap: 4px;
  }

  .kpi-num {
    font-size: 30px;
    line-height: 1;
  }

  .kpi-num small {
    font-size: 14px;
  }

  .analytics-cols {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
    gap: var(--space-3);
    align-items: start;
  }

  .analytics-panel {
    border: var(--border);
    background: var(--card);
    padding: var(--space-3);
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
    min-width: 0;
  }

  .panel-title {
    color: var(--muted);
    margin: 0;
  }

  .an-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 12px;
  }

  .an-table th {
    background: var(--ink);
    color: var(--paper);
    font-family: var(--font-mono);
    font-size: 10px;
    text-align: left;
    padding: 4px 6px;
  }

  .an-table td {
    border-bottom: 1px solid var(--hairline);
    padding: 4px 6px;
    font-family: var(--font-mono);
    overflow-wrap: anywhere;
  }

  .chip-row {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }

  .source-chip {
    border: 2px solid var(--ink);
    background: var(--paper);
    padding: 0 6px;
    font-weight: 600;
  }

  .learning-big {
    font-size: 44px;
    line-height: 1;
    margin: 0;
  }

  .learning-row {
    display: flex;
    justify-content: space-between;
    border-bottom: 1px solid var(--hairline);
    padding: 2px 0;
  }

  .muted-text {
    color: var(--muted);
  }

  .xray {
    border: var(--border);
    background: var(--card);
    padding: var(--space-3);
    margin-bottom: var(--space-5);
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
  }

  .xray-fallback {
    border-style: dashed;
  }

  .xray-meta {
    display: flex;
    flex-wrap: wrap;
    gap: var(--space-4);
    color: var(--muted);
  }

  .xray-meta strong {
    color: var(--ink);
  }

  .xray-bars {
    display: flex;
    flex-direction: column;
    gap: 4px;
  }

  .xray-row {
    display: grid;
    grid-template-columns: 16px minmax(0, 1.1fr) minmax(0, 2fr) 44px;
    align-items: center;
    gap: var(--space-2);
  }

  .xray-rank {
    color: var(--muted);
    font-weight: 600;
  }

  .xray-name {
    font-size: 12px;
    font-weight: 600;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .xray-bar {
    display: block;
    height: 12px;
    border: 2px solid var(--ink);
    background: var(--paper);
  }

  .xray-fill {
    display: block;
    height: 100%;
  }

  .xray-score {
    text-align: right;
  }

  .xray-signals {
    display: flex;
    flex-wrap: wrap;
    gap: var(--space-3);
    color: var(--muted);
    border-top: 1px solid var(--hairline);
    padding-top: var(--space-2);
  }

  .feedback-flag {
    color: var(--ink);
    background: var(--brass);
    border: 2px solid var(--ink);
    padding: 0 6px;
    font-weight: 600;
  }

  .drag-hint {
    color: var(--muted);
    margin: 0;
  }

  .filter-note {
    color: var(--muted);
    margin: 0;
    line-height: 1.45;
  }

  .drag-help {
    border: 1px solid var(--hairline);
    background: var(--card);
    padding: 10px 12px;
  }

  .drag-help summary {
    cursor: pointer;
    font-family: var(--font-mono);
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.03em;
    color: var(--ink);
  }

  .help-grid {
    margin-top: 10px;
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
    gap: 10px;
  }

  .help-item {
    border-left: 3px solid var(--hairline);
    padding-left: 10px;
    color: var(--muted);
    font-size: 12.5px;
    line-height: 1.5;
  }

  .help-item h4 {
    margin: 0 0 3px;
    color: var(--ink);
    font-family: var(--font-mono);
    font-size: 10.5px;
    font-weight: 600;
    letter-spacing: 0.04em;
    text-transform: uppercase;
  }

  .help-item p {
    margin: 0;
  }

  .toast-action {
    border: 1px solid currentColor;
    background: transparent;
    color: inherit;
    font-family: var(--font-mono);
    font-size: 11px;
    font-weight: 600;
    padding: 5px 9px;
    min-height: 32px;
    cursor: pointer;
  }

  .toast-action:hover {
    background: color-mix(in srgb, currentColor 12%, transparent);
  }

  .detail-subject {
    font-size: 22px;
    margin-bottom: var(--space-4);
    overflow-wrap: anywhere;
    min-width: 0;
  }

  .detail-head {
    display: flex;
    align-items: center;
    gap: var(--space-3);
    margin-bottom: var(--space-4);
  }

  .detail-head .detail-subject {
    margin-bottom: 0;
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

  .meta-grid > span {
    min-width: 0;
    overflow-wrap: anywhere;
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
    overflow-wrap: anywhere;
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

  .picker-block {
    transition:
      background-color 0.14s ease,
      transform 0.14s cubic-bezier(0.22, 1, 0.36, 1),
      box-shadow 0.14s cubic-bezier(0.22, 1, 0.36, 1);
  }

  .picker-block:hover:not(:disabled) {
    transform: translate(-2px, -2px);
    box-shadow: 4px 4px 0 var(--hard-shadow);
  }

  .picker-block:active:not(:disabled) {
    transform: translate(1px, 1px);
    box-shadow: 1px 1px 0 var(--hard-shadow);
  }

  .picker-block:disabled {
    opacity: 0.6;
    cursor: not-allowed;
  }

  .pick-frontend { background: var(--cat-frontend-tint); color: var(--cat-frontend-text); }
  .pick-backend { background: var(--cat-backend-tint); color: var(--cat-backend-text); }
  .pick-data { background: var(--cat-data-tint); color: var(--cat-data-text); }
  .pick-network { background: var(--cat-network-tint); color: var(--cat-network-text); }
  .pick-unclassified { background: var(--cat-unclassified-tint); color: var(--cat-unclassified-text); }
  .pick-mobile { background: var(--cat-mobile-tint); color: var(--cat-mobile-text); }
  .pick-devops { background: var(--cat-devops-tint); color: var(--cat-devops-text); }
  .pick-qa { background: var(--cat-qa-tint); color: var(--cat-qa-text); }
  .pick-uiux { background: var(--cat-uiux-tint); color: var(--cat-uiux-text); }
  .pick-exam { background: var(--cat-exam-tint); color: var(--cat-exam-text); }
  .pick-assignment { background: var(--cat-assignment-tint); color: var(--cat-assignment-text); }
  .pick-career { background: var(--cat-career-tint); color: var(--cat-career-text); }
  .pick-club { background: var(--cat-club-tint); color: var(--cat-club-text); }
  .pick-admin { background: var(--cat-admin-tint); color: var(--cat-admin-text); }
  .pick-noise { background: var(--cat-noise-tint); color: var(--cat-noise-text); }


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
    transition:
      transform 0.14s var(--ease-out-expo),
      box-shadow 0.14s var(--ease-out-expo),
      background-color 0.14s ease,
      border-color 0.14s ease;
  }

  .status-btn:hover:not(:disabled) {
    transform: translate(-2px, -2px);
    box-shadow: 4px 4px 0 var(--hard-shadow);
    border-color: var(--ink);
  }

  .status-btn:active:not(:disabled) {
    transform: translate(1px, 1px);
    box-shadow: 1px 1px 0 var(--hard-shadow);
  }

  .status-btn .status-mark {
    width: 4px;
    height: 14px;
    background: var(--status-color-solid, var(--ink));
  }

  .status-btn.active {
    background: var(--ink);
    color: var(--paper);
  }

  .status-value {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    color: var(--status-color-text, var(--ink));
    font-weight: 600;
  }

  .status-value .status-mark {
    width: 8px;
    height: 8px;
    background: var(--status-color-solid, var(--ink));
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

  .status-summary {
    grid-column: 1 / -1;
    color: var(--muted);
    margin: 0;
    display: flex;
    flex-wrap: wrap;
    gap: var(--space-2);
    align-items: center;
  }

  .status-chip {
    border: 2px solid var(--ink);
    background: var(--card);
    padding: 2px var(--space-2);
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.04em;
  }

  .bulk-bar {
    display: flex;
    align-items: flex-end;
    gap: var(--space-3);
    flex-wrap: wrap;
    border: var(--border);
    background: var(--ink);
    color: var(--paper);
    padding: var(--space-3);
    margin-bottom: var(--space-3);
  }

  .bulk-bar .bulk-count {
    color: var(--paper);
    align-self: center;
  }

  .bulk-cat {
    display: flex;
    flex-direction: column;
    gap: 4px;
  }

  .bulk-cat select {
    border: 2px solid var(--paper);
    background: var(--card);
    color: var(--ink);
    min-height: 48px;
    padding: 0 var(--space-2);
    border-radius: 0;
  }

  .reason-chips {
    display: inline-flex;
    flex-wrap: wrap;
    gap: 6px;
  }

  .reason-chip {
    border: 2px solid var(--ink);
    background: var(--paper);
    padding: 1px var(--space-2);
    font-size: 11px;
    font-weight: 600;
  }

  .attachment-list {
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
    margin-bottom: var(--space-5);
  }

  .attachment-row {
    display: flex;
    align-items: center;
    gap: var(--space-3);
    border: var(--border);
    background: var(--card);
    padding: var(--space-2) var(--space-3);
    flex-wrap: wrap;
  }

  .attachment-name {
    font-weight: 600;
    flex: 1;
    min-width: 160px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .attachment-size {
    color: var(--muted);
  }

  .section-gap {
    margin-top: var(--space-5);
  }

  .notes-list,
  .history-list {
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
    margin-bottom: var(--space-3);
  }

  .note-row {
    border: var(--border);
    background: var(--card);
    padding: var(--space-3);
  }

  .note-text {
    margin: 0 0 4px;
  }

  .note-meta,
  .notes-empty {
    color: var(--muted);
    margin: 0;
  }

  .note-form {
    display: flex;
    gap: var(--space-2);
  }

  .note-form input {
    flex: 1;
    min-width: 0;
    border: var(--border);
    background: var(--card);
    border-radius: 0;
    min-height: 48px;
    padding: 0 var(--space-3);
    font-size: 15px;
    color: var(--ink);
  }

  .history-row {
    display: grid;
    grid-template-columns: 90px 1fr;
    gap: 4px var(--space-3);
    border: var(--border);
    background: var(--card);
    padding: var(--space-2) var(--space-3);
  }

  .history-kind {
    font-weight: 600;
    color: var(--signal-text);
  }

  .history-meta {
    grid-column: 2;
    color: var(--muted);
  }

  .danger-zone {
    margin-top: var(--space-6);
    border-top: 2px solid var(--error-text);
    padding-top: var(--space-3);
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
    align-items: flex-start;
  }

  .danger-text {
    color: var(--error-text);
  }

  .danger-actions {
    display: flex;
    gap: var(--space-2);
    flex-wrap: wrap;
  }

  @media (max-width: 900px) {
    .summary-band {
      grid-template-columns: 1fr 1fr;
    }

    .dist {
      grid-column: 1 / -1;
    }
  }

  /* ---- sade arayüz katmanı: odak, hiyerarşi, mobil ---- */
  .page-head {
    align-items: center;
    margin-bottom: 16px;
  }
  .page-title {
    font-size: clamp(26px, 3vw, 34px);
    line-height: 1;
  }
  .summary-band {
    display: flex;
    align-items: stretch;
    flex-wrap: wrap;
    border: 1px solid var(--hairline);
    background: var(--card);
    padding: 0;
    gap: 0;
    margin-bottom: 12px;
  }
  .stat {
    padding: 11px 18px;
    border-right: 1px solid var(--hairline);
    min-width: 140px;
    gap: 2px;
  }
  .stat-num {
    font-size: 30px;
    line-height: 1;
  }
  .stat-alert {
    color: var(--signal-text);
  }
  .stat-status {
    flex: 1 1 220px;
    min-width: 0;
  }
  .stat-info {
    margin-left: auto;
    border-right: 0;
    border-left: 1px solid var(--hairline);
    align-items: flex-end;
    justify-content: center;
  }
  .stat-meta {
    color: var(--ink);
    font-size: 12px;
  }

  .toolbar {
    display: flex;
    flex-direction: column;
    align-items: stretch;
    gap: 10px;
    margin-bottom: 10px;
    padding: 12px 14px;
    border: 1px solid var(--hairline);
    background: var(--card);
  }
  .toolbar-row {
    display: flex;
    align-items: flex-end;
    gap: 10px;
    flex-wrap: wrap;
  }
  .toolbar-secondary {
    padding-top: 10px;
    border-top: 1px solid var(--hairline);
  }
  .toolbar .mono-label {
    color: var(--muted);
    font-size: 10px;
    letter-spacing: 0.055em;
  }
  .search-box,
  .select-box {
    display: flex;
    flex-direction: column;
    gap: 4px;
  }
  .search-box {
    flex: 1 1 260px;
  }
  .search-box input,
  .select-box select,
  .select-box input {
    border: 1px solid var(--hairline);
    background: var(--paper);
    border-radius: 0;
    min-height: 42px;
    padding: 0 10px;
    font-size: 14px;
    color: var(--ink);
  }
  .search-box input:focus,
  .select-box select:focus,
  .select-box input:focus {
    outline: 2px solid var(--signal);
    outline-offset: 1px;
    border-color: var(--ink);
  }
  .toolbar-actions {
    display: flex;
    gap: 8px;
    margin-left: auto;
    flex-wrap: wrap;
  }
  .result-count {
    color: var(--muted);
    align-self: center;
    font-size: 11px;
    margin-left: 2px;
  }
  .active-filters {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
    margin-bottom: 12px;
  }
  .active-filters > .mono-label {
    color: var(--muted);
    font-size: 10px;
  }
  .clear-filters {
    border: 0;
    background: transparent;
    padding: 6px 4px;
    font-family: var(--font-mono);
    font-size: 10.5px;
    font-weight: 600;
    letter-spacing: 0.025em;
    color: var(--muted);
    text-decoration: underline;
    text-underline-offset: 3px;
    cursor: pointer;
  }
  .clear-filters:hover {
    color: var(--ink);
  }
  .content {
    gap: 10px;
  }
  .learn-strip {
    border: 1px solid var(--hairline);
    background: var(--card);
    color: var(--muted);
    padding: 8px 10px;
    box-shadow: none;
    font-size: 11px;
    align-self: stretch;
  }
  .learn-dot {
    width: 6px;
    height: 6px;
    background: var(--signal);
  }
  .learn-toast {
    background: var(--ink);
    color: var(--paper);
    border: 1px solid var(--ink);
    box-shadow: none;
    font-size: 11px;
    padding: 10px 14px;
    bottom: 16px;
    left: 16px;
  }
  .kpi,
  .analytics-panel,
  .xray {
    border: 1px solid var(--hairline);
    background: var(--card);
  }
  .kpi-num {
    font-size: 26px;
  }
  .an-table th {
    background: var(--paper);
    color: var(--ink);
    border-bottom: 1px solid var(--ink);
    font-size: 10px;
    letter-spacing: 0.04em;
    padding: 6px;
  }
  .an-table td {
    border-bottom: 1px solid var(--hairline);
    padding: 5px 6px;
    font-size: 11.5px;
  }
  .xray-fill {
    display: block;
    height: 100%;
    background: var(--ink);
  }
  .xray-bar {
    height: 8px;
    border: 1px solid var(--hairline);
  }
  .feedback-flag {
    background: var(--paper);
    border: 1px solid var(--hairline);
    color: var(--ink);
    padding: 1px 6px;
  }
  .drag-hint {
    font-size: 11px;
  }
  .meta-grid {
    grid-template-columns: 104px 1fr;
    gap: 6px 12px;
    border: 1px solid var(--hairline);
    background: var(--card);
    padding: 12px;
    font-size: 12px;
  }
  .meta-grid > span {
    min-width: 0;
    overflow-wrap: anywhere;
  }

  .meta-grid > span:nth-child(odd) {
    color: var(--muted);
    font-size: 10px;
    letter-spacing: 0.05em;
  }
  .detail-head {
    align-items: flex-start;
    gap: 12px;
    margin-bottom: 14px;
  }
  .detail-subject {
    font-size: 20px;
    margin-bottom: 0;
  }
  .detail-body {
    border: 1px solid var(--hairline);
    background: var(--card);
    padding: 12px;
    font-size: 14px;
    margin-bottom: 18px;
    max-height: 280px;
  }
  .attachment-body {
    background: var(--paper);
    color: var(--ink);
    font-size: 13px;
  }
  .section-label {
    color: var(--muted);
    font-size: 10px;
    margin-bottom: 6px;
  }
  .picker {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(138px, 1fr));
    gap: 8px;
    margin-bottom: 18px;
  }
  .picker-block {
    border: 1px solid var(--hairline);
    padding: 9px 11px;
    min-height: 46px;
    font-size: 12.5px;
    font-weight: 600;
  }
  .picker-block:hover {
    transform: translate(-2px, -2px);
    box-shadow: 4px 4px 0 var(--hard-shadow);
    border-color: var(--cat-color-solid, var(--ink));
    background: var(--cat-color-tint, var(--paper));
    color: var(--cat-color-text, var(--ink));
  }
  .picker-block.active {
    outline: 2px solid var(--cat-color-solid, var(--ink));
    outline-offset: -2px;
    border-color: var(--cat-color-solid, var(--ink));
    background: var(--cat-color-tint, var(--paper));
    color: var(--cat-color-text, var(--ink));
  }
  .picker-block:disabled {
    cursor: not-allowed;
  }
  .status-actions {
    gap: 8px;
    margin-bottom: 18px;
  }
  .status-btn {
    border: 1px solid var(--hairline);
    background: var(--card);
    min-height: 44px;
    padding: 0 12px;
    font-size: 11px;
    color: var(--ink);
  }
  .status-btn:hover {
    transform: translate(-2px, -2px);
    box-shadow: 4px 4px 0 var(--hard-shadow);
    border-color: var(--ink);
  }
  .status-btn:active:not(:disabled) {
    transform: translate(1px, 1px);
    box-shadow: 1px 1px 0 var(--hard-shadow);
  }
  .status-btn.active {
    background: var(--ink);
    color: var(--paper);
    border-color: var(--ink);
  }
  .wedge,
  .square-mark {
    display: none;
  }
  .reason-chip {
    border: 1px solid var(--hairline);
    background: var(--paper);
    padding: 1px 6px;
    font-size: 10.5px;
    font-weight: 500;
  }
  .attachment-row,
  .note-row,
  .history-row {
    border: 1px solid var(--hairline);
    background: var(--card);
    padding: 9px 11px;
  }
  .note-form input {
    border: 1px solid var(--ink);
    background: var(--card);
    min-height: 44px;
    padding: 0 12px;
    font-size: 14px;
  }
  .history-row {
    grid-template-columns: 78px 1fr;
    font-size: 11.5px;
  }
  .history-kind {
    color: var(--muted);
  }
  .danger-zone {
    margin-top: 24px;
    border-top: 1px solid var(--hairline);
    padding-top: 12px;
  }
  .danger-text {
    color: var(--error-text);
  }
  .bulk-bar {
    background: var(--ink);
    border: 1px solid var(--ink);
    padding: 10px 12px;
    gap: 10px;
    margin-bottom: 10px;
  }
  .bulk-cat select {
    min-height: 42px;
    border: 1px solid var(--paper);
    font-size: 13px;
  }

  @media (max-width: 760px) {
    .learn-strip :global(.btn) {
      width: 100%;
    }
    .help-grid {
      grid-template-columns: 1fr;
    }
    .page-head {
      flex-direction: column;
      align-items: flex-start;
      gap: 10px;
    }
    .summary-band {
      flex-wrap: wrap;
    }
    .stat {
      flex: 1 1 50%;
      min-width: 0;
      padding: 10px 14px;
      border-bottom: 1px solid var(--hairline);
    }
    .stat:nth-child(2) {
      border-right: 0;
    }
    .stat-status {
      flex: 1 1 100%;
      border-right: 0;
      border-bottom: 1px solid var(--hairline);
    }
    .stat-info {
      flex: 1 1 100%;
      margin-left: 0;
      border-left: 0;
      border-bottom: 0;
      align-items: flex-start;
      padding: 9px 14px;
    }
    .stat-num {
      font-size: 25px;
    }
    .toolbar {
      padding: 10px;
    }
    .toolbar-row {
      gap: 8px;
    }
    .toolbar-primary .search-box {
      flex-basis: 100%;
    }
    .toolbar-primary .select-box,
    .toolbar-secondary .select-box {
      flex: 1 1 132px;
      min-width: 0;
    }
    .toolbar-primary .select-box select,
    .toolbar-secondary .select-box select,
    .toolbar-secondary .select-box input {
      width: 100%;
    }
    .toolbar-actions {
      width: 100%;
      margin-left: 0;
    }
    .result-count {
      align-self: flex-start;
    }
    .meta-grid {
      grid-template-columns: 1fr;
      gap: 2px;
    }
    .meta-grid > span {
    min-width: 0;
    overflow-wrap: anywhere;
  }

  .meta-grid > span:nth-child(odd) {
      margin-top: 8px;
    }
    .meta-grid > span:nth-child(odd):first-child {
      margin-top: 0;
    }
    .note-form {
      flex-direction: column;
    }
    .history-row {
      grid-template-columns: 1fr;
    }
    .history-meta {
      grid-column: 1;
    }
    .bulk-bar {
      align-items: stretch;
    }
    .bulk-bar .bulk-count {
      flex-basis: 100%;
    }
    .bulk-cat {
      flex: 1 1 140px;
    }
  }
</style>
