<script>
  import { onMount } from 'svelte';

  import Banner from '#lib/components/Banner.svelte';
  import Button from '#lib/components/Button.svelte';
  import Sunburst from '#lib/components/Sunburst.svelte';
  import TextInput from '#lib/components/TextInput.svelte';
  import { api } from '#lib/api.js';
  import { refreshUser, session } from '#lib/store.js';
  import { loadTaxonomy } from '#lib/taxonomy.js';

  let form = $state({
    name: '',
    tax_number: '',
    email: '',
    phone: '',
    address: '',
    is_active: true,
    workspace_profile: 'hr',
  });
  let loading = $state(true);
  let saving = $state(false);
  let error = $state('');
  let success = $state('');

  onMount(async () => {
    const companyId = $session.user?.company;
    if (!companyId) {
      loading = false;
      return;
    }
    try {
      const data = await api.company.get(companyId);
      form = {
        name: data.name ?? '',
        tax_number: data.tax_number ?? '',
        email: data.email ?? '',
        phone: data.phone ?? '',
        address: data.address ?? '',
        is_active: data.is_active ?? true,
        workspace_profile: data.workspace_profile ?? 'hr',
      };
    } catch (err) {
      error = err.message || 'Şirket bilgileri yüklenemedi.';
    } finally {
      loading = false;
    }
  });

  let accountForm = $state({ first_name: '', last_name: '' });
  let accountEmail = $state('');
  let accountBusy = $state(false);
  let accountError = $state('');
  let accountSuccess = $state('');
  let passwordForm = $state({ current_password: '', new_password: '', confirm: '' });
  let passwordBusy = $state(false);
  let passwordError = $state('');
  let passwordSuccess = $state('');

  $effect(() => {
    if ($session.user) {
      accountForm = {
        first_name: $session.user.first_name ?? '',
        last_name: $session.user.last_name ?? '',
      };
      accountEmail = $session.user.email ?? '';
    }
  });

  async function saveAccount(event) {
    event.preventDefault();
    accountBusy = true;
    accountError = '';
    accountSuccess = '';
    try {
      await api.auth.updateMe({
        first_name: accountForm.first_name.trim(),
        last_name: accountForm.last_name.trim(),
      });
      await refreshUser();
      accountSuccess = 'Kullanıcı bilgileri güncellendi.';
    } catch (err) {
      accountError = err.message || 'Güncellenemedi.';
    } finally {
      accountBusy = false;
    }
  }

  async function changePassword(event) {
    event.preventDefault();
    passwordError = '';
    passwordSuccess = '';
    if (passwordForm.new_password !== passwordForm.confirm) {
      passwordError = 'Yeni parolalar eşleşmiyor.';
      return;
    }
    passwordBusy = true;
    try {
      await api.auth.changePassword({
        current_password: passwordForm.current_password,
        new_password: passwordForm.new_password,
      });
      passwordForm = { current_password: '', new_password: '', confirm: '' };
      passwordSuccess = 'Parola değiştirildi.';
    } catch (err) {
      passwordError = err.message || 'Parola değiştirilemedi.';
    } finally {
      passwordBusy = false;
    }
  }

  const isAdmin = $derived($session.user?.role_code === 'admin');
  let profileChanged = $state(false);

  function handleProfileSelect(event) {
    form.workspace_profile = event.target.value;
    profileChanged = true;
  }

  async function save(event) {
    event.preventDefault();
    const companyId = $session.user?.company;
    if (!companyId) return;
    saving = true;
    error = '';
    success = '';
    try {
      const payload = { ...form };
      if (!isAdmin) delete payload.workspace_profile;
      const data = await api.company.update(companyId, payload);
      form.name = data.name;
      form.workspace_profile = data.workspace_profile ?? form.workspace_profile;
      if (profileChanged) {
        await loadTaxonomy(); // üst rozet, Kanban ve filtreler anında yeni profile geçer
        profileChanged = false;
      }
      success = 'Şirket profili kaydedildi.';
    } catch (err) {
      error = err.message || 'Kaydedilemedi.';
    } finally {
      saving = false;
    }
  }
</script>

