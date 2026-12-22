<script>
  import { goto } from '$app/navigation';
  import { onMount } from 'svelte';

  import Button from '#lib/components/Button.svelte';
  import CategoryChip from '#lib/components/CategoryChip.svelte';
  import Sunburst from '#lib/components/Sunburst.svelte';
  import { login, session } from '#lib/store.js';

  let demoBusy = $state(false);
  let demoError = $state('');

  onMount(() => {
    // Giris yapmis kullanici da landing'i gorebilir; otomatik yonlendirme yok.
  });

  async function enterDemo(kind = 'hr') {
    demoBusy = true;
    demoError = '';
    const credentials =
      kind === 'student'
        ? { email: 'ogrenci@demo.test', password: 'OgrenciDemo123!' }
        : kind === 'custom'
          ? { email: 'atolye@demo.test', password: 'AtolyeDemo123!' }
          : { email: 'demo@basvuru.test', password: 'GucluParola123!' };
    try {
      await login(credentials.email, credentials.password);
      goto('/applications');
    } catch {
      demoError = 'Demo girişi başarısız. Önce kayıt olup kendi hesabınızı açın.';
    } finally {
      demoBusy = false;
    }
  }

  const FLOW = [
    {
      no: '01',
      title: 'Mail gelir',
      text: 'Adayların CV e-postaları IMAP ile kutunuzdan çekilir — her şirket kendi posta kutusunu bağlar.',
    },
    {
      no: '02',
      title: 'CV okunur',
      text: 'Ek PDF\'in metni çıkarılır, konu+gövdeyle birleştirilir ve temizlenir.',
    },
    {
      no: '03',
      title: 'Model sınıflandırır',
      text: 'Gerçek iş ilanı verisiyle eğitilmiş model kategoriyi ve güven skorunu üretir; gerekçe terimleri görünür.',
    },
    {
      no: '04',
      title: 'Kanbanda yönet',
      text: 'Kartları sürükleyerek düzeltin, durum verin, not ekleyin — her adım geçmişe yazılır.',
    },
  ];

  const PREVIEW = [
    {
      key: 'frontend',
      label: 'Frontend',
      cards: [
        { subject: 'Frontend Developer başvurusu', who: 'Zeynep Kaya', conf: '%95' },
        { subject: 'React geliştirici ilanı', who: 'React ekibi', conf: '%88' },
      ],
    },
    {
      key: 'backend',
      label: 'Backend',
      cards: [
        { subject: 'Backend Developer başvurusu', who: 'Mert Demir', conf: '%95' },
        { subject: 'Django API geliştiricisi', who: 'Mert Demir', conf: '%91' },
      ],
    },
    {
      key: 'data',
      label: 'Data',
      cards: [
        { subject: 'Veri bilimci başvurusu', who: 'Elif Şahin', conf: '%93' },
      ],
    },
  ];
</script>

<svelte:head>
  <title>TASNİF — Posta kutusundan karta</title>
</svelte:head>

