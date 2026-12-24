<script>
  import { goto } from '$app/navigation';

  import Banner from '#lib/components/Banner.svelte';
  import BrandMark from '#lib/components/BrandMark.svelte';
  import Button from '#lib/components/Button.svelte';
  import TextInput from '#lib/components/TextInput.svelte';
  import { login } from '#lib/store.js';

  let email = $state('');
  let password = $state('');
  let error = $state('');
  let loading = $state(false);
  let quickBusy = $state('');

  async function quickLogin(kind) {
    if (loading || quickBusy) return;
    const creds =
      kind === 'student'
        ? { email: 'ogrenci@demo.test', password: 'OgrenciDemo123!' }
        : kind === 'custom'
          ? { email: 'atolye@demo.test', password: 'AtolyeDemo123!' }
          : { email: 'demo@basvuru.test', password: 'GucluParola123!' };
    email = creds.email;
    password = creds.password;
    error = '';
    quickBusy = kind;
    try {
      await login(creds.email, creds.password);
      goto('/applications');
    } catch (err) {
      error = err.message || 'Giriş yapılamadı.';
    } finally {
      quickBusy = '';
    }
  }

  async function handleSubmit(event) {
    event.preventDefault();
    if (loading || quickBusy) return;
    error = '';
    loading = true;
    try {
      await login(email.trim(), password);
      goto('/applications');
    } catch (err) {
      error = err.message || 'Giriş yapılamadı.';
    } finally {
      loading = false;
    }
  }
</script>

<svelte:head>
  <title>Giriş yap — TASNİF</title>
</svelte:head>

<a class="back-link mono-label" href="/">← Ana sayfaya dön</a>
<div class="login-wrap">
  <section class="hero">
    <a class="hero-link" href="/" aria-label="TASNİF ana sayfa">
      <BrandMark size={84} animated />
      <h1 class="display hero-title">TASNİF</h1>
      <p class="hero-sub mono-label">Çok profilli e-posta gruplama · İK · Öğrenci · Atölye</p>
    </a>
  </section>

  <form class="form" onsubmit={handleSubmit}>
    <h2 class="headline form-title">Tekrar hoş geldin</h2>
    <p class="form-sub">Başvuruları yönetmek için hesabına giriş yap.</p>

    {#if error}
      <Banner kind="error" title="Giriş başarısız">{error}</Banner>
    {/if}

    <TextInput
      label="E-posta"
      type="email"
      autocomplete="email"
      placeholder="ornek@sirket.com"
      bind:value={email}
      required
    />
    <TextInput
      label="Şifre"
      type="password"
      autocomplete="current-password"
      bind:value={password}
      required
    />

    <Button type="submit" loading={loading} variant="primary">
      Giriş yap
    </Button>

    <div class="demo-block">
      <span class="mono-label demo-label">Hızlı demo girişi</span>
      <div class="demo-row" aria-label="Hızlı demo girişleri">
        <Button variant="outline" loading={quickBusy === 'hr'} disabled={loading || !!quickBusy} onclick={() => quickLogin('hr')}>İK</Button>
        <Button variant="outline" loading={quickBusy === 'student'} disabled={loading || !!quickBusy} onclick={() => quickLogin('student')}>Öğrenci</Button>
        <Button variant="outline" loading={quickBusy === 'custom'} disabled={loading || !!quickBusy} onclick={() => quickLogin('custom')}>Atölye</Button>
      </div>
    </div>

    <p class="footer-line">
      Hesabın yok mu?
      <a href="/register">Kayıt ol</a>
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

  .login-wrap {
    border: var(--border);
    background: var(--card);
  }

  .hero {
    background: var(--paper);
    color: var(--ink);
    text-align: center;
    padding: var(--space-6) var(--space-4) var(--space-5);
    border-bottom: var(--border);
    position: relative;
    overflow: hidden;
  }

  .hero-link {
    display: flex;
    flex-direction: column;
    align-items: center;
    color: var(--ink);
    text-decoration: none;
  }

  .hero-link :global(svg) {
    filter: none;
  }

  .hero-title {
    font-size: 44px;
    margin-top: var(--space-3);
    color: var(--ink);
  }

  .hero-sub {
    margin: var(--space-2) 0 0;
    color: var(--muted);
    line-height: 1.5;
  }
  .login-wrap { border: 1px solid var(--hairline); }

  .form {
    padding: var(--space-5) var(--space-4) var(--space-6);
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
  }

  .form-title {
    font-size: 24px;
  }

  .form-sub {
    margin: 0 0 var(--space-3);
    color: var(--muted);
  }

  .demo-block {
    margin-top: var(--space-2);
    display: flex;
    flex-direction: column;
    gap: var(--space-1);
  }

  .demo-label {
    color: var(--muted);
  }

  .demo-row {
    display: flex;
    gap: var(--space-2);
  }

  .demo-row :global(.btn) {
    flex: 1;
    padding: 0 var(--space-2);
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
