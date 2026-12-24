<script>
  import { goto } from '$app/navigation';

  import Banner from '#lib/components/Banner.svelte';
  import BrandMark from '#lib/components/BrandMark.svelte';
  import Button from '#lib/components/Button.svelte';
  import TextInput from '#lib/components/TextInput.svelte';
  import { register } from '#lib/store.js';

  let form = $state({
    email: '',
    password: '',
    first_name: '',
    last_name: '',
    company_name: '',
  });
  let fieldErrors = $state({});
  let formError = $state('');
  let loading = $state(false);

  function clientValidate() {
    const errors = {};
    if (!/^\S+@\S+\.\S+$/.test(form.email)) errors.email = 'Geçerli bir e-posta girin.';
    if (form.password.length < 8) errors.password = 'Şifre en az 8 karakter olmalı.';
    if (!form.company_name.trim()) errors.company_name = 'Şirket adı zorunludur.';
    return errors;
  }

  async function handleSubmit(event) {
    event.preventDefault();
    formError = '';
    fieldErrors = clientValidate();
    if (Object.keys(fieldErrors).length) return;

    loading = true;
    try {
      await register({
        email: form.email.trim(),
        password: form.password,
        first_name: form.first_name.trim(),
        last_name: form.last_name.trim(),
        company_name: form.company_name.trim(),
      });
      goto('/applications');
    } catch (err) {
      if (err.data && typeof err.data === 'object') {
        fieldErrors = Object.fromEntries(
          Object.entries(err.data).map(([k, v]) => [k, Array.isArray(v) ? v.join(' ') : String(v)]),
        );
      }
      formError = err.message || 'Kayıt oluşturulamadı.';
    } finally {
      loading = false;
    }
  }
</script>

<svelte:head>
  <title>Kayıt ol — TASNİF</title>
</svelte:head>

<a class="back-link mono-label" href="/">← Ana sayfaya dön</a>
<div class="reg-wrap">
  <div class="reg-brand">
    <a class="reg-brand-link" href="/" aria-label="TASNİF ana sayfa">
      <BrandMark size={40} animated />
      <span class="brand-word">TASNİF</span>
    </a>
    <span class="mono-label reg-tag">Yeni çalışma alanı</span>
  </div>
  <h1 class="headline page-title">Hesap oluştur</h1>
  <p class="page-sub">Şirketin için ayrı bir çalışma alanı açılır. Başvurular yalnızca senin şirketine görünür.</p>

  <form class="form" onsubmit={handleSubmit}>
    {#if formError}
      <Banner kind="error" title="Kayıt başarısız">{formError}</Banner>
    {/if}

    <TextInput
      label="Ad"
      autocomplete="given-name"
      bind:value={form.first_name}
      error={fieldErrors.first_name ?? ''}
    />
    <TextInput
      label="Soyad"
      autocomplete="family-name"
      bind:value={form.last_name}
      error={fieldErrors.last_name ?? ''}
    />
    <TextInput
      label="E-posta"
      type="email"
      autocomplete="email"
      placeholder="ornek@sirket.com"
      bind:value={form.email}
      error={fieldErrors.email ?? ''}
      required
    />
    <TextInput
      label="Şifre"
      type="password"
      autocomplete="new-password"
      bind:value={form.password}
      error={fieldErrors.password ?? ''}
      required
    />
    <TextInput
      label="Şirket adı"
      autocomplete="organization"
      placeholder="Örn. ABC Teknoloji A.Ş."
      bind:value={form.company_name}
      error={fieldErrors.company_name ?? ''}
      required
    />

    <Button type="submit" loading={loading} variant="primary">Kayıt ol</Button>

    <p class="footer-line">
      Hesabın var mı?
      <a href="/login">Giriş yap</a>
    </p>
  </form>
</div>

<style>
  .back-link {
    display: inline-flex;
    align-items: center;
    min-height: 36px;
    margin-bottom: 10px;
    color: var(--muted);
    text-decoration: none;
  }

  .back-link:hover {
    color: var(--ink);
    text-decoration: underline;
    text-underline-offset: 3px;
  }

  .reg-brand {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--space-3);
    padding-bottom: var(--space-4);
    margin-bottom: var(--space-4);
    border-bottom: var(--border);
  }

  .reg-brand-link {
    display: inline-flex;
    align-items: center;
    gap: var(--space-2);
    color: var(--ink);
    text-decoration: none;
  }

  .brand-word {
    font-weight: 900;
    font-stretch: 125%;
    letter-spacing: 0.08em;
    font-size: 18px;
  }

  .reg-tag {
    color: var(--muted);
  }

  .page-title {
    font-size: 28px;
    font-stretch: 115%;
  }

  .page-sub {
    color: var(--muted);
    margin: var(--space-2) 0 var(--space-5);
  }

  .reg-wrap {
    border: var(--border);
    background: var(--card);
    padding: var(--space-5) var(--space-4);
  }

  .form {
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
  }

  .footer-line {
    margin-top: var(--space-4);
    text-align: center;
    color: var(--muted);
  }

  .footer-line a {
    font-weight: 700;
    color: var(--signal-text);
  }
</style>
