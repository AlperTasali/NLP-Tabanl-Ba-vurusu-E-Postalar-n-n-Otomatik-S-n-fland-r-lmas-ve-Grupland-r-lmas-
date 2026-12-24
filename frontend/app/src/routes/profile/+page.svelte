<script>
  import { goto } from '$app/navigation';
  import { onMount } from 'svelte';

  import Banner from '#lib/components/Banner.svelte';
  import Button from '#lib/components/Button.svelte';
  import Sunburst from '#lib/components/Sunburst.svelte';
  import TextInput from '#lib/components/TextInput.svelte';
  import { api } from '#lib/api.js';
  import { logout, refreshUser, session } from '#lib/store.js';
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
  let initialProfile = $state('hr');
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
      initialProfile = form.workspace_profile;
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
    if (passwordForm.new_password.length < 8) {
      passwordError = 'Yeni parola en az 8 karakter olmalıdır.';
      return;
    }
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
      passwordSuccess = 'Parola değiştirildi. Lütfen yeniden giriş yapın.';
      await logout();
      goto('/login', { replaceState: true });
    } catch (err) {
      passwordError = err.message || 'Parola değiştirilemedi.';
    } finally {
      passwordBusy = false;
    }
  }

  const isAdmin = $derived($session.user?.role_code === 'admin');
  const profileLabel = $derived(
    form.workspace_profile === 'student'
      ? 'Üniversite Gelen Kutusu'
      : form.workspace_profile === 'custom'
        ? 'Özel Atölye'
        : 'Yazılım İK',
  );
  let profileChanged = $state(false);

  function handleProfileSelect(event) {
    form.workspace_profile = event.target.value;
    profileChanged = form.workspace_profile !== initialProfile;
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
      // Değişmeyen workspace_profile gönderilmez: demo hesabı telefon/adres kaydedebilsin
      if (!isAdmin || payload.workspace_profile === initialProfile) delete payload.workspace_profile;
      const data = await api.company.update(companyId, payload);
      form.name = data.name;
      form.workspace_profile = data.workspace_profile ?? form.workspace_profile;
      const profileActuallyChanged =
        (data.workspace_profile ?? form.workspace_profile) !== initialProfile;
      initialProfile = data.workspace_profile ?? form.workspace_profile;
      if (profileActuallyChanged || profileChanged) {
        await loadTaxonomy(); // üst rozet, Kanban ve filtreler anında yeni profile geçer
      }
      profileChanged = false;
      success = 'Şirket profili kaydedildi.';
    } catch (err) {
      error = err.message || 'Kaydedilemedi.';
    } finally {
      saving = false;
    }
  }
</script>

<svelte:head>
  <title>Şirket Profili — TASNİF</title>
</svelte:head>


