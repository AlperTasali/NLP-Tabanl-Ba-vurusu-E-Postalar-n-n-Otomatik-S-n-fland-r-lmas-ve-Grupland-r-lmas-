<script>
  import { goto } from '$app/navigation';

  import BrandMark from '#lib/components/BrandMark.svelte';
  import Button from '#lib/components/Button.svelte';
  import EyeGlyph from '#lib/components/EyeGlyph.svelte';
  import PosterEye from '#lib/components/PosterEye.svelte';
  import { DEMO_ACCOUNTS } from '#lib/demoAccounts.js';
  import { login, session } from '#lib/store.js';

  let demoBusy = $state('');
  let demoError = $state('');

  async function enterDemo(kind = 'hr') {
    if (demoBusy) return;
    demoBusy = kind;
    demoError = '';
    const creds = DEMO_ACCOUNTS[kind] ?? DEMO_ACCOUNTS.hr;
    try {
      await login(creds.email, creds.password);
      goto('/applications');
    } catch (err) {
      demoError = err.message || 'Demo girişi başarısız oldu. Lütfen tekrar deneyin.';
    } finally {
      demoBusy = '';
    }
  }

  const FLOW = [
    {
      no: '01',
      title: 'Gelen kutusu bağlanır',
      text: 'İK başvuruları, üniversite postası ya da kendi Atölye akışınız: her şirket kendi IMAP kutusunu bağlar.',
    },
    {
      no: '02',
      title: 'İçerik okunur',
      text: 'Konu, gövde ve PDF ekleri çıkarılıp birleştirilir; Türkçe ve İngilizce dil otomatik algılanır.',
    },
    {
      no: '03',
      title: 'Model sınıflandırır',
      text: 'Profilin modeli kategoriyi ve güven skorunu üretir; gerekçe terimleri ve karar izi görünür kalır.',
    },
    {
      no: '04',
      title: 'Kanbanda yönet',
      text: 'Kartları sürükleyin, durum verin, not ekleyin; Atölye profilinde her düzeltme modeli yeniden eğitir.',
    },
  ];
</script>

<svelte:head>
  <title>TASNİF — Posta kutusundan karta</title>
</svelte:head>

