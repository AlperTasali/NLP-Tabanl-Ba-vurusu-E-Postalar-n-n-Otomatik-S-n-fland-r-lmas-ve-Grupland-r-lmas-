<script>
  import { onMount } from 'svelte';

  import Banner from '#lib/components/Banner.svelte';
  import Button from '#lib/components/Button.svelte';
  import Sunburst from '#lib/components/Sunburst.svelte';
  import TextInput from '#lib/components/TextInput.svelte';
  import { api } from '#lib/api.js';
  import { session } from '#lib/store.js';

  let form = $state({
    name: '',
    tax_number: '',
    email: '',
    phone: '',
    address: '',
    is_active: true,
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
      };
    } catch (err) {
      error = err.message || 'Şirket bilgileri yüklenemedi.';
    } finally {
      loading = false;
    }
  });

  async function save(event) {
    event.preventDefault();
    const companyId = $session.user?.company;
    if (!companyId) return;
    saving = true;
    error = '';
    success = '';
    try {
      const data = await api.company.update(companyId, form);
      form.name = data.name;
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

      <Button type="submit" variant="primary" loading={saving}>Kaydet</Button>
    {/if}
  </form>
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
</style>
