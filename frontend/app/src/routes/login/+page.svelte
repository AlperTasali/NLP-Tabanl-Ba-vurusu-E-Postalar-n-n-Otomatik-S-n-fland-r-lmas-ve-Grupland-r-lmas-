<script>
  import { goto } from '$app/navigation';

  import Banner from '#lib/components/Banner.svelte';
  import Button from '#lib/components/Button.svelte';
  import TextInput from '#lib/components/TextInput.svelte';
  import { login } from '#lib/store.js';

  let email = $state('');
  let password = $state('');
  let error = $state('');
  let loading = $state(false);

  async function quickLogin(kind) {
    const creds =
      kind === 'student'
        ? { email: 'ogrenci@demo.test', password: 'OgrenciDemo123!' }
        : kind === 'custom'
          ? { email: 'atolye@demo.test', password: 'AtolyeDemo123!' }
          : { email: 'demo@basvuru.test', password: 'GucluParola123!' };
    email = creds.email;
    password = creds.password;
    error = '';
    loading = true;
    try {
      await login(creds.email, creds.password);
      goto('/applications');
    } catch (err) {
      error = err.message || 'Giriş yapılamadı.';
    } finally {
      loading = false;
    }
  }

  async function handleSubmit(event) {
    event.preventDefault();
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

<div class="login-wrap">
  <section class="hero">
    <svg class="hero-emblem" viewBox="0 0 120 80" aria-hidden="true">
      <g fill="none" stroke="currentColor" stroke-width="2">
        <circle cx="60" cy="40" r="34" />
        <circle cx="60" cy="40" r="26" />
        <circle cx="60" cy="40" r="18" />
        <circle cx="60" cy="40" r="10" />
      </g>
      <polygon points="60,40 118,6 118,74" fill="var(--signal)" />
      <rect x="8" y="8" width="16" height="16" fill="var(--ink)" />
      <rect x="8" y="56" width="16" height="16" fill="var(--brass)" />
    </svg>
    <h1 class="display hero-title">TASNİF</h1>
    <p class="hero-sub mono-label">Çok profilli e-posta gruplama · İK · Öğrenci · Atölye</p>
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

    <div class="demo-row" aria-label="Hızlı demo girişleri">
      <Button variant="outline" onclick={() => quickLogin('hr')}>İK</Button>
      <Button variant="outline" onclick={() => quickLogin('student')}>Öğrenci</Button>
      <Button variant="outline" onclick={() => quickLogin('custom')}>Atölye</Button>
    </div>

    <p class="footer-line">
      Hesabın yok mu?
      <a href="/register">Kayıt ol</a>
    </p>
  </form>
</div>

<style>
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

  .hero-emblem {
    width: 120px;
    height: 80px;
    display: block;
    margin: 0 auto;
    color: var(--ink);
  }

  .hero-title {
    font-size: 44px;
    margin-top: var(--space-3);
    color: var(--ink);
  }

  .hero-sub {
    margin-top: var(--space-2);
    color: var(--muted);
  }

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

  .demo-row {
    display: flex;
    gap: var(--space-2);
    margin-top: var(--space-2);
  }

  .demo-row :global(.btn) {
    flex: 1;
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
