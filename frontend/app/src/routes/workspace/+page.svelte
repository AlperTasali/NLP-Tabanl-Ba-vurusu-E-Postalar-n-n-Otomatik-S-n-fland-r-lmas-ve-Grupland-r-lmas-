<script>
  import { onMount } from 'svelte';

  import Banner from '#lib/components/Banner.svelte';
  import Button from '#lib/components/Button.svelte';
  import StatusManager from '#lib/components/StatusManager.svelte';
  import TextInput from '#lib/components/TextInput.svelte';
  import { api } from '#lib/api.js';
  import {
    COLOR_FAMILIES,
    colorFamilyKey,
    colorFamilyLabel,
  } from '#lib/categories.js';
  import { loadTaxonomy, taxonomy } from '#lib/taxonomy.js';

  let categories = $state([]);
  let settings = $state({
    allowed_domains: [],
    blocked_patterns: [],
    require_attachment: false,
    confidence_threshold: 0.35,
  });
  let templates = $state([]);
  let statuses = $state([]);
  let loading = $state(true);
  let error = $state('');
  let message = $state('');

  let draft = $state({ label: '', description: '', keywords: '', sender_patterns: '' });
  let colorChoice = $state('frontend');
  let editingOriginalColor = $state('');
  let adding = $state(false);
  let editingId = $state(null);
  let domainsDraft = $state('');
  let blockedDraft = $state('');
  let savingSettings = $state(false);
  let actionBusy = $state(false);
  let templateName = $state('');
  let templateDescription = $state('');
  let savingTemplate = $state(false);

  function toList(value) {
    return String(value ?? '')
      .split(',')
      .map((v) => v.trim())
      .filter(Boolean);
  }

  async function loadAll() {
    loading = true;
    error = '';
    try {
      const [cats, sett, tpl, statusList] = await Promise.all([
        api.workspace.categories(),
        api.workspace.settings(),
        api.workspace.templates(),
        api.statuses.list().catch(() => []),
      ]);
      categories = cats.results ?? cats;
      statuses = Array.isArray(statusList) ? statusList : [];
      settings = sett;
      domainsDraft = (sett.allowed_domains ?? []).join(', ');
      blockedDraft = (sett.blocked_patterns ?? []).join(', ');
      templates = tpl;
    } catch (err) {
      error = err.message || 'Atölye yüklenemedi.';
    } finally {
      loading = false;
    }
  }

  onMount(loadAll);

  async function refreshAfterMutation() {
    await Promise.all([loadAll(), loadTaxonomy()]);
  }

  async function addCategory(event) {
    event.preventDefault();
    if (actionBusy) return;
    actionBusy = true;
    error = '';
    message = '';
    try {
      await api.workspace.createCategory({
        label: draft.label.trim(),
        description: draft.description.trim(),
        color_key: colorChoice,
        keywords: toList(draft.keywords),
        sender_patterns: toList(draft.sender_patterns),
      });
      draft = { label: '', description: '', keywords: '', sender_patterns: '' };
      colorChoice = 'frontend';
      adding = false;
      message = 'Yeni şerit eklendi.';
      await refreshAfterMutation();
    } catch (err) {
      error = err.message || 'Şerit eklenemedi.';
    } finally {
      actionBusy = false;
    }
  }

  function startEdit(category) {
    editingId = category.id;
    editingOriginalColor = category.color_key;
    colorChoice = colorFamilyKey(category.color_key);
    draft = {
      label: category.label,
      description: category.description ?? '',
      keywords: (category.keywords ?? []).join(', '),
      sender_patterns: (category.sender_patterns ?? []).join(', '),
    };
  }

  async function saveEdit(event) {
    event.preventDefault();
    if (actionBusy) return;
    actionBusy = true;
    error = '';
    message = '';
    try {
      const keepOriginal = colorChoice === colorFamilyKey(editingOriginalColor);
      await api.workspace.updateCategory(editingId, {
        label: draft.label.trim(),
        description: draft.description.trim(),
        color_key: keepOriginal ? editingOriginalColor : colorChoice,
        keywords: toList(draft.keywords),
        sender_patterns: toList(draft.sender_patterns),
      });
      editingId = null;
      editingOriginalColor = '';
      colorChoice = 'frontend';
      message = 'Şerit güncellendi.';
      await refreshAfterMutation();
    } catch (err) {
      error = err.message || 'Güncellenemedi.';
    } finally {
      actionBusy = false;
    }
  }

  async function removeCategory(category) {
    if (actionBusy) return;
    if (!window.confirm(`"${category.label}" şeridi silinsin mi? Eski kartlardaki kayıtlar korunur.`))
      return;
    actionBusy = true;
    error = '';
    message = '';
    try {
      await api.workspace.deleteCategory(category.id);
      message = `${category.label} silindi.`;
      await refreshAfterMutation();
    } catch (err) {
      error = err.message || 'Silinemedi.';
    } finally {
      actionBusy = false;
    }
  }

  async function saveSettings(event) {
    event.preventDefault();
    if (savingSettings || actionBusy) return;
    savingSettings = true;
    error = '';
    try {
      settings = await api.workspace.saveSettings({
        allowed_domains: toList(domainsDraft),
        blocked_patterns: toList(blockedDraft),
        require_attachment: settings.require_attachment,
        confidence_threshold: Number(settings.confidence_threshold),
      });
      domainsDraft = (settings.allowed_domains ?? []).join(', ');
      blockedDraft = (settings.blocked_patterns ?? []).join(', ');
      message = 'Filtre ayarları kaydedildi.';
    } catch (err) {
      error = err.message || 'Ayarlar kaydedilemedi.';
    } finally {
      savingSettings = false;
    }
  }

  async function saveCurrentTemplate(event) {
    event.preventDefault();
    const name = templateName.trim();
    if (!name || savingTemplate || actionBusy) return;
    if (!categories.length) {
      error = 'Şablon kaydetmek için önce en az bir şerit tanımlayın.';
      return;
    }
    savingTemplate = true;
    error = '';
    message = '';
    try {
      await api.workspace.createTemplate({
        name,
        description: templateDescription.trim(),
      });
      templateName = '';
      templateDescription = '';
      message = `"${name}" özel şablonu kaydedildi.`;
      await refreshAfterMutation();
    } catch (err) {
      error = err.message || 'Şablon kaydedilemedi.';
    } finally {
      savingTemplate = false;
    }
  }

  async function refreshTemplate(template) {
    if (actionBusy || savingTemplate) return;
    if (
      !window.confirm(
        `"${template.name}" şablonu şu anki şerit, durum ve ayarlarla güncellensin mi?`,
      )
    )
      return;
    actionBusy = true;
    error = '';
    message = '';
    try {
      await api.workspace.updateTemplate(template.id, { refresh: true });
      message = `"${template.name}" şablonu güncellendi.`;
      await refreshAfterMutation();
    } catch (err) {
      error = err.message || 'Şablon güncellenemedi.';
    } finally {
      actionBusy = false;
    }
  }

  async function removeTemplate(template) {
    if (actionBusy || savingTemplate) return;
    if (
      !window.confirm(
        `"${template.name}" özel şablonu silinsin mi? Mevcut çalışma alanın değişmez.`,
      )
    )
      return;
    actionBusy = true;
    error = '';
    message = '';
    try {
      await api.workspace.deleteTemplate(template.id);
      message = `"${template.name}" silindi.`;
      await refreshAfterMutation();
    } catch (err) {
      error = err.message || 'Şablon silinemedi.';
    } finally {
      actionBusy = false;
    }
  }

  async function applyTemplate(key, name) {
    if (actionBusy) return;
    if (
      categories.length &&
      !window.confirm(
        `"${name}" şablonu mevcut şeritleri ve durumları değiştirir. Devam edilsin mi?`,
      )
    )
      return;
    actionBusy = true;
    error = '';
    message = '';
    try {
      await api.workspace.applyTemplate(key);
      message = `"${name}" şablonu uygulandı.`;
      await refreshAfterMutation();
    } catch (err) {
      error = err.message || 'Şablon uygulanamadı.';
    } finally {
      actionBusy = false;
    }
  }