<div class="vitrin">
  <section class="vitrin-head">
    <Sunburst size={170} />
    <h1 class="vitrin-title company-name">{form.name || 'Şirket'}</h1>
    <p class="mono-label vitrin-sub">Şirket profili</p>
  </section>

  <form class="form" onsubmit={save}>
    {#if loading}
      <p class="mono-meta">Yükleniyor…</p>
    {:else}
      {#if error}<Banner kind="error" title="Hata">{error}</Banner>{/if}
      {#if success}<Banner kind="success" title="Kaydedildi">{success}</Banner>{/if}

      <TextInput label="Şirket adı" bind:value={form.name} required />
      <div class="grid-2">
        <TextInput label="Vergi no" bind:value={form.tax_number} />
        <TextInput label="Telefon" bind:value={form.phone} />
      </div>
      <TextInput label="Şirket e-postası" type="email" bind:value={form.email} />
      <TextInput label="Adres" rows={3} bind:value={form.address} />

      <label class="switch-row">
        <input type="checkbox" bind:checked={form.is_active} />
        <span class="mono-label">Şirket aktif</span>
      </label>

      <div class="workspace-block">
        <span class="mono-label">Çalışma alanı profili</span>
        {#if isAdmin}
          <select
            value={form.workspace_profile}
            onchange={handleProfileSelect}
            aria-label="Çalışma alanı profili"
          >
            <option value="hr">Yazılım İK — başvuru yönetimi (8 kategori)</option>
            <option value="student">Üniversite Gelen Kutusu (6 kategori)</option>
          </select>
          <p class="workspace-hint mono-meta">
            Değiştirip Kaydet'e basınca üst rozet, Kanban şeritleri ve filtreler anında yenilenir.
          </p>
        {:else}
          <p class="workspace-readonly">
            {form.workspace_profile === 'student'
              ? 'Üniversite Gelen Kutusu'
              : 'Yazılım İK'}
            <span class="mono-meta">(yalnızca şirket yöneticisi değiştirebilir)</span>
          </p>
        {/if}
      </div>

      <Button type="submit" variant="primary" loading={saving}>Kaydet</Button>
    {/if}
  </form>

  <section class="account-section">
    <h2 class="headline account-title">Hesabım</h2>
    {#if accountError}<Banner kind="error" title="Hata">{accountError}</Banner>{/if}
    {#if accountSuccess}<Banner kind="success" title="Güncellendi">{accountSuccess}</Banner>{/if}
    <form class="account-form" onsubmit={saveAccount}>
      <TextInput label="E-posta" bind:value={accountEmail} disabled />
      <div class="grid-2">
        <TextInput label="Ad" autocomplete="given-name" bind:value={accountForm.first_name} />
        <TextInput label="Soyad" autocomplete="family-name" bind:value={accountForm.last_name} />
      </div>
      <Button type="submit" variant="ink" loading={accountBusy}>Bilgileri kaydet</Button>
    </form>

    <h3 class="mono-label password-heading">Parola değiştir</h3>
    {#if passwordError}<Banner kind="error" title="Hata">{passwordError}</Banner>{/if}
    {#if passwordSuccess}<Banner kind="success" title="Tamam">{passwordSuccess}</Banner>{/if}
    <form class="account-form" onsubmit={changePassword}>
      <TextInput
        label="Mevcut parola"
        type="password"
        autocomplete="current-password"
        bind:value={passwordForm.current_password}
        required
      />
      <TextInput
        label="Yeni parola"
        type="password"
        autocomplete="new-password"
        bind:value={passwordForm.new_password}
        required
      />
      <TextInput
        label="Yeni parola (tekrar)"
        type="password"
        autocomplete="new-password"
        bind:value={passwordForm.confirm}
        required
      />
      <Button type="submit" variant="primary" loading={passwordBusy}>Parolayı değiştir</Button>
    </form>
  </section>
</div>

<style>
  .vitrin {
    border: var(--border);
    background: var(--card);
  }

  .vitrin-head {
    background: var(--navy);
    color: var(--paper);
    text-align: center;
    padding: var(--space-6) var(--space-4) var(--space-5);
    border-bottom: 4px solid var(--brass);
    position: relative;
  }

  .company-name {
    font-size: 28px;
    margin-top: var(--space-3);
    color: var(--paper);
    word-break: break-word;
  }

  .vitrin-sub {
    margin-top: var(--space-2);
    color: var(--brass);
  }

  .form {
    padding: var(--space-5) var(--space-4) var(--space-6);
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
  }

  .grid-2 {
    display: grid;
    grid-template-columns: 1fr 1fr;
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
    accent-color: var(--signal);
  }

  .workspace-block {
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
    border: var(--border);
    background: var(--paper);
    padding: var(--space-3);
    margin-bottom: var(--space-3);
  }

  .workspace-block select {
    border: var(--border);
    background: var(--card);
    color: var(--ink);
    border-radius: 0;
    min-height: 48px;
    padding: 0 var(--space-3);
    font-size: 15px;
  }

  .workspace-hint,
  .workspace-readonly {
    margin: 0;
    color: var(--muted);
  }

  .account-section {
    border-top: var(--border);
    padding: var(--space-5) var(--space-4) var(--space-6);
    display: flex;
    flex-direction: column;
    gap: var(--space-3);
  }

  .account-title {
    font-size: 22px;
  }

  .account-form {
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
    margin-bottom: var(--space-4);
  }

  .password-heading {
    margin-top: var(--space-3);
  }
</style>
