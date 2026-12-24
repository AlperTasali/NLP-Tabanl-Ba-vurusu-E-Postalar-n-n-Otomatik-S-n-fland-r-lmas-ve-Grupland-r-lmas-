<script>
  import { onMount } from 'svelte';

  import Banner from '#lib/components/Banner.svelte';
  import Button from '#lib/components/Button.svelte';
  import CategoryChip from '#lib/components/CategoryChip.svelte';
  import TextInput from '#lib/components/TextInput.svelte';
  import { api } from '#lib/api.js';
  import { templatesForTaxonomy } from '#lib/mailTemplates.js';
  import { DEFAULT_STATUSES, statusLabel } from '#lib/statuses.js';
  import { loadTaxonomy, taxonomy } from '#lib/taxonomy.js';
  import { formatPercent } from '#lib/tr.js';

  const EMPTY_FORM = { name: '', email: '', position: '', subject: '', body: '' };

  let form = $state({ ...EMPTY_FORM });
  let fieldErrors = $state({});
  let error = $state('');
  let result = $state(null);
  let sending = $state(false);
  let attachment = $state(null);
  let fileError = $state('');
  let dragOver = $state(false);
  let fileInput = $state(null);
  let statuses = $state(DEFAULT_STATUSES);
  const MAX_ATTACHMENT_BYTES = 5 * 1024 * 1024;

  const profileReady = $derived($taxonomy.loaded === true);
  const profile = $derived($taxonomy.profile === 'student' ? 'student' : $taxonomy.profile === 'custom' ? 'custom' : 'hr');
  const isStudent = $derived(profile === 'student');
  const isHr = $derived(profile === 'hr');
  const profileName = $derived(profile === 'student' ? 'Öğrenci' : profile === 'custom' ? 'Atölye' : 'İK');
  const templates = $derived(profileReady ? templatesForTaxonomy($taxonomy) : []);

  onMount(async () => {
    // Atölye'de şablon değişince bu sayfa her açılışta güncel şeritleri çeker.
    await Promise.allSettled([
      loadTaxonomy(),
      api.statuses.list().then((list) => {
        if (Array.isArray(list) && list.length) statuses = list;
      }),
    ]);
  });

  function applyTemplate(event) {
    const index = Number(event.currentTarget.value);
    event.currentTarget.value = '';
    if (!Number.isInteger(index) || index < 0 || !templates[index]) return;
    const sample = templates[index];
    form = {
      name: sample.name,
      email: sample.email,
      position: sample.position ?? '',
      subject: sample.subject,
      body: sample.body,
    };
    fieldErrors = {};
    error = '';
    result = null;
  }

  function clearForm() {
    form = { ...EMPTY_FORM };
    fieldErrors = {};
    error = '';
    result = null;
    attachment = null;
    fileError = '';
    dragOver = false;
    if (fileInput) fileInput.value = '';
  }

  function clearAttachment() {
    attachment = null;
    fileError = '';
    if (fileInput) fileInput.value = '';
  }

  function validateAttachment(file) {
    if (!file) return '';
    const lower = (file.name || '').toLowerCase();
    const validType =
      file.type === 'application/pdf' || file.type === 'text/plain' || lower.endsWith('.pdf') || lower.endsWith('.txt');
    if (!validType) return 'Yalnızca PDF veya metin (.txt) dosyası eklenebilir.';
    if (file.size > MAX_ATTACHMENT_BYTES) return 'Dosya en fazla 5 MB olabilir.';
    return '';
  }

  function acceptFile(file) {
    if (!file) {
      attachment = null;
      fileError = '';
      return;
    }
    const validationError = validateAttachment(file);
    if (validationError) {
      fileError = validationError;
      attachment = null;
      if (fileInput) fileInput.value = '';
      return;
    }
    fileError = '';
    attachment = file ?? null;
  }

  function onFileChange(event) {
    acceptFile(event.target.files?.[0] ?? null);
  }

  function onDrop(event) {
    event.preventDefault();
    dragOver = false;
    acceptFile(event.dataTransfer?.files?.[0] ?? null);
  }

  function openFilePicker() {
    fileInput?.click();
  }

  function validate() {
    const errors = {};
    if (!form.name.trim()) errors.name = 'Ad zorunludur.';
    if (!/^\S+@\S+\.\S+$/.test(form.email)) errors.email = 'Geçerli bir e-posta girin.';
    if (!form.body.trim()) errors.body = 'E-posta gövdesi zorunludur.';
    if (attachment) {
      const attachmentError = validateAttachment(attachment);
      if (attachmentError) fileError = attachmentError;
    }
    return errors;
  }

  async function send(event) {
    event.preventDefault();
    error = '';
    result = null;
    fieldErrors = validate();
    if (Object.keys(fieldErrors).length || (attachment && fileError)) return;

    sending = true;
    try {
      let payload;
      if (attachment) {
        payload = new FormData();
        payload.append('name', form.name.trim());
        payload.append('email', form.email.trim());
        payload.append('position', form.position.trim());
        payload.append('subject', form.subject.trim());
        payload.append('body', form.body);
        payload.append('attachment', attachment);
      } else {
        payload = {
          name: form.name.trim(),
          email: form.email.trim(),
          position: form.position.trim(),
          subject: form.subject.trim(),
          body: form.body,
        };
      }
      result = await api.testEmail.send(payload);
    } catch (err) {
      error = err.message || 'Test e-postası gönderilemedi.';
    } finally {
      sending = false;
    }
  }