</script>

<svelte:head>
  <title>Atölye — TASNİF</title>
</svelte:head>


<h1 class="display page-title">Atölye</h1>
<p class="page-sub">
  Özel çalışma alanı: kendi şeritlerini, kurallarını ve giriş filtresini tanımla.
  Kanban'da bir kartı düzelttikçe bu profil öğrenir.
</p>

<div class="profile-line">
  <span class="mono-label">Aktif profil</span>
  <span class="profile-badge">{$taxonomy.profile === 'custom' ? 'ÖZEL' : $taxonomy.profile === 'student' ? 'ÖĞRENCİ' : 'İK'}</span>
  <span class="mono-meta profile-note">
    Profil değişikliği Şirket sayfasından yapılır · Özel şeritler yalnızca Özel Atölye'de görünür.
  </span>
  <a class="profile-link mono-label" href="/profile">Şirket profiline git →</a>
</div>

{#if error}<Banner kind="error" title="Hata">{error}</Banner>{/if}
{#if message}<Banner kind="success" title="Tamam">{message}</Banner>{/if}

{#if loading}
  <p class="mono-meta">Yükleniyor…</p>
{:else}
  <section class="section">
    <h2 class="headline section-title">Şablonlar</h2>
    <p class="section-note mono-meta">
      Hazır şablonlardan birini uygula veya kendi düzenini şirketine özel şablon olarak kaydet.
      Şablon değiştirmek mevcut şerit, durum ve giriş ayarlarını değiştirir; kartlar silinmez.
    </p>
    <div class="template-grid">
      {#each templates as template (template.key)}
        <article class="template-card" class:custom-template={template.custom}>
          <div class="template-head">
            <h3 class="template-name">{template.name.replace(' & ', ' ve ')}</h3>
            {#if template.active}
              <span class="template-active mono-label">Aktif</span>
            {/if}
          </div>
          <p class="template-desc">{template.description || 'Özel kaydedilmiş çalışma alanı.'}</p>
          <p class="mono-meta template-cats">{template.categories.join(' · ')}</p>
          {#if template.statuses?.length}
            <p class="mono-meta template-statuses">Durumlar: {template.statuses.join(' · ')}</p>
          {/if}
          <div class="template-actions">
            <Button
              variant="outline"
              disabled={actionBusy || savingTemplate}
              onclick={() => applyTemplate(template.key, template.name.replace(' & ', ' ve '))}
            >
              Uygula
            </Button>
            {#if template.custom}
              <Button
                variant="ghost"
                disabled={actionBusy || savingTemplate}
                onclick={() => refreshTemplate(template)}
              >
                Güncelle
              </Button>
              <Button
                variant="ghost"
                disabled={actionBusy || savingTemplate}
                onclick={() => removeTemplate(template)}
              >
                Sil
              </Button>
            {/if}
          </div>
        </article>
      {/each}
    </div>

    <form class="template-save-form" onsubmit={saveCurrentTemplate}>
      <div class="template-save-copy">
        <h3 class="headline template-save-title">Kendi şablonunu kaydet</h3>
        <p class="mono-meta template-save-hint">
          Şu anki şeritler, durumlar ve giriş ayarları bu şirkete özel şablon olarak saklanır.
          Dilediğin zaman başka şablona geçip bu şablona geri dönebilirsin.
        </p>
      </div>
      <div class="template-save-grid">
        <TextInput
          label="Şablon adı"
          bind:value={templateName}
          placeholder="Örn. Ajans Akışım"
          required
        />
        <TextInput
          label="Açıklama (opsiyonel)"
          bind:value={templateDescription}
          placeholder="Kısa açıklama"
        />
      </div>
      <div class="template-save-actions">
        {#if !categories.length}
          <span class="mono-meta">Kaydetmek için önce en az bir şerit tanımla.</span>
        {/if}
        <Button
          type="submit"
          variant="primary"
          loading={savingTemplate}
          disabled={!templateName.trim() || !categories.length || actionBusy}
        >
          Mevcut alanı şablon kaydet
        </Button>
      </div>
    </form>
  </section>

  <section class="section">
    <div class="section-head">
      <h2 class="headline section-title">Başvuru durumları</h2>
    </div>
    <p class="section-note mono-meta">
      Durumlar aktif profile ve uygulanan şablona göre gelir. Burada adlarını, tonlarını
      değiştirebilir; yeni durum ekleyip kaldırabilirsin.
    </p>
    <StatusManager {statuses} onchanged={async (list) => (statuses = list)} />
  </section>

  <section class="section">
    <div class="section-head">
      <h2 class="headline section-title">Şeritler ve kurallar ({categories.length}/8)</h2>
      <Button
        variant="primary"
        disabled={categories.length >= 8 || actionBusy}
        onclick={() => {
          adding = !adding;
          editingId = null;
          editingOriginalColor = '';
          colorChoice = 'frontend';
        }}
      >
        {adding ? 'Vazgeç' : '+ Yeni şerit'}
      </Button>
    </div>

    {#if adding || editingId}
      <form class="cat-form" onsubmit={editingId ? saveEdit : addCategory}>
        <TextInput label="Şerit adı" bind:value={draft.label} required />
        <TextInput label="Açıklama (model için)" bind:value={draft.description} />
        <fieldset class="color-field">
          <legend class="mono-label">Şerit rengi</legend>
          <div class="color-options">
            {#each COLOR_FAMILIES as option (option.key)}
              <label
                class="color-option"
                class:selected={colorChoice === option.key}
                data-cat={option.key}
              >
                <input
                  type="radio"
                  name="category-color"
                  value={option.key}
                  bind:group={colorChoice}
                />
                <span class="color-swatch" aria-hidden="true"></span>
                <span>{option.label}</span>
              </label>
            {/each}
          </div>
        </fieldset>
        <div class="color-preview" data-cat={colorChoice} aria-live="polite">
          <span class="color-preview-band" aria-hidden="true"></span>
          <span class="color-preview-text">
            <strong>{colorFamilyLabel(colorChoice)}</strong> şerit başlığı önizlemesi
          </span>
        </div>
        <TextInput label="Anahtar kelimeler (virgülle)" bind:value={draft.keywords} />
        <TextInput label="Gönderen kalıpları (virgülle, ör. @spotify.com)" bind:value={draft.sender_patterns} />
        <Button type="submit" variant="primary" loading={actionBusy}>{editingId ? 'Güncelle' : 'Ekle'}</Button>
      </form>
    {/if}

    <div class="cat-grid">
      {#each categories as category (category.id)}
        <article class="cat-card" data-cat={category.color_key}>
          <div class="cat-head">
            <span class="cat-code mono-meta">{category.code}</span>
            <span class="cat-name">{category.label}</span>
            <span class="cat-color mono-meta">{colorFamilyLabel(category.color_key)}</span>
          </div>
          {#if category.description}<p class="cat-desc">{category.description}</p>{/if}
          {#if category.keywords?.length}
            <div class="chip-row">
              {#each category.keywords as keyword}
                <span class="kw-chip">{keyword}</span>
              {/each}
            </div>
          {/if}
          {#if category.sender_patterns?.length}
            <p class="mono-meta">Gönderen: {category.sender_patterns.join(', ')}</p>
          {/if}
          <div class="cat-actions">
            <Button variant="outline" disabled={actionBusy} onclick={() => startEdit(category)}>Düzenle</Button>
            <Button variant="ghost" disabled={actionBusy} onclick={() => removeCategory(category)}>Sil</Button>
          </div>
        </article>
      {:else}
        <p class="mono-meta empty-note">
          Henüz özel şerit yok. Bir şablon uygula veya ilk şeridini ekle.
        </p>
      {/each}
    </div>
  </section>

  <section class="section">
    <h2 class="headline section-title">Giriş kapısı ve eşik</h2>
    <form class="settings-form" onsubmit={saveSettings}>
      <div class="settings-grid">
        <TextInput label="İzin verilen domainler (virgülle; boş = tümü)" bind:value={domainsDraft} />
        <TextInput label="Engellenen kalıplar (virgülle; no-reply, newsletter…)" bind:value={blockedDraft} />
      </div>

      <label class="switch-row">
        <input type="checkbox" bind:checked={settings.require_attachment} />
        <span class="mono-label">Yalnızca eki olan mailleri al</span>
      </label>

      <label class="slider-row">
        <span class="mono-label">Güven eşiği: {Math.round(settings.confidence_threshold * 100)}%</span>
        <input type="range" min="0.2" max="0.8" step="0.05" bind:value={settings.confidence_threshold} />
        <span class="mono-meta">Altında kalan mailler Sınıflandırılmamış olur (0.20 – 0.80).</span>
      </label>

      <div class="form-actions">
        <Button type="submit" variant="ink" loading={savingSettings} disabled={actionBusy}>Ayarları kaydet</Button>
      </div>
    </form>
  </section>
{/if}

<style>
  .page-title {
    font-size: 34px;
    margin-bottom: var(--space-2);
  }

  .page-sub {
    color: var(--muted);
    margin: 0 0 var(--space-4);
    max-width: 680px;
  }

  .profile-line {
    display: flex;
    align-items: center;
    gap: var(--space-3);
    flex-wrap: nowrap;
    border: var(--border);
    background: var(--card);
    padding: var(--space-2) var(--space-3);
    margin-bottom: var(--space-5);
  }

  .profile-note {
    min-width: 0;
  }

  .profile-note {
    color: var(--muted);
  }

  .profile-link {
    margin-left: auto;
    flex: 0 0 auto;
    color: var(--signal-text);
    text-decoration: none;
  }

  @media (max-width: 720px) {
    .profile-line {
      flex-wrap: wrap;
    }
  }

  .profile-link:hover {
    text-decoration: underline;
    text-underline-offset: 4px;
  }

  .profile-badge {
    font-family: var(--font-mono);
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.08em;
    background: var(--ink);
    color: var(--paper);
    padding: 2px 8px;
  }

  .profile-line .mono-meta {
    color: var(--muted);
  }

  .section {
    margin-bottom: var(--space-6);
  }

  .section-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: var(--space-3);
    flex-wrap: wrap;
  }

  .section-title {
    font-size: 22px;
    margin-bottom: var(--space-3);
  }

  .template-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: var(--space-3);
  }

  @media (max-width: 1120px) {
    .template-grid {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }
  }

  @media (max-width: 620px) {
    .template-grid {
      grid-template-columns: 1fr;
    }
  }

  .template-card {
    border: var(--border);
    background: var(--card);
    padding: var(--space-3);
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
    height: 100%;
  }

  .template-head {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 8px;
  }

  .template-active {
    flex: 0 0 auto;
    border: 1px solid var(--ink);
    background: var(--ink);
    color: var(--paper);
    padding: 1px 6px;
    font-size: 9.5px;
    letter-spacing: 0.05em;
  }

  .template-card.custom-template {
    border-left: 4px solid var(--signal);
  }

  .template-actions {
    margin-top: auto;
    display: flex;
    flex-direction: column;
    gap: 6px;
  }

  .template-actions :global(.btn) {
    width: 100%;
  }

  .template-save-form {
    margin-top: var(--space-4);
    border: 1px solid var(--hairline);
    background: var(--card);
    padding: var(--space-4);
    display: flex;
    flex-direction: column;
    gap: var(--space-3);
  }

  .template-save-title {
    margin: 0 0 4px;
    font-size: 17px;
  }

  .template-save-hint {
    margin: 0;
    color: var(--muted);
    line-height: 1.5;
  }

  .template-save-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: var(--space-3);
  }

  .template-save-actions {
    display: flex;
    align-items: center;
    justify-content: flex-end;
    gap: var(--space-3);
    flex-wrap: wrap;
  }

  @media (max-width: 640px) {
    .template-save-grid {
      grid-template-columns: 1fr;
    }

    .template-save-actions {
      align-items: stretch;
      flex-direction: column;
    }

    .template-save-actions :global(.btn) {
      width: 100%;
    }
  }

  .template-name {
    font-size: 17px;
    margin: 0;
  }

  .template-desc {
    margin: 0;
    font-size: 14px;
    color: var(--muted);
  }

  .template-cats,
  .template-statuses {
    color: var(--muted);
    margin: 0;
  }

  .template-statuses {
    margin-bottom: var(--space-2);
  }

  .section-note {
    color: var(--muted);
    margin: -6px 0 12px;
    line-height: 1.5;
  }

  .cat-form {
    border: var(--border);
    background: var(--card);
    padding: var(--space-4);
    margin-bottom: var(--space-4);
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
    max-width: 640px;
  }

  .settings-form {
    border: var(--border);
    background: var(--card);
    padding: var(--space-4);
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
  }

  .settings-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: var(--space-3);
  }

  @media (max-width: 760px) {
    .settings-grid {
      grid-template-columns: 1fr;
    }
  }

  .form-actions {
    display: flex;
    margin-top: var(--space-2);
  }

  .color-field {
    border: 0;
    min-width: 0;
    margin: 0;
    padding: 0;
  }

  .color-field legend {
    padding: 0;
    margin-bottom: 6px;
  }

  .color-options {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(94px, 1fr));
    gap: 6px;
  }

  .color-option {
    position: relative;
    display: inline-flex;
    align-items: center;
    gap: 7px;
    min-height: 44px;
    padding: 0 9px;
    border: 1px solid var(--hairline);
    background: var(--card);
    color: var(--ink);
    font-family: var(--font-mono);
    font-size: 11px;
    font-weight: 600;
    cursor: pointer;
  }

  .color-option input {
    position: absolute;
    width: 1px;
    height: 1px;
    margin: 0;
    opacity: 0;
  }

  .color-option:has(input:focus-visible) {
    outline: 2px solid var(--signal);
    outline-offset: 2px;
  }

  .color-option.selected {
    border-color: var(--cat-color-solid, var(--ink));
    background: var(--cat-color-tint, var(--paper));
    color: var(--cat-color-text, var(--ink));
  }

  .color-swatch {
    width: 14px;
    height: 14px;
    flex: 0 0 auto;
    background: var(--cat-color-solid, var(--muted));
    border: 1px solid var(--ink);
  }

  .color-preview {
    display: flex;
    align-items: center;
    gap: 10px;
    min-height: 44px;
    padding: 0 12px;
    border: 1px solid var(--hairline);
    border-left: 6px solid var(--cat-color-solid, var(--ink));
    background: var(--cat-color-tint, var(--paper));
    color: var(--cat-color-text, var(--ink));
    font-family: var(--font-mono);
    font-size: 11px;
  }

  .color-preview-band {
    width: 14px;
    height: 14px;
    flex: 0 0 auto;
    background: var(--cat-color-solid, var(--ink));
    border: 1px solid var(--ink);
  }

  .cat-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
    gap: var(--space-3);
  }

  .cat-card {
    border: var(--border);
    border-left: 6px solid var(--cat-color-solid, var(--ink));
    background: var(--card);
    padding: var(--space-3);
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
  }

  .cat-head {
    display: flex;
    align-items: baseline;
    gap: var(--space-2);
  }

  .cat-color {
    margin-left: auto;
    color: var(--cat-color-text, var(--muted));
    white-space: nowrap;
  }

  .cat-code {
    color: var(--muted);
  }

  .cat-name {
    font-weight: 800;
    font-stretch: 112%;
    font-size: 18px;
  }

  .cat-desc {
    margin: 0;
    font-size: 14px;
    color: var(--muted);
  }

  .chip-row {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }

  .kw-chip {
    border: 2px solid var(--ink);
    background: var(--paper);
    padding: 0 6px;
    font-family: var(--font-mono);
    font-size: 11px;
    font-weight: 600;
  }

  .cat-actions {
    display: flex;
    gap: var(--space-2);
    margin-top: auto;
    flex-wrap: wrap;
  }

  .empty-note {
    color: var(--muted);
    grid-column: 1 / -1;
  }

  .switch-row {
    display: flex;
    align-items: center;
    gap: var(--space-3);
    min-height: 48px;
    cursor: pointer;
  }

  .switch-row input {
    width: 22px;
    height: 22px;
  }

  .slider-row {
    display: flex;
    flex-direction: column;
    gap: 4px;
    margin-bottom: var(--space-2);
  }

  .slider-row input[type='range'] {
    width: 100%;
  }

  /* sade atölye görünümü */
  .page-title { font-size: clamp(26px, 3vw, 34px); line-height: 1; }
  .page-sub { max-width: 620px; margin-bottom: 16px; }
  .profile-line { border: 1px solid var(--hairline); background: var(--card); margin-bottom: 20px; }
  .profile-badge { background: var(--ink); color: var(--paper); }
  .section { margin-bottom: 28px; }
  .section-title { font-size: 20px; margin-bottom: 12px; }
  .template-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .template-card, .cat-form, .settings-form, .cat-card {
    border: 1px solid var(--hairline);
    background: var(--card);
  }
  .template-card { padding: 14px; min-height: 100%; }
  .template-name { font-size: 16px; }
  .template-desc { font-size: 13px; }
  .cat-card { border-left: 6px solid var(--cat-color-solid, var(--ink)); padding: 14px; }
  .cat-name { font-size: 17px; }
  .kw-chip { border: 1px solid var(--hairline); background: var(--paper); font-size: 10.5px; padding: 1px 6px; }
  @media (max-width: 960px) { .template-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
  @media (max-width: 640px) {
    .template-grid, .cat-grid { grid-template-columns: 1fr; }
    .cat-form, .settings-form { padding: 16px; }
    .section-head { align-items: flex-start; }
    .color-options { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .form-actions :global(.btn) { flex: 1 1 100%; }
  }
</style>
