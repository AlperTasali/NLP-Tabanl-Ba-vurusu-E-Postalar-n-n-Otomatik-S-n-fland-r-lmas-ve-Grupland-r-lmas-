<script>
  import { page } from '$app/state';
  import { onDestroy, onMount, tick } from 'svelte';

  import Banner from '#lib/components/Banner.svelte';
  import BrandMark from '#lib/components/BrandMark.svelte';
  import Button from '#lib/components/Button.svelte';
  import CategoryIcon from '#lib/components/CategoryIcon.svelte';
  import { api } from '#lib/api.js';

  const ICON_BY_COLOR_KEY = {
    frontend: 'monitor',
    backend: 'server',
    mobile: 'mobile',
    data: 'database',
    devops: 'devops',
    qa: 'qa',
    uiux: 'uiux',
    network: 'network',
    exam: 'exam',
    assignment: 'assignment',
    career: 'career',
    club: 'club',
    admin: 'admin',
    noise: 'noise',
    unclassified: 'unknown',
  };

  const PRESETS = {
    student: [
      {
        label: 'Vize sorusu',
        subject: 'BIL 201 vize sınavı ne zaman?',
        body: 'Merhaba, vize sınavı tarihi belli oldu mu? A-201 salonunda olacağını duydum.',
      },
      {
        label: 'Hackathon',
        subject: 'Hackathon kayıtları açıldı mı?',
        body: '36 saatlik hackathon için takım arıyorum; kayıt linkini bilen var mı?',
      },
      {
        label: 'Staj duyurusu',
        subject: 'Yaz stajı başvurusu',
        body: 'Yaz stajı için başvuru formu ve istenen evrakları merak ediyorum.',
      },
      {
        label: 'Kampanya spamı',
        subject: 'Bu hafta sonu %40 indirim!',
        body: 'Tüm ürünlerde indirim var, kaçırmayın! Kod: HAFTA40.',
      },
    ],
    hr: [
      {
        label: 'Frontend',
        subject: 'Frontend Developer başvurusu',
        body: 'React, TypeScript ve CSS ile 3 yıl arayüz geliştirdim.',
      },
      {
        label: 'Backend',
        subject: 'Backend Developer başvurusu',
        body: 'Django ve PostgreSQL ile REST API geliştirdim.',
      },
      {
        label: 'Data',
        subject: 'Data Scientist başvurusu',
        body: 'Python, pandas ve makine öğrenmesi ile modeller eğittim.',
      },
      {
        label: 'DevOps',
        subject: 'DevOps Engineer başvurusu',
        body: 'Docker, Kubernetes ve CI/CD deneyimim var.',
      },
    ],
  };

  const token = $derived(page.url.searchParams.get('t') ?? '');

  // loading | closed | unavailable | ready | result
  let state = $state('loading');
  let info = $state(null);
  let form = $state({ sender_name: '', subject: '', body: '' });
  let error = $state('');
  let sending = $state(false);
  let result = $state(null);
  let sentSubject = $state('');
  let cooldown = $state(0);
  let cooldownTimer = null;

  let subjectEl = $state(null);
  let resultEl = $state(null);

  const presets = $derived(PRESETS[info?.profile === 'student' ? 'student' : 'hr']);

  const resultCategory = $derived.by(() => {
    const code = result?.predicted_category || '';
    const found = code ? (info?.categories ?? []).find((item) => item.code === code) : null;
    const colorKey = found?.color_key || 'unclassified';
    return {
      label: found?.label || 'Sınıflandırılmamış',
      colorKey,
      icon: ICON_BY_COLOR_KEY[colorKey] ?? 'unknown',
    };
  });

  async function loadInfo() {
    error = '';
    if (!token) {
      state = 'closed';
      return;
    }
    state = 'loading';
    try {
      info = await api.stand.info(token);
      state = 'ready';
    } catch (err) {
      state = err?.status === 404 ? 'closed' : 'unavailable';
    }
  }

  onMount(loadInfo);

  function applyPreset(preset) {
    form.subject = preset.subject;
    form.body = preset.body;
    error = '';
  }

  function formInput() {
    if (error) error = '';
  }

  function startCooldown(seconds = 5) {
    cooldown = seconds;
    clearInterval(cooldownTimer);
    cooldownTimer = setInterval(() => {
      cooldown -= 1;
      if (cooldown <= 0) {
        cooldown = 0;
        clearInterval(cooldownTimer);
        cooldownTimer = null;
      }
    }, 1000);
  }

  onDestroy(() => clearInterval(cooldownTimer));

  async function send(event) {
    event.preventDefault();
    if (sending || cooldown > 0 || state !== 'ready') return;

    const sender_name = form.sender_name.trim();
    const subject = form.subject.trim();
    const body = form.body.trim();

    if (!subject && !body) {
      error = 'Bir konu ya da kısa bir mesaj yaz.';
      subjectEl?.focus();
      return;
    }

    error = '';
    sending = true;
    try {
      result = await api.stand.submit(token, { sender_name, subject, body });
      sentSubject = subject || '(konusuz mesaj)';
      state = 'result';
      startCooldown();
      await tick();
      resultEl?.focus({ preventScroll: true });
    } catch (err) {
      if (err?.status === 404) {
        state = 'closed';
      } else if (err?.status === 429) {
        error = 'Çok hızlı gönderim yapıldı. Birkaç saniye bekleyip tekrar dene.';
      } else {
        error = err?.message || 'Mesaj gönderilemedi. Lütfen tekrar dene.';
      }
    } finally {
      sending = false;
    }
  }

  async function again() {
    if (cooldown > 0) return;
    form.subject = '';
    form.body = '';
    error = '';
    result = null;
    state = 'ready';
    await tick();
    subjectEl?.focus({ preventScroll: true });
  }
