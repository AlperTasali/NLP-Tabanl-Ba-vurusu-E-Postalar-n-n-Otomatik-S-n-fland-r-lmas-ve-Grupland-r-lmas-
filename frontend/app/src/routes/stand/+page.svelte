<script>
  import { page } from '$app/state';
  import { onDestroy, onMount } from 'svelte';

  import Banner from '#lib/components/Banner.svelte';
  import BrandMark from '#lib/components/BrandMark.svelte';
  import Button from '#lib/components/Button.svelte';
  import CategoryChip from '#lib/components/CategoryChip.svelte';
  import { api } from '#lib/api.js';
  import { formatPercent } from '#lib/tr.js';

  const token = $derived(page.url.searchParams.get('t') ?? '');

  const PRESETS = {
    student: [
      { label: 'Vize sorusu', subject: 'BIL 201 vize sınavı ne zaman?', body: 'Merhaba, vize sınavı tarihi belli oldu mu? A-201 salonunda olacağını duydum.' },
      { label: 'Hackathon', subject: 'Hackathon kayıtları açıldı mı?', body: '36 saatlik hackathon için takım arıyorum; kayıt linkini bilen var mı?' },
      { label: 'Staj duyurusu', subject: 'Yaz stajı başvurusu', body: 'Yaz stajı için başvuru formu ve istenen evrakları merak ediyorum.' },
      { label: 'Kampanya spamı', subject: 'Bu hafta sonu %40 indirim!', body: 'Tüm ürünlerde indirim var, kaçırmayın! Kod: HAFTA40.' },
    ],
    hr: [
      { label: 'Frontend', subject: 'Frontend Developer başvurusu', body: 'React, TypeScript ve CSS ile 3 yıl arayüz geliştirdim.' },
      { label: 'Backend', subject: 'Backend Developer başvurusu', body: 'Django ve PostgreSQL ile REST API geliştirdim.' },
      { label: 'Data', subject: 'Data Scientist başvurusu', body: 'Python, pandas ve makine öğrenmesi ile modeller eğittim.' },
      { label: 'DevOps', subject: 'DevOps Engineer başvurusu', body: 'Docker, Kubernetes ve CI/CD deneyimim var.' },
    ],
  };

  let state = $state('loading'); // loading | closed | ready | result
  let info = $state(null);
  let form = $state({ sender_name: '', subject: '', body: '' });
  let error = $state('');
  let sending = $state(false);
  let result = $state(null);
  let cooldown = $state(0);
  let cooldownTimer = null;

  const presets = $derived(PRESETS[info?.profile === 'student' ? 'student' : 'hr']);

  onMount(async () => {
    if (!token) {
      state = 'closed';
      return;
    }
    try {
      info = await api.stand.info(token);
      state = 'ready';
    } catch {
      state = 'closed';
    }
  });

  function applyPreset(preset) {
    form.subject = preset.subject;
    form.body = preset.body;
    error = '';
  }

  function startCooldown() {
    cooldown = 5;
    clearInterval(cooldownTimer);
    cooldownTimer = setInterval(() => {
      cooldown -= 1;
      if (cooldown <= 0) clearInterval(cooldownTimer);
    }, 1000);
  }

  onDestroy(() => clearInterval(cooldownTimer));

  async function send(event) {
    event.preventDefault();
    if (cooldown > 0) return; // spam koruması: 5 sn bekleme
    error = '';
    sending = true;
    try {
      result = await api.stand.submit(token, {
        sender_name: form.sender_name.trim(),
        subject: form.subject.trim(),
        body: form.body.trim(),
      });
      state = 'result';
      startCooldown();
    } catch (err) {
      error = err.message || 'Mesaj gönderilemedi.';
    } finally {
      sending = false;
    }
  }

  function again() {
    form = { sender_name: form.sender_name, subject: '', body: '' };
    result = null;
    state = 'ready';
  }
</script>

<svelte:head>
  <title>Stant Gönderimi — TASNİF</title>
</svelte:head>

