<script>
  import { goto } from '$app/navigation';

  import BrandMark from '#lib/components/BrandMark.svelte';
  import Button from '#lib/components/Button.svelte';
  import CategoryChip from '#lib/components/CategoryChip.svelte';
  import PosterEye from '#lib/components/PosterEye.svelte';
  import { login, session } from '#lib/store.js';

  let demoBusy = $state(false);
  let demoError = $state('');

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

  const PREVIEW = [
    {
      key: 'frontend',
      label: 'Frontend',
      cards: [
        { subject: 'Frontend Developer başvurusu', who: 'Zeynep Kaya', conf: '%95' },
        { subject: 'React geliştirici ilanı', who: 'React ekibi', conf: '%88' },
        { subject: 'Arayüz geliştirici stajı', who: 'Deniz Arslan', conf: '%86' },
      ],
    },
    {
      key: 'backend',
      label: 'Backend',
      cards: [
        { subject: 'Backend Developer başvurusu', who: 'Mert Demir', conf: '%95' },
        { subject: 'Django API geliştiricisi', who: 'Mert Demir', conf: '%91' },
        { subject: 'Python backend stajı', who: 'Selin Koç', conf: '%87' },
      ],
    },
    {
      key: 'data',
      label: 'Data',
      cards: [
        { subject: 'Veri bilimci başvurusu', who: 'Elif Şahin', conf: '%93' },
        { subject: 'Makine öğrenmesi stajı', who: 'Can Aydın', conf: '%89' },
        { subject: 'Veri görselleştirme analizi', who: 'Selin Koç', conf: '%92' },
      ],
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
        <BrandMark size={28} />
        <span class="brand-word">TASNİF</span>
      </a>
      <nav class="landing-nav" aria-label="Genel menü">
        <a class="nav-link" href="/discover">Alanını Bul</a>
        <a class="nav-link" href="/downloads/tasnif.apk" download>Android APK</a>
        <a class="nav-link" href="/login">Giriş yap</a>
        <a class="nav-link nav-cta" href="/register">Kayıt ol</a>
      </nav>
    </header>
  {/if}

  <section class="hero">
    <div class="hero-copy reveal">
      <p class="mono-label kicker"><span class="kicker-sq" aria-hidden="true"></span> Çok profilli e-posta gruplama</p>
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
          <Button variant="primary" loading={demoBusy} onclick={() => enterDemo('hr')} aria-label="İK panosunu aç">
            İK Panosu
          </Button>
          <Button variant="outline" loading={demoBusy} onclick={() => enterDemo('student')} aria-label="Öğrenci panosunu aç">
            Öğrenci Panosu
          </Button>
          <Button variant="outline" loading={demoBusy} onclick={() => enterDemo('custom')} aria-label="Atölye panosunu aç">
            Atölye Panosu
          </Button>
        {/if}
      </div>
      <p class="mono-meta hero-note">
        Üç demo dolu: İK · 15 CV, Öğrenci · 17 mail, Atölye · 10 mail. Girişsiz denemek için:
        <a href="/discover">Alanını Bul →</a>
      </p>
    </div>

    <div class="hero-visual reveal" style="--d:120ms">
      <PosterEye />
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
    padding: 0 0 var(--space-7);
  }

  .landing-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--space-4);
    padding: var(--space-4) 64px var(--space-4) 0;
    border-bottom: var(--border);
  }

  .brand {
    display: inline-flex;
    align-items: center;
    gap: var(--space-2);
    color: var(--ink);
    text-decoration: none;
  }

  .brand :global(svg) {
    flex: 0 0 auto;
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
    flex-wrap: wrap;
    justify-content: flex-end;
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

  .nav-cta {
    border: var(--border);
    background: var(--ink);
    color: var(--paper);
    padding: 8px 12px;
    min-height: 40px;
    display: inline-flex;
    align-items: center;
    transition: background-color 0.12s ease, color 0.12s ease;
  }

  .nav-cta:hover {
    background: var(--signal);
    border-color: var(--ink);
    color: #fff;
    text-decoration: none;
  }

  .hero {
    display: grid;
    grid-template-columns: minmax(0, 1.04fr) minmax(0, 0.96fr);
    gap: clamp(28px, 5vw, 64px);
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
    font-size: clamp(46px, 7.4vw, 88px);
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
    align-items: center;
  }

  .hero-ctas :global(.btn-ghost) {
    padding-left: 0;
  }

  .hero-note {
    color: var(--muted);
    margin: var(--space-3) 0 0;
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

  .marquee {
    background: var(--ink);
    color: var(--paper);
    border: var(--border);
    overflow: hidden;
    padding: var(--space-3) 0;
    margin-bottom: var(--space-7);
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
    margin-bottom: var(--space-7);
  }

  .flow-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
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
    margin-bottom: var(--space-7);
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
    flex: 1 0 230px;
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
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: var(--space-4);
    border: var(--border);
    border-top: 8px solid var(--signal);
    background: var(--card);
    padding: var(--space-5) var(--space-4);
    margin-bottom: var(--space-4);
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

  @media (max-width: 1100px) {
    .flow-grid {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }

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
      padding-right: 0;
      gap: var(--space-2);
    }

    .landing-nav {
      justify-content: flex-start;
      gap: var(--space-3);
    }

    .preview-lane {
      grid-template-columns: 1fr;
    }

    .preview-lane-name {
      border-right: 0;
      border-bottom: var(--border);
    }
  }

  @media (max-width: 560px) {
    .flow-grid,
    .stats-band {
      grid-template-columns: 1fr;
    }

    .big-num {
      font-size: 36px;
    }

    .section-title {
      font-size: 26px;
    }
  }
</style>
