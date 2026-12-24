<script>
  import Banner from './Banner.svelte';
  import Button from './Button.svelte';
  import { api } from '../api.js';
  import { STATUS_TONES } from '../statuses.js';

  let { statuses = [], onchanged = async () => {} } = $props();

  let rows = $state([]);
  let newLabel = $state('');
  let newTone = $state('neutral');
  let busyId = $state(null);
  let adding = $state(false);
  let error = $state('');
  let message = $state('');

  $effect(() => {
    rows = statuses.map((item) => ({
      id: item.id,
      key: item.key,
      label: item.label,
      tone: item.tone || 'neutral',
      position: item.position,
    }));
  });

  async function refresh(notice) {
    const list = await api.statuses.list();
    await onchanged(list);
    if (notice) message = notice;
  }

  async function addStatus(event) {
    event.preventDefault();
    const label = newLabel.trim();
    if (!label || adding) return;
    adding = true;
    error = '';
    message = '';
    try {
      await api.statuses.create({ label, tone: newTone });
      newLabel = '';
      newTone = 'neutral';
      await refresh('Yeni durum eklendi.');
    } catch (err) {
      error = err.message || 'Durum eklenemedi.';
    } finally {
      adding = false;
    }
  }

  async function saveRow(row) {
    const label = row.label.trim();
    if (!label || busyId) return;
    busyId = row.id;
    error = '';
    message = '';
    try {
      await api.statuses.update(row.id, { label, tone: row.tone });
      await refresh('Durum güncellendi.');
    } catch (err) {
      error = err.message || 'Durum güncellenemedi.';
    } finally {
      busyId = null;
    }
  }

  async function removeRow(row) {
    if (busyId) return;
    if (
      !window.confirm(
        `"${row.label}" durumu silinsin mi? Bu durumdaki kartlar kalan ilk duruma taşınır.`,
      )
    )
      return;
    busyId = row.id;
    error = '';
    message = '';
    try {
      await api.statuses.remove(row.id);
      await refresh('Durum silindi; ilgili kartlar yeni duruma taşındı.');
    } catch (err) {
      error = err.message || 'Durum silinemedi.';
    } finally {
      busyId = null;
    }
  }
</script>

<div class="status-manager">
  <p class="manager-note mono-meta">
    Durumlar şirket genelinde geçerlidir. Yeni durum ekleyebilir, adını ve tonunu değiştirebilir
    veya kaldırabilirsin. Silinen durumdaki kartlar kalan ilk duruma taşınır.
  </p>

  {#if error}<Banner kind="error" title="Hata">{error}</Banner>{/if}
  {#if message}<Banner kind="success" title="Tamam">{message}</Banner>{/if}

  <div class="status-list" aria-label="Mevcut durumlar">
    {#each rows as row (row.id)}
      <form
        class="status-row"
        data-tone={row.tone}
        onsubmit={(event) => {
          event.preventDefault();
          saveRow(row);
        }}
      >
        <span class="tone-dot" aria-hidden="true"></span>
        <input
          type="text"
          bind:value={row.label}
          maxlength="60"
          aria-label={`${row.label || row.key} durum adı`}
          placeholder="Durum adı"
        />
        <select bind:value={row.tone} aria-label={`${row.label || row.key} tonu`}>
          {#each STATUS_TONES as tone}
            <option value={tone.key}>{tone.label}</option>
          {/each}
        </select>
        <div class="row-actions">
          <Button type="submit" variant="outline" loading={busyId === row.id}>Kaydet</Button>
          <Button
            type="button"
            variant="ghost"
            disabled={statuses.length <= 1 || busyId === row.id}
            onclick={() => removeRow(row)}
          >
            Sil
          </Button>
        </div>
      </form>
    {/each}
  </div>

  <form class="add-form" onsubmit={addStatus}>
    <label class="field">
      <span class="mono-label">Yeni durum adı</span>
      <input type="text" bind:value={newLabel} maxlength="60" placeholder="Örn. Teklif verildi" />
    </label>
    <label class="field tone-field">
      <span class="mono-label">Ton</span>
      <select bind:value={newTone}>
        {#each STATUS_TONES as tone}
          <option value={tone.key}>{tone.label}</option>
        {/each}
      </select>
    </label>
    <Button type="submit" variant="ink" loading={adding} disabled={!newLabel.trim()}>
      + Durum ekle
    </Button>
  </form>
</div>

<style>
  .status-manager {
    display: flex;
    flex-direction: column;
    gap: var(--space-3);
  }

  .manager-note {
    color: var(--muted);
    margin: 0;
    line-height: 1.5;
  }

  .status-list {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }

  .status-row {
    display: grid;
    grid-template-columns: 12px minmax(0, 1fr) 120px auto;
    align-items: center;
    gap: 8px;
    border: 1px solid var(--hairline);
    border-left: 5px solid var(--status-color-solid, var(--ink));
    background: var(--card);
    padding: 8px;
  }

  .tone-dot {
    width: 10px;
    height: 10px;
    background: var(--status-color-solid, var(--ink));
    border: 1px solid var(--ink);
  }

  input,
  select {
    min-height: 44px;
    border: 1px solid var(--hairline);
    background: var(--paper);
    color: var(--ink);
    border-radius: 0;
    padding: 0 10px;
    min-width: 0;
    width: 100%;
  }

  input:focus,
  select:focus {
    outline: 2px solid var(--signal);
    outline-offset: 1px;
    border-color: var(--ink);
  }

  .row-actions {
    display: flex;
    gap: 6px;
    flex-wrap: wrap;
  }

  .add-form {
    display: grid;
    grid-template-columns: minmax(0, 1fr) 140px auto;
    align-items: end;
    gap: 8px;
    border-top: 1px solid var(--hairline);
    padding-top: var(--space-3);
  }

  .field {
    display: flex;
    flex-direction: column;
    gap: 4px;
    min-width: 0;
  }

  @media (max-width: 640px) {
    .status-row {
      grid-template-columns: 12px minmax(0, 1fr);
    }

    .status-row select,
    .status-row .row-actions {
      grid-column: 2;
    }

    .add-form {
      grid-template-columns: 1fr;
    }
  }
</style>
