<script>
  import { onMount } from 'svelte';

  import Banner from '#lib/components/Banner.svelte';
  import Button from '#lib/components/Button.svelte';
  import TextInput from '#lib/components/TextInput.svelte';
  import { api } from '#lib/api.js';
  import { formatDateTime } from '#lib/tr.js';

  const PROVIDERS = [
    { key: 'gmail', label: 'Gmail', host: 'imap.gmail.com', port: 993, use_ssl: true },
    { key: 'outlook', label: 'Outlook', host: 'outlook.office365.com', port: 993, use_ssl: true },
    { key: 'yahoo', label: 'Yahoo', host: 'imap.mail.yahoo.com', port: 993, use_ssl: true },
    { key: 'custom', label: 'Özel', host: '', port: 993, use_ssl: true },
  ];

  let provider = $state('gmail');
  let form = $state({
    host: 'imap.gmail.com',
    port: 993,
    username: '',
    password: '',
    folder: 'INBOX',
    use_ssl: true,
  });
  let passwordSet = $state(false);
  let lastSyncAt = $state(null);
  let loading = $state(true);
  let busy = $state('');
  let error = $state('');
  let success = $state('');
  let syncSummary = $state('');
  let permissionDenied = $state(false);

  onMount(async () => {
    try {
      const data = await api.imap.getSettings();
      form = {
        host: data.host ?? '',
        port: data.port ?? 993,
        username: data.username ?? '',
        password: '',
        folder: data.folder ?? 'INBOX',
        use_ssl: data.use_ssl ?? true,
      };
      passwordSet = !!data.password_set;
      lastSyncAt = data.last_sync_at;
      provider = providerForHost(form.host);
    } catch (err) {
      if (err?.status === 403) {
        permissionDenied = true;
      } else {
        error = err.message || 'IMAP ayarları yüklenemedi.';
      }
    } finally {
      loading = false;
    }
  });

  function providerForHost(host) {
    const normalized = (host || '').trim().toLowerCase();
    const matched = PROVIDERS.find((p) => p.host && p.host === normalized);
    return matched ? matched.key : 'custom';
  }

  $effect(() => {
    // Host elle değiştirilince vurgulanan sağlayıcı güncel kalır.
    provider = providerForHost(form.host);
  });

  function applyProvider(key) {
    provider = key;
    const preset = PROVIDERS.find((p) => p.key === key);
    if (preset) {
      form.host = preset.host;
      form.port = preset.port;
      form.use_ssl = preset.use_ssl;
    }
  }

  function payload() {
    return {
      host: form.host.trim(),
      port: Number(form.port) || 993,
      username: form.username.trim(),
      password: form.password,
      folder: form.folder.trim() || 'INBOX',
      use_ssl: form.use_ssl,
    };
  }

  async function run(action, fn) {
    if (busy) return null;
    busy = action;
    error = '';
    success = '';
    syncSummary = '';
    try {
      return await fn();
    } catch (err) {
      error = err.message || 'İşlem başarısız.';
      return null;
    } finally {
      busy = '';
    }
  }

  async function testConnection() {
    const data = await run('test', () => api.imap.testConnection(payload()));
    if (data?.success) success = data.message || 'IMAP bağlantısı başarılı.';
  }

  async function save() {
    const data = await run('save', () => api.imap.saveSettings(payload()));
    if (!data) return;
    passwordSet = !!data.password_set;
    form.password = '';
    success = 'IMAP ayarları kaydedildi.';
  }

  async function sync() {
    const data = await run('sync', () => api.imap.sync());
    if (!data) return;
    lastSyncAt = data.last_sync_at;
    syncSummary = `${data.saved ?? 0} yeni başvuru kaydedildi · ${data.fetched ?? 0} posta çekildi · ${data.filtered ?? 0} filtrelendi · ${data.duplicates ?? 0} mükerrer · ${data.failed ?? 0} hatalı`;
    success = 'Senkron tamamlandı.';
  }
</script>

<svelte:head>
  <title>IMAP ayarları — TASNİF</title>
</svelte:head>

<h1 class="display page-title">IMAP ayarları</h1>
<p class="page-sub">
  Başvuruların alınacağı e-posta hesabı. Şifre şifreli saklanır, ekranda asla gösterilmez.
</p>