</script>

<svelte:head>
  <title>Mesajını Gönder — TASNİF</title>
  <meta
    name="description"
    content="Sergi standından büyük ekrana mesaj gönder: birkaç satır yaz, kartın anında ekranda belirsin."
  />
</svelte:head>

<div class="stand">
  <header class="stand-head">
    <a class="stand-brand" href="/" aria-label="TASNİF ana sayfa">
      <BrandMark size={30} />
      <span class="stand-brand-word">TASNİF</span>
    </a>
    <span class="eyebrow">
      <span class="kicker-sq" aria-hidden="true"></span>
      Sergi gönderimi
    </span>
    <h1 class="display stand-title">Mesajını Büyük Ekrana Gönder</h1>
    {#if info}
      <p class="mono-meta stand-sub">
        {info.company_name} · {info.profile === 'student' ? 'Öğrenci Postası' : 'Başvuru Duvarı'}
      </p>
    {/if}
  </header>

  {#if state === 'loading'}
    <section class="stand-card loading-card" role="status" aria-live="polite">
      <span class="loading-mark" aria-hidden="true"></span>
      <p class="mono-meta">Form hazırlanıyor…</p>
    </section>
  {:else if state === 'closed'}
    <section class="stand-card message-card">
      <span class="card-kicker mono-label">QR geçersiz</span>
      <h2 class="headline card-title">Sergi gönderimi şu an kapalı</h2>
      <p class="mono-meta card-copy">
        Bu QR kodun süresi dolmuş olabilir. Standın önündeki görevliden güncel QR’ı isteyebilirsin.
      </p>
      <div class="message-links">
        <a class="text-link" href="/discover">Alanını Bul’u dene</a>
        <a class="text-link" href="/">Ana sayfaya dön</a>
      </div>
    </section>
  {:else if state === 'unavailable'}
    <section class="stand-card message-card">
      <span class="card-kicker mono-label">Bağlantı yok</span>
      <h2 class="headline card-title">Şu an bağlanamadık</h2>
      <p class="mono-meta card-copy">
        İnternet bağlantını kontrol edip tekrar dene.
      </p>
      <Button type="button" variant="ink" onclick={loadInfo}>Tekrar Dene</Button>
    </section>
  {:else if state === 'ready'}
    <form class="stand-card stand-form" onsubmit={send} novalidate>
      <div class="form-intro">
        <span class="card-kicker mono-label">1–2 satır yeter</span>
        <p class="mono-meta form-desc">Yazdığın mesaj sergi ekranında bir kart olarak belirir.</p>
      </div>

      {#if error}
        <div class="form-error">
          <Banner kind="error" title="Kontrol et">{error}</Banner>
        </div>
      {/if}

      <label class="field-label mono-label" for="sender">
        Takma ad <span class="optional">(isteğe bağlı)</span>
      </label>
      <input
        id="sender"
        type="text"
        maxlength="60"
        autocomplete="nickname"
        bind:value={form.sender_name}
        placeholder="Sergi Ziyaretçisi"
        oninput={formInput}
      />

      <div class="preset-block">
        <span class="field-label mono-label">Hazır örnek</span>
        <div class="preset-row" role="group" aria-label="Hazır örnek mesajlar">
          {#each presets as preset}
            <button type="button" class="preset-chip" onclick={() => applyPreset(preset)}>
              {preset.label}
            </button>
          {/each}
        </div>
      </div>

      <label class="field-label mono-label" for="subject">Konu</label>
      <input
        id="subject"
        type="text"
        maxlength="200"
        bind:this={subjectEl}
        bind:value={form.subject}
        placeholder="Örn. Vize sınavı ne zaman?"
        oninput={formInput}
      />

      <label class="field-label mono-label" for="body">Mesaj</label>
      <textarea
        id="body"
        rows="3"
        maxlength="3000"
        bind:value={form.body}
        placeholder="2-3 satır yeterli…"
        oninput={formInput}
      ></textarea>

      <Button type="submit" variant="primary" loading={sending}>
        {sending ? 'Gönderiliyor…' : 'Büyük Ekrana Gönder'}
      </Button>
      <p class="privacy-note mono-meta">
        Takma adın ve mesajın sergi ekranında görünür; başka bir yere gönderilmez.
      </p>
    </form>
  {:else if state === 'result' && result}
    <section class="stand-card result-card" tabindex="-1" bind:this={resultEl} aria-live="polite">
      <span class="card-kicker result-kicker mono-label">Gönderildi · ekranda beliriyor</span>
      <h2 class="headline result-title">Kartın büyük ekranda!</h2>
      <p class="mono-meta result-copy">
        “{sentSubject}” şimdi sergi duvarında görünüyor. Gözünü ekrana çevirip kartını görebilirsin.
      </p>
      <div class="result-row">
        <span class="result-chip" data-cat={resultCategory.colorKey}>
          <CategoryIcon icon={resultCategory.icon} size={15} />
          <span>{resultCategory.label}</span>
        </span>
      </div>
      <Button type="button" variant="ink" disabled={cooldown > 0} onclick={again}>
        {cooldown > 0 ? `Bir Tane Daha Gönder (${cooldown})` : 'Bir Tane Daha Gönder'}
      </Button>
    </section>
  {/if}
</div>

<style>
  .stand {
    max-width: 540px;
    margin: 0 auto;
    padding: var(--space-4) 0 var(--space-7);
    display: flex;
    flex-direction: column;
    gap: var(--space-4);
    min-width: 0;
  }

  .stand-head {
    display: flex;
    flex-direction: column;
    gap: var(--space-1);
    min-width: 0;
  }

  .stand-brand {
    display: inline-flex;
    align-items: center;
    gap: var(--space-2);
    color: var(--ink);
    text-decoration: none;
    align-self: flex-start;
    margin-bottom: var(--space-2);
  }

  .stand-brand-word {
    font-weight: 900;
    font-stretch: 125%;
    letter-spacing: 0.08em;
    font-size: 18px;
  }

  .eyebrow {
    display: inline-flex;
    align-items: center;
    gap: var(--space-2);
    margin: 0;
    color: var(--signal-text);
    font-family: var(--font-mono);
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.07em;
    text-transform: uppercase;
  }

  .kicker-sq {
    width: 9px;
    height: 9px;
    background: var(--signal);
    display: inline-block;
    flex: 0 0 auto;
  }

  .stand-title {
    font-size: clamp(28px, 6vw, 36px);
    line-height: 1.08;
    margin: 0;
  }

  .stand-sub {
    color: var(--muted);
    margin: 0;
  }

  .stand-card {
    border: var(--border);
    background: var(--card);
    padding: var(--space-4);
    min-width: 0;
  }

  .loading-card {
    display: flex;
    align-items: center;
    gap: var(--space-3);
    min-height: 92px;
  }

  .loading-mark {
    width: 22px;
    height: 22px;
    flex: 0 0 auto;
    background: var(--signal);
    animation: loading-step 1.4s steps(4) infinite;
  }

  @keyframes loading-step {
    to {
      transform: rotate(360deg);
    }
  }

  .loading-card p {
    margin: 0;
    color: var(--muted);
  }

  .message-card {
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: var(--space-2);
    padding: var(--space-5) var(--space-4);
  }

  .card-kicker {
    color: var(--signal-text);
  }

  .card-title {
    font-size: 23px;
    margin: 0;
  }

  .card-copy {
    margin: 0;
    color: var(--muted);
    line-height: 1.55;
  }

  .message-links {
    display: flex;
    flex-wrap: wrap;
    gap: var(--space-2) var(--space-4);
    margin-top: var(--space-2);
  }

  .text-link {
    display: inline-flex;
    align-items: center;
    min-height: 44px;
    font-family: var(--font-mono);
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.04em;
    text-transform: uppercase;
  }

  .stand-form {
    display: flex;
    flex-direction: column;
    gap: var(--space-1);
  }

  .form-intro {
    margin-bottom: var(--space-2);
  }

  .form-desc {
    margin: 4px 0 0;
    color: var(--muted);
  }

  .form-error {
    margin-bottom: var(--space-2);
  }

  .field-label {
    display: block;
    color: var(--ink);
    margin-bottom: 6px;
  }

  .optional {
    color: var(--muted);
    font-weight: 500;
    text-transform: none;
    letter-spacing: 0;
  }

  .stand-form input,
  .stand-form textarea {
    width: 100%;
    max-width: 100%;
    border: 1px solid var(--hairline);
    border-radius: 0;
    background: var(--paper);
    color: var(--ink);
    min-height: 48px;
    padding: 11px 13px;
    font-size: 16px;
    line-height: 1.45;
    margin-bottom: var(--space-3);
    transition: border-color 0.12s ease;
  }

  .stand-form input:hover,
  .stand-form textarea:hover {
    border-color: var(--ink);
  }

  .stand-form input:focus,
  .stand-form textarea:focus {
    outline: none;
    border-color: var(--ink);
    box-shadow: 0 0 0 2px var(--paper), 0 0 0 4px var(--ink);
  }

  .stand-form input::placeholder,
  .stand-form textarea::placeholder {
    color: var(--muted);
    opacity: 0.82;
  }

  .stand-form textarea {
    resize: vertical;
    min-height: 96px;
  }

  .preset-block {
    margin-bottom: var(--space-3);
  }

  .preset-row {
    display: flex;
    flex-wrap: wrap;
    gap: var(--space-2);
  }

  .preset-chip {
    border: 1px solid var(--hairline);
    background: var(--paper);
    color: var(--ink);
    border-radius: 0;
    min-height: 44px;
    padding: 0 12px;
    font-family: var(--font-mono);
    font-size: 10.5px;
    font-weight: 600;
    letter-spacing: 0.03em;
    text-transform: uppercase;
    transition: border-color 0.12s ease, background-color 0.12s ease, color 0.12s ease;
  }

  .preset-chip:hover {
    border-color: var(--ink);
    background: var(--card);
  }

  .preset-chip:active {
    background: var(--ink);
    color: var(--paper);
  }

  .stand-form :global(.btn) {
    width: 100%;
    min-height: 52px;
  }

  .privacy-note {
    margin: var(--space-2) 0 0;
    color: var(--muted);
    font-size: 11px;
    line-height: 1.5;
  }

  .result-card {
    border-top: 8px solid var(--signal);
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: var(--space-2);
    animation: rise 0.35s var(--ease-out-expo, ease-out);
  }

  .result-card:focus {
    outline: none;
  }

  .result-kicker {
    color: var(--signal-text);
  }

  .result-title {
    font-size: 26px;
    margin: 0;
  }

  .result-copy {
    margin: 0 0 var(--space-1);
    color: var(--muted);
    line-height: 1.55;
    overflow-wrap: anywhere;
  }

  .result-row {
    display: flex;
    align-items: center;
    gap: var(--space-2);
    flex-wrap: wrap;
    margin-bottom: var(--space-2);
  }

  .result-chip {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 9px;
    border: 1px solid var(--cat-color-solid, var(--hairline));
    background: var(--cat-color-tint, var(--paper));
    color: var(--cat-color-text, var(--ink));
    font-family: var(--font-mono);
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.02em;
    line-height: 1.3;
  }

  .result-card :global(.btn) {
    width: 100%;
    min-height: 50px;
  }

  @media (max-width: 480px) {
    .stand {
      padding: var(--space-3) 0 var(--space-6);
    }

    .stand-card {
      padding: var(--space-3);
    }

    .stand-title {
      font-size: 28px;
    }

    .result-title {
      font-size: 23px;
    }
  }
</style>
