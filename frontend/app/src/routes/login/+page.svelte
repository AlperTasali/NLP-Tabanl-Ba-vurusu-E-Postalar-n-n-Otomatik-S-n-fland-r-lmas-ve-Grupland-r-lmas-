<script>
  import { goto } from '$app/navigation';

  import Banner from '#lib/components/Banner.svelte';
  import Button from '#lib/components/Button.svelte';
  import Sunburst from '#lib/components/Sunburst.svelte';
  import TextInput from '#lib/components/TextInput.svelte';
  import { login } from '#lib/store.js';

  let email = $state('');
  let password = $state('');
  let error = $state('');
  let loading = $state(false);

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
    <Sunburst size={200} />
    <h1 class="vitrin-title hero-title">Uygulama Adı</h1>
    <p class="hero-sub mono-label">İş başvurusu e-postaları · Otomatik sınıflandırma</p>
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
    background: var(--navy);
    color: var(--paper);
    text-align: center;
    padding: var(--space-6) var(--space-4) var(--space-5);
    border-bottom: var(--border);
    position: relative;
    overflow: hidden;
  }

  .hero-title {
    font-size: 30px;
    margin-top: var(--space-3);
    color: var(--paper);
  }

  .hero-sub {
    margin-top: var(--space-2);
    color: var(--brass);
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