<div class="stand">
  <header class="stand-head">
    <a class="stand-brand" href="/" aria-label="TASNİF ana sayfa">
      <BrandMark size={30} />
      <span class="stand-brand-word">TASNİF</span>
    </a>
    <span class="mono-label">Sergi gönderimi</span>
    <h1 class="display stand-title">Mesajını Büyük Ekrana Gönder</h1>
    {#if info}
      <p class="mono-meta stand-sub">
        {info.company_name} · {info.profile === 'student' ? 'Öğrenci Gelen Kutusu' : 'İK Başvuruları'} modu
      </p>
    {/if}
  </header>

  {#if state === 'loading'}
    <p class="mono-meta loading">Yükleniyor…</p>
  {:else if state === 'closed'}
    <section class="closed-card">
      <BrandMark size={44} />
      <h2 class="headline">Sergi gönderimi şu an kapalı</h2>
      <p class="mono-meta">
        QR kodu güncel olmayabilir. Standın önündeki görevliden yeni QR isteyebilirsin.
      </p>
      <a href="/">Ana sayfaya dön</a>
    </section>
  {:else if state === 'ready'}
    <form class="stand-form" onsubmit={send}>
      {#if error}<Banner kind="error" title="Hata">{error}</Banner>{/if}

      <label class="mono-label" for="sender">Takma ad (opsiyonel)</label>
      <input id="sender" maxlength="60" bind:value={form.sender_name} placeholder="Sergi Ziyaretçisi" />

      <span class="mono-label">Hazır örnekler</span>
      <div class="preset-row">
        {#each presets as preset}
          <button type="button" class="preset-chip" onclick={() => applyPreset(preset)}>
            {preset.label}
          </button>
        {/each}
      </div>

      <label class="mono-label" for="subject">Konu</label>
      <input id="subject" maxlength="200" bind:value={form.subject} placeholder="Örn. Vize sınavı ne zaman?" />

      <label class="mono-label" for="body">Mesaj</label>
      <textarea id="body" rows="3" maxlength="3000" bind:value={form.body} placeholder="2-3 satır yeterli…"></textarea>

      <Button type="submit" variant="primary" loading={sending}>Büyük Ekrana Gönder</Button>
    </form>
  {:else if state === 'result' && result}
    <section class="result-card">
      <span class="mono-label result-kicker">Gönderildi · ekranda beliriyor</span>
      <div class="result-row">
        <CategoryChip categoryValue={result.predicted_category} />
        <span class="mono-meta">güven: {formatPercent(result.confidence_score)}</span>
      </div>
      <p class="mono-meta adapter">{result.adapter_used}</p>
      <p class="headline result-cta">Şimdi büyük ekrana bak!</p>
      <Button variant="ink" disabled={cooldown > 0} onclick={again}>
        {cooldown > 0 ? `Bir Tane Daha Gönder (${cooldown})` : 'Bir Tane Daha Gönder'}
      </Button>
    </section>
  {/if}
</div>

<style>
  .stand {
    max-width: 520px;
    margin: 0 auto;
    padding: var(--space-5) var(--space-4) var(--space-7);
    display: flex;
    flex-direction: column;
    gap: var(--space-4);
  }

  .stand-head {
    display: flex;
    flex-direction: column;
    gap: var(--space-1);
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

  .stand-title {
    font-size: 32px;
    line-height: 1.08;
  }

  .stand-sub {
    color: var(--muted);
    margin: 0;
  }

  .loading {
    color: var(--muted);
  }

  .closed-card {
    border: var(--border);
    background: var(--card);
    padding: var(--space-6) var(--space-4);
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
    align-items: flex-start;
  }

  .closed-card p {
    color: var(--muted);
    margin: 0;
  }

  .closed-card a {
    font-weight: 700;
  }

  .stand-form {
    border: var(--border);
    background: var(--card);
    padding: var(--space-4);
    display: flex;
    flex-direction: column;
    gap: var(--space-1);
  }

  .stand-form input,
  .stand-form textarea {
    width: 100%;
    max-width: 100%;
    border: var(--border);
    background: var(--paper);
    color: var(--ink);
    border-radius: 0;
    min-height: 48px;
    padding: var(--space-2) var(--space-3);
    font-size: 16px;
    margin-bottom: var(--space-2);
  }

  .stand-form input:focus,
  .stand-form textarea:focus {
    outline: 2px solid var(--ink);
    outline-offset: 2px;
  }

  .stand-form input::placeholder,
  .stand-form textarea::placeholder {
    color: var(--muted);
    opacity: 0.85;
  }

  .stand-form textarea {
    resize: vertical;
    line-height: 1.5;
  }

  .preset-row {
    display: flex;
    flex-wrap: wrap;
    gap: var(--space-2);
    margin-bottom: var(--space-3);
  }

  .preset-chip {
    border: 2px solid var(--ink);
    background: var(--paper);
    color: var(--ink);
    border-radius: 0;
    min-height: 44px;
    padding: 0 var(--space-2);
    font-family: var(--font-mono);
    font-size: 10.5px;
    font-weight: 600;
    letter-spacing: 0.03em;
    text-transform: uppercase;
    transition:
      transform 0.12s var(--ease-out-expo),
      box-shadow 0.12s var(--ease-out-expo),
      background-color 0.12s ease,
      color 0.12s ease;
  }

  .preset-chip:hover {
    background: var(--ink);
    color: var(--paper);
    box-shadow: 3px 3px 0 var(--hard-shadow);
    transform: translate(-1px, -1px);
  }

  .preset-chip:active {
    transform: translate(2px, 2px);
    box-shadow: none;
  }

  .result-card {
    border: var(--border);
    border-top: 8px solid var(--signal);
    background: var(--card);
    padding: var(--space-4);
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
    animation: rise 0.35s var(--ease-out-expo, ease-out);
  }

  .result-kicker {
    color: var(--signal-text);
  }

  .result-row {
    display: flex;
    align-items: center;
    gap: var(--space-2);
    flex-wrap: wrap;
  }

  .adapter {
    color: var(--muted);
    margin: 0;
  }

  .result-cta {
    font-size: 20px;
    margin: var(--space-1) 0 var(--space-2);
  }

  @media (max-width: 390px) {
    .stand {
      padding: var(--space-3) var(--space-2) var(--space-6);
    }

    .stand-title {
      font-size: 26px;
    }
  }
</style>
