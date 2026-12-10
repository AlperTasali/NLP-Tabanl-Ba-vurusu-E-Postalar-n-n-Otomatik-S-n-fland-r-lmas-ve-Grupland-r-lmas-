<script>
  import Banner from '#lib/components/Banner.svelte';
  import Button from '#lib/components/Button.svelte';
  import CategoryChip from '#lib/components/CategoryChip.svelte';
  import TextInput from '#lib/components/TextInput.svelte';
  import { api } from '#lib/api.js';
  import { formatPercent } from '#lib/tr.js';

  let form = $state({
    name: '',
    email: '',
    position: '',
    subject: '',
    body: '',
  });
  let fieldErrors = $state({});
  let error = $state('');
  let result = $state(null);
  let sending = $state(false);
  let wipeKey = $state(0);
  let attachment = $state(null);
  let dragOver = $state(false);

  function onFileChange(event) {
    attachment = event.target.files?.[0] ?? null;
  }

  function onDrop(event) {
    event.preventDefault();
    dragOver = false;
    attachment = event.dataTransfer?.files?.[0] ?? null;
  }

  function validate() {
    const errors = {};
    if (!form.name.trim()) errors.name = 'Ad zorunludur.';
    if (!/^\S+@\S+\.\S+$/.test(form.email)) errors.email = 'Geçerli bir e-posta girin.';
    if (!form.body.trim()) errors.body = 'E-posta gövdesi zorunludur.';
    return errors;
  }

  async function send(event) {
    event.preventDefault();
    error = '';
    result = null;
    fieldErrors = validate();
    if (Object.keys(fieldErrors).length) return;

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
      wipeKey += 1;
    } catch (err) {
      error = err.message || 'Test e-postası gönderilemedi.';
    } finally {
      sending = false;
    }
  }
</script>

<h1 class="display page-title">Test e-postası</h1>
<p class="page-sub">
  Sentetik bir başvuruyu sisteme sokar: kaydedilir, sınıflandırılır ve başvurular ekranında
  gerçek bir karta dönüşür.
</p>

{#if error}
  <Banner kind="error" title="Hata">{error}</Banner>
{/if}

<form class="form" onsubmit={send}>
  <TextInput label="Ad soyad" bind:value={form.name} error={fieldErrors.name ?? ''} required />
  <TextInput
    label="E-posta"
    type="email"
    bind:value={form.email}
    placeholder="aday@ornek.com"
    error={fieldErrors.email ?? ''}
    required
  />
  <div class="grid-2">
    <TextInput label="Pozisyon (opsiyonel)" bind:value={form.position} placeholder="Frontend Developer" />
    <TextInput label="Konu (opsiyonel)" bind:value={form.subject} placeholder="İş başvurusu" />
  </div>
  <TextInput
    label="E-posta gövdesi"
    rows={8}
    bind:value={form.body}
    placeholder="Merhaba, React ile frontend geliştirdim…"
    error={fieldErrors.body ?? ''}
    required
  />
  <div
    class="dropzone"
    class:drag-over={dragOver}
    role="button"
    tabindex="0"
    aria-label="CV dosyası seç"
    onclick={() => document.getElementById('cv-file-input')?.click()}
    onkeydown={(e) => {
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        document.getElementById('cv-file-input')?.click();
      }
    }}
    ondragover={(e) => {
      e.preventDefault();
      dragOver = true;
    }}
    ondragleave={() => (dragOver = false)}
    ondrop={onDrop}
  >
    <input
      id="cv-file-input"
      type="file"
      accept=".pdf,.txt,application/pdf,text/plain"
      hidden
      onchange={onFileChange}
    />
    {#if attachment}
      <span class="dropzone-file mono-meta">
        {attachment.name} ({Math.max(1, Math.round(attachment.size / 1024))} KB)
      </span>
      <button
        type="button"
        class="dropzone-remove"
        aria-label="Dosyayı kaldır"
        onclick={(e) => {
          e.stopPropagation();
          attachment = null;
        }}
      >
        ×
      </button>
    {:else}
      <span class="mono-label">CV ekle (PDF) — sürükle bırak veya tıkla</span>
      <span class="mono-meta dropzone-hint">PDF metni çıkarılır ve sınıflandırmaya katılır (azami 5 MB)</span>
    {/if}
  </div>

  <Button type="submit" variant="primary" loading={sending}>Test başvurusunu gönder</Button>
</form>

{#if result}
  <div class="result" class:wipe={wipeKey > 0} key={wipeKey}>
    <p class="mono-label result-title">Kaydedildi ve sınıflandırıldı</p>
    <div class="result-row">
      <CategoryChip categoryValue={result.predicted_category} />
      <span class="mono-meta">güven: {formatPercent(result.confidence_score)}</span>
      <span class="mono-meta">durum: {result.status}</span>
      {#if result.attachment_text}
        <span class="mono-meta">PDF'ten {result.attachment_text.length} karakter metin çıkarıldı</span>
      {/if}
    </div>
    <p class="result-subject">{result.subject}</p>
    <a href="/applications">Başvurular ekranında gör →</a>
  </div>
{/if}

<style>
  .page-title {
    font-size: 32px;
    margin-bottom: var(--space-2);
  }

  .page-sub {
    color: var(--muted);
    margin: 0 0 var(--space-5);
    max-width: 600px;
  }

  .form {
    border: var(--border);
    background: var(--card);
    padding: var(--space-5) var(--space-4);
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
    max-width: 680px;
    margin-inline: auto;
  }

  .page-title {
    margin-inline: auto;
    max-width: 680px;
  }

  .page-sub {
    margin-inline: auto;
  }

  .result {
    margin-inline: auto;
  }

  .grid-2 {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: var(--space-3);
  }

  @media (max-width: 640px) {
    .grid-2 {
      grid-template-columns: 1fr;
    }
  }

  .dropzone {
    border: 2px dashed var(--ink);
    background: var(--paper);
    padding: var(--space-4);
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: var(--space-1);
    cursor: pointer;
    text-align: center;
    position: relative;
    margin-bottom: var(--space-4);
    min-height: 84px;
    justify-content: center;
  }

  .dropzone.drag-over {
    background: var(--cat-data-tint);
    border-style: solid;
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
    border: 2px solid var(--ink);
    background: var(--card);
    color: var(--ink);
    font-size: 20px;
    line-height: 1;
    border-radius: 0;
  }

  .result {
    margin-top: var(--space-5);
    border: var(--border);
    background: var(--card);
    padding: var(--space-4);
    max-width: 680px;
    clip-path: polygon(0 0, 100% 0, 100% 100%, 0 100%);
  }

  .result.wipe {
    animation: wedge-wipe 0.55s ease-out;
  }

  @keyframes wedge-wipe {
    from {
      clip-path: polygon(0 100%, 0 100%, 0 100%, 0 100%);
    }
    to {
      clip-path: polygon(0 0, 100% 0, 100% 100%, 0 100%);
    }
  }

  .result-title {
    color: var(--signal-text);
    margin-bottom: var(--space-3);
    display: block;
  }

  .result-row {
    display: flex;
    align-items: center;
    gap: var(--space-3);
    flex-wrap: wrap;
  }

  .result-subject {
    font-weight: 600;
    margin: var(--space-3) 0;
  }

  .result a {
    font-weight: 700;
    color: var(--signal-text);
  }
</style>