<div class="profile-shell">
  <header class="profile-hero">
    <div class="hero-meta mono-label">
      <span>ŞİRKET PROFİLİ</span>
      <span>ŞİRKET HESABI // {form.is_active ? 'AKTİF' : 'PASİF'}</span>
    </div>
    <div class="emblem" aria-hidden="true">
      <div class="emblem-sun"><Sunburst size={150} /></div>
      <svg class="emblem-wedge" viewBox="0 0 120 60">
        <path d="M4 56 L116 4 L116 56 Z" fill="var(--signal)" />
      </svg>
    </div>
    <h1 class="display company-name">{form.name || 'Şirket'}</h1>
    <p class="mono-label vitrin-sub">Çalışma alanı profili: {profileLabel}</p>
  </header>

  <div class="profile-grid">
    <section class="panel" aria-label="Şirket bilgileri">
      <header class="panel-head">
        <h2 class="headline panel-title">Şirket bilgileri</h2>
        <span class="mono-label panel-tag">ŞİRKET HESABI</span>
      </header>
      <form class="form" onsubmit={save}>
        {#if loading}
          <p class="mono-meta">Yükleniyor…</p>
        {:else}
          {#if error}<Banner kind="error" title="Hata">{error}</Banner>{/if}
          {#if success}<Banner kind="success" title="Kaydedildi">{success}</Banner>{/if}

          <TextInput label="Şirket adı" bind:value={form.name} required disabled={!isAdmin} />
          <div class="grid-2">
            <TextInput label="Vergi no" bind:value={form.tax_number} disabled={!isAdmin} />
            <TextInput label="Telefon" bind:value={form.phone} />
          </div>
          <TextInput label="Şirket e-postası" type="email" bind:value={form.email} />
          <TextInput label="Adres" rows={3} bind:value={form.address} />

          <label class="switch-row">
            <input type="checkbox" bind:checked={form.is_active} disabled={!isAdmin} />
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
                <option value="hr">Yazılım İK (8 kategori)</option>
                <option value="student">Üniversite Gelen Kutusu (6 kategori)</option>
                <option value="custom">Özel Çalışma Alanı / Atölye (kendi şeritlerin)</option>
              </select>
              <p class="workspace-hint mono-meta">
                Değiştirip Kaydet'e basınca üst rozet, Kanban şeritleri ve filtreler anında yenilenir.
              </p>
            {:else}
              <p class="workspace-readonly">
                {form.workspace_profile === 'student'
                  ? 'Üniversite Gelen Kutusu'
                  : form.workspace_profile === 'custom'
                    ? 'Özel Çalışma Alanı / Atölye'
                    : 'Yazılım İK'}
                <span class="mono-meta">(yalnızca şirket yöneticisi değiştirebilir)</span>
              </p>
            {/if}
          </div>

          {#if !isAdmin}
            <p class="admin-hint mono-meta">
              Şirket adı, vergi no ve aktiflik yalnızca şirket yöneticisi tarafından değiştirilebilir.
            </p>
          {/if}
          <div class="form-actions">
            <Button type="submit" variant="primary" loading={saving}>Kaydet</Button>
          </div>
        {/if}
      </form>
    </section>

    <section class="panel" aria-label="Hesabım">
      <header class="panel-head">
        <h2 class="headline panel-title">Hesabım</h2>
        <span class="mono-label panel-tag">KULLANICI</span>
      </header>
      <div class="panel-body">
        {#if accountError}<Banner kind="error" title="Hata">{accountError}</Banner>{/if}
        {#if accountSuccess}<Banner kind="success" title="Güncellendi">{accountSuccess}</Banner>{/if}
        <form class="account-form" onsubmit={saveAccount}>
          <TextInput label="E-posta" bind:value={accountEmail} disabled />
          <div class="grid-2">
            <TextInput label="Ad" autocomplete="given-name" bind:value={accountForm.first_name} />
            <TextInput label="Soyad" autocomplete="family-name" bind:value={accountForm.last_name} />
          </div>
          <div class="form-actions">
            <Button type="submit" variant="ink" loading={accountBusy}>Bilgileri kaydet</Button>
          </div>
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
            minlength={8}
            required
          />
          <p class="mono-meta password-hint">En az 8 karakter; tahmin edilmesi güç bir parola seçin.</p>
          <TextInput
            label="Yeni parola (tekrar)"
            type="password"
            autocomplete="new-password"
            bind:value={passwordForm.confirm}
            required
          />
          <div class="form-actions">
            <Button type="submit" variant="ink" loading={passwordBusy}>Parolayı değiştir</Button>
          </div>
        </form>
      </div>
    </section>
  </div>
</div>

<style>
  .profile-shell {
    max-width: 1120px;
    margin: 0 auto;
    padding-bottom: var(--space-6);
  }

  .profile-hero {
    border: 1px solid var(--hairline);
    background: var(--card);
    border-bottom: 1px solid var(--hairline);
    text-align: center;
    padding: var(--space-4) var(--space-4) var(--space-5);
    margin-bottom: var(--space-4);
    position: relative;
  }

  .hero-meta {
    display: flex;
    justify-content: space-between;
    gap: var(--space-2);
    flex-wrap: wrap;
    color: var(--muted);
    margin-bottom: var(--space-4);
    text-align: left;
  }

  .emblem {
    background: var(--paper);
    border: var(--border);
    box-shadow: none;
    width: fit-content;
    margin: 0 auto var(--space-3);
    padding: 10px 22px 12px;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 2px;
  }

  .emblem-sun {
    animation: spin-slow 70s linear infinite;
    line-height: 0;
  }

  .emblem-wedge {
    width: 84px;
    height: auto;
    display: block;
  }

  .company-name {
    font-size: clamp(28px, 4vw, 38px);
    margin-top: var(--space-1);
    color: var(--ink);
    word-break: break-word;
  }

  .vitrin-sub {
    margin-top: var(--space-2);
    color: var(--muted);
  }

  .profile-grid {
    display: grid;
    grid-template-columns: minmax(0, 1.15fr) minmax(0, 0.85fr);
    gap: var(--space-4);
    align-items: stretch;
  }

  .panel {
    border: 1px solid var(--hairline);
    background: var(--card);
    min-width: 0;
  }

  .panel-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--space-3);
    border-bottom: var(--border);
    background: var(--paper);
    padding: var(--space-3) var(--space-4);
  }

  .panel-title {
    font-size: 20px;
    margin: 0;
  }

  .panel-tag {
    color: var(--muted);
  }

  .panel-body {
    padding: var(--space-4);
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
  }

  .form {
    padding: var(--space-4);
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
  }

  .grid-2 {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: var(--space-3);
  }

  .form-actions {
    display: flex;
    gap: var(--space-2);
    flex-wrap: wrap;
    margin-top: var(--space-2);
  }

  @media (max-width: 880px) {
    .profile-grid {
      grid-template-columns: 1fr;
    }
  }

  @media (max-width: 560px) {
    .grid-2 {
      grid-template-columns: 1fr;
    }

    .profile-hero {
      padding: 16px;
    }

    .emblem-sun :global(svg),
    .emblem :global(svg) {
      max-width: 100%;
    }

    .emblem {
      padding: 8px 16px;
    }

    .panel-head,
    .form,
    .panel-body {
      padding: 14px;
    }

    .form-actions :global(.btn) {
      flex: 1 1 100%;
    }
  }

  .switch-row {
    display: flex;
    align-items: center;
    gap: var(--space-3);
    min-height: 48px;
    cursor: pointer;
  }

  .workspace-block {
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
    border: var(--border);
    background: var(--paper);
    padding: var(--space-3);
    margin-bottom: var(--space-2);
    min-width: 0;
  }

  .workspace-block select {
    border: 1px solid var(--hairline);
    background: var(--card);
    color: var(--ink);
    border-radius: 0;
    min-height: 48px;
    padding: 0 var(--space-3);
    font-size: 15px;
    width: 100%;
    max-width: 100%;
    min-width: 0;
  }

  .workspace-hint,
  .workspace-readonly,
  .admin-hint {
    margin: 0;
    color: var(--muted);
  }

  .account-form {
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
    margin-bottom: var(--space-2);
  }

  .account-form:last-child {
    margin-bottom: 0;
  }

  .password-heading {
    margin-top: var(--space-3);
    padding-top: var(--space-4);
    border-top: var(--border);
    color: var(--muted);
  }

  .password-hint {
    margin: 0;
    color: var(--muted);
  }
</style>