<div class="landing">
  <header class="landing-bar">
    <span class="brand">
      <span class="brand-mark" aria-hidden="true"></span>
      <span class="brand-word">TASNİF</span>
    </span>
    <nav class="landing-nav">
      <a class="nav-link" href="/discover">Alanını Bul</a>
      <a class="nav-link" href="/downloads/basvuru.apk" download>Android APK</a>
      <a class="nav-link" href="/login">Giriş yap</a>
      <a class="nav-link" href="/register">Kayıt ol</a>
    </nav>
  </header>

  <section class="hero">
    <div class="hero-copy reveal">
      <p class="mono-label kicker"><span class="kicker-sq" aria-hidden="true"></span> Çok profilli e-posta gruplama</p>
      <h1 class="display hero-title">
        Posta kutundan<br />
        karta<span class="hero-dot">.</span>
      </h1>
      <p class="hero-sub">
        İK başvuruları, üniversite gelen kutunuz ya da herhangi bir e-posta
        akışı: IMAP'ten çekilir, CV/PDF ekleri okunur, eğitilmiş modeller
        konuya göre gruplar. Siz yalnızca kartları yönetirsiniz.
      </p>
      {#if demoError}
        <p class="demo-error mono-meta" role="alert">{demoError}</p>
      {/if}
      <div class="hero-ctas">
        {#if $session.user}
          <Button variant="primary" onclick={() => goto('/applications')}>
            Başvurulara git
          </Button>
        {:else}
          <Button variant="primary" loading={demoBusy} onclick={() => enterDemo('hr')}>
            İK Panosunu Aç
          </Button>
          <Button variant="outline" loading={demoBusy} onclick={() => enterDemo('student')}>
            Öğrenci Panosunu Aç
          </Button>
          <Button variant="outline" loading={demoBusy} onclick={() => enterDemo('custom')}>
            Atölye Panosunu Aç
          </Button>
          <Button variant="ghost" onclick={() => goto('/discover')}>Alanını Bul →</Button>
        {/if}
      </div>
      <p class="mono-meta hero-note">İki demo hazır: İK (15 gerçek CV başvurusu) ve Öğrenci Gelen Kutusu (17 üniversite maili). Girişsiz denemek için: Alanını Bul.</p>
    </div>

    <div class="hero-visual reveal" style="--d:120ms" aria-hidden="true">
      <div class="hero-panel">
        <div class="sunburst-wrap">
          <Sunburst size={190} />
        </div>
        <svg class="wedge" viewBox="0 0 120 60" aria-hidden="true">
          <path d="M4 56 L116 4 L116 56 Z" fill="var(--signal)" />
        </svg>
        <div class="hero-mini-stats mono-meta">
          <span>IMAP · PDF PARSER</span>
          <span>SINIFLANDIRMA · KANBAN</span>
        </div>
      </div>
    </div>
  </section>

  <div class="marquee" aria-hidden="true">
    <div class="marquee-track">
      {#each [0, 1] as copy}
        <span class="marquee-chunk">
          IMAP SENKRON + PDF METİN ÇIKARMA + MAKİNE ÖĞRENMESİ SINIFLANDIRMA + KANBAN + TÜRKÇE/İNGİLİZCE + AUDIT İZİ +&nbsp;
        </span>
      {/each}
    </div>
  </div>

  <section class="flow reveal" style="--d:80ms" aria-label="Nasıl çalışır">
    <h2 class="headline section-title">Dört adımda gerçekleşir</h2>
    <div class="flow-grid">
      {#each FLOW as step, i}
        <article class="flow-card reveal" style="--d:{i * 90}ms">
          <span class="display flow-no">{step.no}</span>
          <h3 class="headline flow-name">{step.title}</h3>
          <p class="flow-text">{step.text}</p>
        </article>
      {/each}
    </div>
  </section>

  <section class="preview reveal" style="--d:80ms" aria-label="Ürün önizlemesi">
    <h2 class="headline section-title">Kanban şeritleri</h2>
    <div class="preview-board">
      {#each PREVIEW as lane (lane.key)}
        <div class="preview-lane lane-{lane.key}">
          <span class="preview-lane-name mono-label">{lane.label}</span>
          <div class="preview-cards">
            {#each lane.cards as card}
              <div class="preview-card">
                <CategoryChip categoryValue={lane.key === 'frontend' ? 'Frontend Developer' : lane.key === 'backend' ? 'Backend Developer' : 'Data Scientist'} small />
                <span class="preview-subject">{card.subject}</span>
                <span class="preview-meta mono-meta">{card.who} · güven {card.conf}</span>
              </div>
            {/each}
          </div>
        </div>
      {/each}
    </div>
  </section>

  <section class="stats-band reveal" style="--d:80ms" aria-label="Öne çıkan sayılar">
    <div class="big-stat">
      <span class="display big-num">0.917</span>
      <span class="mono-label">Makro-F1 (gerçek test seti)</span>
    </div>
    <div class="big-stat">
      <span class="display big-num">9.600</span>
      <span class="mono-label">eğitim örneği</span>
    </div>
    <div class="big-stat">
      <span class="display big-num">8</span>
      <span class="mono-label">yazılım kategorisi</span>
    </div>
    <div class="big-stat">
      <span class="display big-num">%77</span>
      <span class="mono-label">Türkçe CV doğruluğu (prob)</span>
    </div>
  </section>

  <p class="proof-line mono-meta reveal" style="--d:120ms">
    Model, <a href="https://huggingface.co/datasets/lang-uk/recruitment-dataset-job-descriptions-english" target="_blank" rel="noreferrer">lang-uk iş ilanları</a>
    veri setiyle eğitildi; alternatif transformer kıyası
    <code>ml/EVALUATION.json</code> içinde belgelenmiştir.
  </p>

  <footer class="landing-foot mono-meta">
    <span>TASNİF</span>
    <span>Django + PostgreSQL · SvelteKit + Capacitor · IMAP/GreenMail demo</span>
  </footer>
</div>

<style>
  .landing {
    max-width: none;
    margin: 0 auto;
    padding: 0 0 var(--space-7);
  }

  .landing-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: var(--space-4) 0;
    border-bottom: var(--border);
  }

  .brand {
    display: inline-flex;
    align-items: center;
    gap: var(--space-2);
  }

  .brand-mark {
    width: 22px;
    height: 22px;
    background: var(--signal);
    border: 2px solid var(--ink);
    display: inline-block;
  }

  .brand-word {
    font-weight: 900;
    font-stretch: 125%;
    letter-spacing: 0.08em;
    font-size: 18px;
  }

  .landing-nav {
    display: flex;
    gap: var(--space-4);
    align-items: center;
  }

  .nav-link {
    font-family: var(--font-mono);
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: var(--ink);
    text-decoration: none;
    padding: var(--space-2) 0;
  }

  .nav-link:hover {
    color: var(--signal-text);
    text-decoration: underline;
    text-decoration-thickness: 2px;
    text-underline-offset: 4px;
  }

  .hero {
    display: grid;
    grid-template-columns: 1.3fr 0.7fr;
    gap: var(--space-6);
    align-items: center;
    padding: var(--space-7) 0 var(--space-6);
  }

  .kicker {
    display: inline-flex;
    align-items: center;
    gap: var(--space-2);
    color: var(--signal-text);
    margin: 0 0 var(--space-4);
  }

  .kicker-sq {
    width: 12px;
    height: 12px;
    background: var(--signal);
    border: 2px solid var(--ink);
    display: inline-block;
  }

  .hero-title {
    font-size: clamp(44px, 8vw, 84px);
    line-height: 0.98;
    margin: 0 0 var(--space-4);
  }

  .hero-dot {
    color: var(--signal);
  }

  .hero-sub {
    font-size: 18px;
    line-height: 1.55;
    max-width: 52ch;
    margin: 0 0 var(--space-5);
  }

  .demo-error {
    color: var(--error-text);
    border: 2px solid var(--error-text);
    background: var(--error-bg);
    padding: var(--space-2) var(--space-3);
    margin: 0 0 var(--space-3);
  }

  .hero-ctas {
    display: flex;
    gap: var(--space-3);
    flex-wrap: wrap;
  }

  .hero-note {
    color: var(--muted);
    margin-top: var(--space-3);
  }

  .hero-panel {
    background: var(--navy);
    border: var(--border);
    box-shadow: 10px 10px 0 var(--hard-shadow);
    padding: var(--space-6) var(--space-4);
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: var(--space-4);
    position: relative;
    overflow: hidden;
  }

  .sunburst-wrap {
    animation: spin-slow 70s linear infinite;
  }

  .wedge {
    width: 150px;
    height: auto;
  }

  .hero-mini-stats {
    display: flex;
    flex-direction: column;
    gap: 4px;
    color: var(--brass);
    text-align: center;
    letter-spacing: 0.08em;
  }

  .marquee {
    background: var(--ink);
    color: var(--paper);
    border: var(--border);
    overflow: hidden;
    padding: var(--space-3) 0;
    margin-bottom: var(--space-6);
  }

  .marquee-track {
    display: flex;
    width: max-content;
    animation: marquee-x 26s linear infinite;
    font-family: var(--font-mono);
    font-size: 13px;
    font-weight: 600;
    letter-spacing: 0.08em;
    white-space: nowrap;
  }

  /* WCAG 2.2.2: hareketli içerik hover/odakta durur */
  .marquee:hover .marquee-track,
  .marquee:focus-within .marquee-track {
    animation-play-state: paused;
  }

  .section-title {
    font-size: 30px;
    font-stretch: 115%;
    margin-bottom: var(--space-4);
  }

  .flow {
    margin-bottom: var(--space-6);
  }

  .flow-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
    gap: var(--space-3);
  }

  .flow-card {
    border: var(--border);
    background: var(--card);
    padding: var(--space-4);
    transition:
      transform 0.14s var(--ease-out-expo),
      box-shadow 0.14s var(--ease-out-expo);
  }

  .flow-card:hover {
    transform: translate(-2px, -2px);
    box-shadow: 5px 5px 0 var(--hard-shadow);
  }

  .flow-no {
    font-size: 34px;
    color: var(--signal);
    display: block;
    line-height: 1;
    margin-bottom: var(--space-2);
  }

  .flow-name {
    font-size: 19px;
    margin-bottom: var(--space-2);
  }

  .flow-text {
    margin: 0;
    color: var(--muted);
    line-height: 1.55;
  }

  .preview {
    margin-bottom: var(--space-6);
  }

  .preview-board {
    border: var(--border);
    box-shadow: 8px 8px 0 var(--hard-shadow);
    background: var(--card);
    display: flex;
    flex-direction: column;
  }

  .preview-lane {
    display: grid;
    grid-template-columns: 150px 1fr;
    border-bottom: 1px solid var(--hairline);
  }

  .preview-lane:last-child {
    border-bottom: 0;
  }

  .preview-lane-name {
    padding: var(--space-3);
    border-right: var(--border);
    display: flex;
    align-items: flex-start;
  }

  .lane-frontend .preview-lane-name {
    background: var(--cat-frontend-tint);
    color: var(--cat-frontend-text);
  }
  .lane-backend .preview-lane-name {
    background: var(--cat-backend-tint);
    color: var(--cat-backend-text);
  }
  .lane-data .preview-lane-name {
    background: var(--cat-data-tint);
    color: var(--cat-data-text);
  }

  .preview-cards {
    display: flex;
    gap: var(--space-3);
    padding: var(--space-3);
    overflow-x: auto;
  }

  .preview-card {
    flex: 0 0 230px;
    border: var(--border);
    background: var(--paper);
    padding: var(--space-3);
    display: flex;
    flex-direction: column;
    gap: 6px;
    align-items: flex-start;
  }

  .preview-subject {
    font-weight: 600;
  }

  .preview-meta {
    color: var(--muted);
  }

  .stats-band {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
    gap: var(--space-4);
    border: var(--border);
    border-top: 8px solid var(--signal);
    background: var(--card);
    padding: var(--space-5) var(--space-4);
    margin-bottom: var(--space-5);
  }

  .big-stat {
    display: flex;
    flex-direction: column;
    gap: 2px;
  }

  .big-num {
    font-size: 42px;
    line-height: 1;
  }

  .proof-line {
    color: var(--muted);
    margin: 0 0 var(--space-6);
    line-height: 1.6;
  }

  .proof-line a {
    color: var(--signal-text);
    font-weight: 600;
  }

  .landing-foot {
    border-top: var(--border);
    padding-top: var(--space-3);
    display: flex;
    justify-content: space-between;
    gap: var(--space-3);
    flex-wrap: wrap;
    color: var(--muted);
  }

  @media (max-width: 860px) {
    .hero {
      grid-template-columns: 1fr;
      padding-top: var(--space-5);
    }

    .preview-lane {
      grid-template-columns: 1fr;
    }

    .preview-lane-name {
      border-right: 0;
      border-bottom: var(--border);
    }
  }
</style>