{#if loading}
  <p class="mono-meta">Yükleniyor…</p>
{:else if permissionDenied}
  <section class="permission-card">
    <span class="mono-label">Yönetici izni gerekli</span>
    <h2 class="headline permission-title">IMAP ayarları yalnızca şirket yöneticisine açıktır</h2>
    <p class="mono-meta permission-copy">
      Sunucu bağlantısını ve gelen kutusu senkronunu şirket yöneticiniz yönetir.
      Başvuruları görüntülemeye devam edebilirsiniz.
    </p>
    <div class="permission-links">
      <a href="/applications">Başvurulara dön</a>
      <a href="/">Ana sayfaya dön</a>
    </div>
  </section>
{:else}
  {#if error}<Banner kind="error" title="Hata">{error}</Banner>{/if}
  {#if success}<Banner kind="success" title="Tamam">{success}</Banner>{/if}
  {#if syncSummary}<p class="mono-meta sync-line">Özet: {syncSummary}</p>{/if}

  <form
    class="form"
    onsubmit={(e) => {
      e.preventDefault();
      save();
    }}
  >
    <span class="mono-label">Sağlayıcı</span>
    <fieldset class="providers" aria-label="Sağlayıcı">
      {#each PROVIDERS as preset}
        <label class="provider-btn" class:active={provider === preset.key}>
          <input
            type="radio"
            name="imap-provider"
            value={preset.key}
            checked={provider === preset.key}
            onchange={() => applyProvider(preset.key)}
          />
          <span>{preset.label}</span>
        </label>
      {/each}
    </fieldset>

    <TextInput label="Sunucu (host)" bind:value={form.host} placeholder="imap.ornek.com" required />
    <div class="grid-2">
      <TextInput label="Port" type="number" bind:value={form.port} required />
      <TextInput label="Klasör" bind:value={form.folder} />
    </div>
    <TextInput
      label="Kullanıcı adı (e-posta)"
      type="email"
      autocomplete="username"
      bind:value={form.username}
      placeholder="ik@ornek.com"
      required
    />
    <TextInput
      label={passwordSet ? 'Şifre (kayıtlı — değiştirmek için yazın)' : 'Şifre'}
      type="password"
      autocomplete="current-password"
      bind:value={form.password}
      placeholder={passwordSet ? '••••••••' : ''}
    />
    {#if form.host.toLowerCase().includes('gmail')}
      <p class="gmail-hint mono-meta">
        Gmail notu: Normal hesap şifresi çalışmaz. Google hesabınızda 2 adımlı
        doğrulamayı açıp
        <a href="https://support.google.com/accounts/answer/185833" target="_blank" rel="noreferrer">uygulama şifresi</a>
        oluşturun ve buraya o 16 haneli şifreyi girin.
      </p>
    {/if}

    <label class="switch-row">
      <input type="checkbox" bind:checked={form.use_ssl} />
      <span class="mono-label">TLS kullan (SSL)</span>
    </label>

    {#if lastSyncAt}
      <p class="mono-meta last-sync">Son senkron: {formatDateTime(lastSyncAt)}</p>
    {/if}

    <div class="actions">
      <Button type="button" variant="outline" eye loading={busy === 'test'} disabled={!!busy} onclick={testConnection}>
        Bağlantıyı test et
      </Button>
      <Button type="submit" variant="primary" loading={busy === 'save'} disabled={!!busy}>Kaydet</Button>
      <Button type="button" variant="ink" eye loading={busy === 'sync'} disabled={!!busy} onclick={sync}>
        Şimdi senkronize et
      </Button>
    </div>
  </form>
{/if}

<style>
  .page-title {
    font-size: 34px;
    margin-bottom: var(--space-2);
  }

  .page-sub {
    color: var(--muted);
    margin: 0 0 var(--space-5);
    max-width: 560px;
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
    max-width: 680px;
  }

  .providers {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    border: var(--border);
    background: var(--paper);
    margin: 0 0 var(--space-4);
    padding: 0;
  }

  .provider-btn {
    display: flex;
    align-items: center;
    justify-content: center;
    border: 0;
    background: transparent;
    color: var(--ink);
    font-family: var(--font-mono);
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    padding: 0 var(--space-2);
    min-height: 48px;
    cursor: pointer;
    transition: background-color 0.12s ease, color 0.12s ease;
  }

  .provider-btn input {
    position: absolute;
    width: 1px;
    height: 1px;
    opacity: 0;
    pointer-events: none;
  }

  .provider-btn:has(input:focus-visible) {
    outline: 2px solid var(--signal);
    outline-offset: -4px;
  }

  .provider-btn + .provider-btn {
    border-left: 2px solid var(--ink);
  }

  .provider-btn:hover:not(.active) {
    background: var(--card);
  }

  .provider-btn.active {
    background: var(--ink);
    color: var(--paper);
  }

  @media (max-width: 520px) {
    .providers {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }

    .provider-btn:nth-child(3) {
      border-left: 0;
      border-top: 2px solid var(--ink);
    }

    .provider-btn:nth-child(4) {
      border-top: 2px solid var(--ink);
    }
  }

  .grid-2 {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: var(--space-3);
  }

  @media (max-width: 560px) {
    .grid-2 {
      grid-template-columns: 1fr;
    }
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

  .last-sync {
    color: var(--muted);
    margin: 0;
  }

  .gmail-hint {
    border: 2px solid var(--warning-text);
    background: var(--warning-bg);
    color: var(--warning-text);
    padding: var(--space-2) var(--space-3);
    margin: 0 0 var(--space-2);
    line-height: 1.5;
  }

  .gmail-hint a {
    color: inherit;
    font-weight: 700;
  }

  .sync-line {
    border: var(--border);
    background: var(--card);
    padding: var(--space-3);
    margin: 0 0 var(--space-3);
  }

  .actions {
    display: flex;
    flex-wrap: wrap;
    gap: var(--space-3);
    margin-top: var(--space-4);
  }

  @media (max-width: 560px) {
    .form {
      padding: 18px 14px;
    }

    .actions :global(.btn) {
      flex: 1 1 100%;
    }
  }

  .permission-card {
    max-width: 680px;
    margin: 0 auto;
    border: 1px solid var(--hairline);
    border-top: 3px solid var(--ink);
    background: var(--card);
    padding: var(--space-5);
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
  }

  .permission-title {
    font-size: 22px;
    margin: 0;
  }

  .permission-copy {
    margin: 0;
    color: var(--muted);
    line-height: 1.55;
  }

  .permission-links {
    display: flex;
    flex-wrap: wrap;
    gap: var(--space-4);
    margin-top: var(--space-2);
    font-family: var(--font-mono);
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.04em;
  }
</style>