<div class="landing">
  {#if !$session.user}
    <header class="landing-bar">
      <a class="brand" href="/" aria-label="TASNİF ana sayfa">
        <BrandMark size={68} animated />
        <span class="brand-word">TASNİF</span>
      </a>
      <nav class="landing-nav" aria-label="Genel menü">
        <a class="nav-link" href="/discover">Alanını Bul</a>
        <a class="nav-link" href="/downloads/tasnif.apk?v=20261224" download>Android APK</a>
        <Button href="/login" variant="outline">Giriş yap</Button>
        <Button href="/register" variant="ink">Kayıt ol</Button>
      </nav>
    </header>
  {/if}

  <section class="hero">
    <div class="hero-copy reveal">
      <p class="mono-label kicker"><EyeGlyph size={14} /> Çok profilli e-posta gruplama</p>
      <h1 class="display hero-title">
        Posta kutundan<br />
        karta<span class="hero-dot">.</span>
      </h1>
      <p class="hero-sub">
        İK başvuruları, üniversite gelen kutunuz ya da kendi kategorileriniz: IMAP'ten çekilir,
        CV/PDF ekleri okunur, eğitilmiş modeller konuya göre gruplar. Siz yalnızca kartları yönetirsiniz.
      </p>
      {#if demoError}
        <p class="demo-error mono-meta" role="alert">{demoError}</p>
      {/if}
      <div class="hero-ctas">
        {#if $session.user}
          <Button variant="primary" onclick={() => goto('/applications')}>
            Başvurulara git
          </Button>
          <Button variant="outline" onclick={() => goto('/discover')}>Alanını Bul</Button>
        {:else}
          <Button variant="primary" loading={demoBusy === 'hr'} disabled={!!demoBusy} onclick={() => enterDemo('hr')} aria-label="İK panosunu aç">
            İK Panosu
          </Button>
          <Button variant="outline" loading={demoBusy === 'student'} disabled={!!demoBusy} onclick={() => enterDemo('student')} aria-label="Öğrenci panosunu aç">
            Öğrenci Panosu
          </Button>
          <Button variant="outline" loading={demoBusy === 'custom'} disabled={!!demoBusy} onclick={() => enterDemo('custom')} aria-label="Atölye panosunu aç">
            Atölye Panosu
          </Button>
        {/if}
      </div>
      <p class="mono-meta hero-note">
        Üç hazır demo: İK, Öğrenci ve Atölye panoları. Girişsiz denemek için:
        <a href="/discover">Alanını Bul →</a>
      </p>
    </div>

    <div class="hero-visual reveal" style="--d:120ms">
      <PosterEye />
    </div>
  </section>

  <section class="flow reveal" style="--d:80ms" aria-label="Nasıl çalışır">
    <h2 class="headline section-title">Dört adımda gerçekleşir</h2>
    <div class="flow-grid">
      {#each FLOW as step, i}
        <article class="flow-card reveal" style="--d:{i * 90}ms">
          <span class="flow-no">{step.no}</span>
          <h3 class="headline flow-name">{step.title}</h3>
          <p class="flow-text">{step.text}</p>
        </article>
      {/each}
    </div>
  </section>

  <section class="stats-band reveal" style="--d:80ms" aria-label="Öne çıkan sayılar">
    <div class="big-stat">
      <span class="display big-num">0,917</span>
      <span class="mono-label">Makro-F1 · gerçek test seti</span>
    </div>
    <div class="big-stat">
      <span class="display big-num">9.600</span>
      <span class="mono-label">eğitim örneği · 8 kategori</span>
    </div>
    <div class="big-stat">
      <span class="display big-num">3</span>
      <span class="mono-label">çalışma alanı · İK / Öğrenci / Atölye</span>
    </div>
    <div class="big-stat">
      <span class="display big-num">%77</span>
      <span class="mono-label">Türkçe CV doğruluğu (prob)</span>
    </div>
  </section>

  <p class="proof-line mono-meta reveal" style="--d:120ms">
    Üretim modeli, <a href="https://huggingface.co/datasets/lang-uk/recruitment-dataset-job-descriptions-english" target="_blank" rel="noreferrer">lang-uk iş ilanları</a>
    veri setinden 9.600 örnekle eğitilmiş TF-IDF + lojistik regresyondur; DistilBERT kıyası
    açık değerlendirme raporunda belgelenmiştir.
  </p>

  <footer class="landing-foot mono-meta">
    <span>© TASNİF</span>
    <span>tasnif.yilmazcs.xyz · Web + Android APK · Django + PostgreSQL + SvelteKit</span>
  </footer>
</div>

<style>
  .landing {
    max-width: 1280px;
    margin: 0 auto;
    padding: 0 0 40px;
  }

  .landing-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--space-4);
    padding: 16px 60px 16px 0;
    border-bottom: 1px solid var(--ink);
  }

  .brand {
    display: inline-flex;
    align-items: center;
    gap: var(--space-3);
    flex: 0 0 auto;
    color: var(--ink);
    text-decoration: none;
  }

  .brand :global(svg) {
    flex: 0 0 auto;
  }

  .brand-word {
    font-weight: 900;
    font-stretch: 125%;
    letter-spacing: 0.06em;
    font-size: 23px;
  }

  .landing-nav {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: flex-end;
    gap: var(--space-2) var(--space-5);
  }

  .nav-link {
    display: inline-flex;
    align-items: center;
    min-height: 44px;
    color: var(--muted);
    font-family: var(--font-mono);
    font-size: var(--text-md);
    font-weight: 600;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    text-decoration: none;
    border-bottom: 1px solid transparent;
    transition:
      color 0.12s ease,
      border-color 0.12s ease;
  }

  .nav-link:hover {
    color: var(--ink);
    border-bottom-color: var(--ink);
  }

  .landing-nav :global(.btn) {
    padding: 0 18px;
  }

  .hero {
    display: grid;
    grid-template-columns: minmax(0, 1.06fr) minmax(0, 0.94fr);
    gap: clamp(24px, 4vw, 56px);
    align-items: center;
    padding: var(--space-7) 0 var(--space-6);
  }

  .kicker {
    display: inline-flex;
    align-items: center;
    gap: var(--space-2);
    margin: 0 0 var(--space-3);
    color: var(--muted);
    font-size: var(--text-xs);
  }

  .hero-title {
    margin: 0 0 var(--space-4);
    font-size: clamp(42px, 5.9vw, 76px);
    letter-spacing: 0.005em;
    line-height: 0.98;
  }

  .hero-dot {
    color: var(--signal);
  }

  .hero-sub {
    max-width: 50ch;
    margin: 0 0 var(--space-4);
    color: var(--muted);
    font-size: var(--text-base);
    line-height: 1.6;
  }

  .demo-error {
    margin: 0 0 var(--space-3);
    padding: var(--space-2) var(--space-3);
    border: 2px solid var(--error-text);
    background: var(--error-bg);
    color: var(--error-text);
    font-size: var(--text-sm);
  }

  .hero-ctas {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--space-3);
  }

  .hero-note {
    margin: var(--space-3) 0 0;
    color: var(--muted);
    font-size: var(--text-xs);
    line-height: 1.6;
  }

  .hero-note a {
    font-weight: 600;
  }

  .hero-visual {
    width: 100%;
    max-width: 620px;
    justify-self: end;
  }

  .flow {
    margin-bottom: var(--space-6);
  }

  .section-title {
    margin-bottom: var(--space-3);
    font-size: 24px;
  }

  .flow-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: var(--space-3);
  }

  .flow-card {
    padding: var(--space-4);
    border: 1px solid var(--hairline);
    background: var(--card);
    transition: border-color 0.12s ease;
  }

  .flow-card:hover {
    border-color: var(--ink);
  }

  .flow-no {
    display: block;
    margin-bottom: var(--space-2);
    color: var(--muted);
    font-family: var(--font-mono);
    font-size: var(--text-lg);
    font-weight: 600;
    line-height: 1;
    letter-spacing: 0.02em;
  }

  .flow-name {
    margin-bottom: var(--space-1);
    font-size: var(--text-lg);
  }

  .flow-text {
    margin: 0;
    color: var(--muted);
    font-size: var(--text-base);
    line-height: 1.6;
  }

  .stats-band {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: var(--space-4);
    margin-bottom: var(--space-4);
    padding: var(--space-4);
    border: 1px solid var(--hairline);
    border-top: 2px solid var(--ink);
    background: var(--card);
  }

  .big-stat {
    display: flex;
    flex-direction: column;
    gap: var(--space-1);
  }

  .big-stat .mono-label {
    color: var(--muted);
  }

  .big-num {
    font-size: var(--text-xl);
    line-height: 1;
  }

  .proof-line {
    margin: 0 0 var(--space-6);
    color: var(--muted);
    font-size: var(--text-xs);
    line-height: 1.6;
  }

  .proof-line a {
    color: var(--signal-text);
    font-weight: 600;
  }

  .landing-foot {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    gap: var(--space-3);
    padding-top: var(--space-3);
    border-top: 1px solid var(--hairline);
    color: var(--muted);
    font-size: var(--text-xs);
  }

  @media (max-width: 1100px) {
    .flow-grid,
    .stats-band {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }
  }

  @media (max-width: 960px) {
    .hero {
      grid-template-columns: 1fr;
      padding-top: var(--space-6);
    }

    .hero-visual {
      justify-self: start;
      max-width: 640px;
    }
  }

  @media (max-width: 720px) {
    .landing-bar {
      flex-direction: column;
      align-items: flex-start;
      gap: var(--space-2);
      padding: var(--space-3) 56px var(--space-3) 0;
    }

    .landing-bar .brand :global(svg) {
      width: 56px;
      height: 56px;
    }

    .brand-word {
      font-size: 21px;
    }

    .landing-nav {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      justify-content: stretch;
      justify-items: stretch;
      gap: var(--space-2) var(--space-3);
      width: 100%;
    }

    .nav-link {
      justify-content: flex-start;
      font-size: var(--text-sm);
    }

    .landing-nav :global(.btn) {
      width: 100%;
      padding: 0 14px;
    }

    .hero {
      padding: var(--space-6) 0 var(--space-5);
    }

    .section-title {
      font-size: 22px;
    }
  }

  @media (max-width: 560px) {
    .flow-grid,
    .stats-band {
      grid-template-columns: 1fr;
    }

    .hero-ctas {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }

    .hero-ctas :global(.btn) {
      width: 100%;
      padding: 0 var(--space-2);
    }

    .hero-ctas :global(.btn:last-child:nth-child(odd)) {
      grid-column: 1 / -1;
    }
  }
</style>