</script>

<svelte:head>
  <title>Test e-postası — TASNİF</title>
</svelte:head>

<div class="page-head">
  <div>
    <p class="mono-label kicker">Canlı akış · {profileName}</p>
    <h1 class="display page-title">Test e-postası</h1>
    <p class="page-sub">
      Her profilde çalışır: sentetik bir e-posta gönder; kaydedilir, sınıflandırılır ve
      panoda karta dönüşür. Hazır örneklerden birini seçebilir veya formu kendin doldurabilirsin.
    </p>
  </div>
</div>

{#if error}
  <Banner kind="error" title="Hata">{error}</Banner>
{/if}

<section class="templates" aria-label="Hazır e-posta örnekleri">
  <div class="templates-copy">
    <label class="template-label" for="mail-template">
      <span class="mono-label">Hazır e-posta örneği</span>
      <select id="mail-template" onchange={applyTemplate} disabled={!profileReady || templates.length === 0}>
        <option value="">
          {profileReady
            ? templates.length
              ? `Örnek seçin — ${templates.length} hazır mail…`
              : profile === 'custom'
                ? 'Önce Atölye’de şerit tanımlayın'
                : 'Hazır örnek yok'
            : 'Yükleniyor…'}
        </option>
        {#each templates as sample, index (`${sample.label}:${index}`)}
          <option value={index}>{sample.label}</option>
        {/each}
      </select>
    </label>
    <p class="mono-meta template-hint">
      {profile === 'custom'
        ? 'Örnekler aktif çalışma alanı şeritlerinden üretilir; şeritlerini Atölye’de düzenleyebilirsin.'
        : 'Tek tıkla formu doldurur; gönderip sınıflandırma sonucunu görürsün.'}
    </p>
  </div>
  <Button type="button" variant="ghost" onclick={clearForm}>Formu temizle</Button>
</section>

<form class="form" onsubmit={send}>
  <div class="grid-2">
    <TextInput label="Gönderen adı" bind:value={form.name} error={fieldErrors.name ?? ''} required />
    <TextInput
      label="Gönderen e-posta"
      type="email"
      bind:value={form.email}
      placeholder="gonderen@ornek.com"
      error={fieldErrors.email ?? ''}
      required
    />
  </div>

  {#if !profileReady}
    <p class="mono-meta">Form alanları hazırlanıyor…</p>
  {:else if isHr}
    <div class="grid-2">
      <TextInput label="Pozisyon (opsiyonel)" bind:value={form.position} placeholder="Frontend Developer" />
      <TextInput label="Konu (opsiyonel)" bind:value={form.subject} placeholder="İş başvurusu" />
    </div>
  {:else}
    <TextInput
      label="Konu (opsiyonel)"
      bind:value={form.subject}
      placeholder={isStudent ? 'Ders, sınav veya duyuru başlığı' : 'Konu veya bildirim başlığı'}
    />
  {/if}

  <TextInput
    label="E-posta gövdesi"
    rows={7}
    bind:value={form.body}
    placeholder="Merhaba, deneyimim ve becerilerim hakkında…"
    error={fieldErrors.body ?? ''}
    required
  />

  <div
    class="dropzone"
    role="group"
    aria-label="Dosya eki"
    class:drag-over={dragOver}
    ondragover={(e) => {
      e.preventDefault();
      dragOver = true;
    }}
    ondragleave={() => (dragOver = false)}
    ondrop={onDrop}
  >
    <input
      bind:this={fileInput}
      id="cv-file-input"
      type="file"
      accept=".pdf,.txt,application/pdf,text/plain"
      hidden
      onchange={onFileChange}
    />
    {#if attachment}
      <span class="dropzone-file">{attachment.name}</span>
      <span class="mono-meta">{Math.max(1, Math.round(attachment.size / 1024))} KB</span>
      <button type="button" class="dropzone-pick mono-meta" onclick={openFilePicker}>Değiştir</button>
      <button
        type="button"
        class="dropzone-remove"
        aria-label="Dosyayı kaldır"
        onclick={clearAttachment}
      >
        ×
      </button>
    {:else}
      <button type="button" class="dropzone-open" onclick={openFilePicker}>
        <span class="dropzone-title">
          {isHr ? 'CV ekle (PDF / TXT)' : isStudent ? 'PDF ekle (opsiyonel)' : 'Ek dosya ekle (PDF / TXT)'}
        </span>
        <span class="mono-meta dropzone-hint">Sürükle bırak veya tıkla · en fazla 5 MB</span>
      </button>
    {/if}
  </div>
  {#if fileError}
    <p class="mono-meta file-error" role="alert">{fileError}</p>
  {/if}

  <div class="form-actions">
    <Button type="submit" variant="primary" loading={sending}>Test e-postasını gönder</Button>
  </div>
</form>

{#if result}
  <section class="result" aria-live="polite">
    <div class="result-head">
      <span class="mono-label">Kaydedildi ve sınıflandırıldı</span>
      <a class="result-link" href="/applications">Panoda gör →</a>
    </div>
    <div class="result-row">
      <CategoryChip categoryValue={result.predicted_category} />
      <span class="mono-meta">güven {formatPercent(result.confidence_score)}</span>
      <span class="mono-meta" data-tone={statuses.find((s) => s.key === result.status)?.tone ?? 'neutral'}>
        durum {statusLabel(statuses, result.status)}
      </span>
      {#if result.attachment_text}
        <span class="mono-meta">PDF’ten {result.attachment_text.length} karakter</span>
      {/if}
    </div>
    <p class="result-subject">{result.subject || '(konusuz)'}</p>
  </section>
{/if}

<style>
  .page-head {
    max-width: 760px;
    margin: 0 auto var(--space-4);
  }

  .kicker {
    color: var(--muted);
    margin: 0 0 var(--space-1);
  }

  .page-title {
    font-size: clamp(28px, 4vw, 36px);
    margin: 0 0 var(--space-2);
  }

  .page-sub {
    color: var(--muted);
    margin: 0;
    max-width: 620px;
  }

  .templates,
  .form,
  .result {
    max-width: 760px;
    margin-inline: auto;
  }

  .templates {
    display: flex;
    align-items: flex-end;
    justify-content: space-between;
    gap: var(--space-3);
    flex-wrap: wrap;
    padding: var(--space-3) var(--space-4);
    margin-bottom: var(--space-3);
    border: var(--border);
    background: var(--card);
  }

  .templates-copy {
    flex: 1;
    min-width: 220px;
    display: flex;
    flex-direction: column;
    gap: var(--space-1);
  }

  .template-label {
    display: flex;
    flex-direction: column;
    gap: var(--space-1);
  }

  .template-label select {
    width: 100%;
    min-height: 44px;
    border: var(--border);
    border-radius: 0;
    background: var(--paper);
    color: var(--ink);
    padding: 0 var(--space-3);
    font-size: 15px;
  }

  .template-hint {
    color: var(--muted);
    margin: 0;
  }

  .form {
    border: var(--border);
    background: var(--card);
    padding: var(--space-5) var(--space-4);
    display: flex;
    flex-direction: column;
    gap: var(--space-1);
  }

  .grid-2 {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: var(--space-3);
  }

  @media (max-width: 640px) {
    .grid-2 {
      grid-template-columns: 1fr;
      gap: 0;
    }

    .templates {
      align-items: stretch;
      padding: 14px;
    }

    .form {
      padding: 18px 14px;
    }

    .dropzone {
      min-height: 104px;
      padding: 14px;
    }

    .form-actions :global(.btn) {
      width: 100%;
    }
  }

  .dropzone {
    border: 1.5px dashed var(--muted);
    background: var(--paper);
    padding: var(--space-4);
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: var(--space-1);
    cursor: pointer;
    text-align: center;
    position: relative;
    margin-bottom: var(--space-3);
    min-height: 88px;
  }

  .dropzone:hover,
  .dropzone:focus-visible {
    background: var(--card);
    border-color: var(--ink);
  }

  .dropzone.drag-over {
    background: var(--card);
    border-style: solid;
    border-color: var(--ink);
  }

  .dropzone-open,
  .dropzone-pick {
    border: 0;
    background: transparent;
    color: inherit;
    padding: 0;
    font: inherit;
  }

  .dropzone-open {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: var(--space-1);
    width: 100%;
  }

  .dropzone-pick {
    text-decoration: underline;
    text-underline-offset: 3px;
  }

  .file-error {
    color: var(--signal-text);
    margin: -8px 0 var(--space-3);
  }

  .dropzone-title {
    font-weight: 700;
  }

  .dropzone-hint {
    color: var(--muted);
  }

  .dropzone-file {
    font-weight: 600;
  }

  .dropzone-remove {
    position: absolute;
    top: var(--space-2);
    right: var(--space-2);
    width: 44px;
    height: 44px;
    border: var(--border);
    background: var(--card);
    color: var(--ink);
    font-size: 20px;
    line-height: 1;
    border-radius: 0;
  }

  .form-actions {
    display: flex;
    justify-content: flex-end;
  }

  .result {
    margin-top: var(--space-4);
    border: var(--border);
    background: var(--card);
    padding: var(--space-4);
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
  }

  .result-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: var(--space-3);
    flex-wrap: wrap;
  }

  .result-link {
    font-family: var(--font-mono);
    font-size: 12px;
    font-weight: 600;
    text-decoration: none;
  }

  .result-link:hover {
    text-decoration: underline;
  }

  .result-row {
    display: flex;
    align-items: center;
    gap: var(--space-3);
    flex-wrap: wrap;
  }

  .result-subject {
    font-weight: 600;
    margin: 0;
  }
</style>
