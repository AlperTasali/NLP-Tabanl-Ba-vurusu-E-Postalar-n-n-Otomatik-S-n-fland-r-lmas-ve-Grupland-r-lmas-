<script>
  import Banner from '#lib/components/Banner.svelte';
  import Button from '#lib/components/Button.svelte';
  import CategoryChip from '#lib/components/CategoryChip.svelte';
  import CategoryIcon from '#lib/components/CategoryIcon.svelte';
  import { api } from '#lib/api.js';
  import { categoryMeta } from '#lib/categories.js';
  import { formatPercent } from '#lib/tr.js';

  const PRESETS = [
    {
      label: 'Arayüz & Tasarım',
      text: 'Figma ile arayüz tasarlamayı, CSS ve HTML ile sayfa kurmayı seviyorum; kullanıcı deneyimi ilgimi çekiyor.',
    },
    {
      label: 'Veri & Yapay Zeka',
      text: 'Python ile veri analizi yaptım, pandas kullandım ve makine öğrenmesi modelleri eğitmek istiyorum.',
    },
    {
      label: 'Sunucu & Otomasyon',
      text: 'Linux sunucularla uğraşmayı, Docker ve otomatik dağıtım kurmayı seviyorum; backend servisleri yazdım.',
    },
    {
      label: 'Mobil Uygulama',
      text: 'Mobil uygulama geliştirmek istiyorum; REST API tükettim ve Flutter ile küçük bir uygulama yaptım.',
    },
    {
      label: 'Backend & Algoritma',
      text: 'Django ile API yazdım, veritabanı tasarladım ve algoritma problemleri çözmeyi seviyorum.',
    },
  ];

  let text = $state('');
  let displayName = $state('');
  let file = $state(null);
  let fileName = $state('');
  let loading = $state(false);
  let error = $state('');
  let result = $state(null);
  let copied = $state(false);

  function applyPreset(preset) {
    text = preset.text;
    error = '';
  }

  function handleFile(event) {
    const selected = event.target.files?.[0] ?? null;
    file = selected;
    fileName = selected?.name ?? '';
  }

  function clearFile() {
    file = null;
    fileName = '';
  }

  async function analyze(event) {
    event.preventDefault();
    error = '';
    copied = false;
    if (!text.trim() && !file) {
      error = 'Birkaç cümle yaz veya PDF CV yükle.';
      return;
    }
    loading = true;
    try {
      result = await api.discover.analyze(text.trim(), file);
    } catch (err) {
      error = err.message || 'Analiz yapılamadı.';
      result = null;
    } finally {
      loading = false;
    }
  }

  function retry() {
    result = null;
    error = '';
  }

  function summaryText() {
    if (!result) return '';
    const top = (result.top_matches ?? [])
      .map((m) => `${m.category} ${Math.round(m.score * 100)}%`)
      .join(', ');
    const skills = (result.recommended_skills ?? []).join(', ');
    return [
      `Alan Analizi: ${result.predicted_category || 'Keşif Modunda'} — ${result.archetype?.title ?? ''}`,
      `Güven: ${formatPercent(result.confidence_score)}`,
      top ? `İlk 3 yatkınlık: ${top}` : null,
      skills ? `Sıradaki 3 beceri: ${skills}` : null,
      `Model: ${result.adapter_used}`,
    ]
      .filter(Boolean)
      .join('\n');
  }

  function wrapText(ctx, text, x, y, maxWidth, lineHeight) {
    const words = String(text).split(/\s+/);
    let line = '';
    let cursorY = y;
    for (const word of words) {
      const candidate = line ? `${line} ${word}` : word;
      if (ctx.measureText(candidate).width > maxWidth && line) {
        ctx.fillText(line, x, cursorY);
        line = word;
        cursorY += lineHeight;
      } else {
        line = candidate;
      }
    }
    if (line) ctx.fillText(line, x, cursorY);
    return cursorY;
  }

  // 1080x1350 paylaşılabilir karne: saf HTML5 Canvas, harici kütüphane yok
  async function downloadReport() {
    if (!result) return;
    await document.fonts.ready;

    const W = 1080;
    const H = 1350;
    const canvas = document.createElement('canvas');
    canvas.id = 'report-canvas';
    canvas.style.display = 'none';
    canvas.width = W;
    canvas.height = H;
    document.getElementById('report-canvas')?.remove();
    document.body.appendChild(canvas);
    const ctx = canvas.getContext('2d');

    const css = getComputedStyle(document.documentElement);
    const v = (name, fallback) => css.getPropertyValue(name).trim() || fallback;
    const paper = v('--paper', '#F4F0E6');
    const ink = v('--ink', '#171410');
    const signal = v('--signal', '#D92B1F');
    const muted = v('--muted', '#5C5546');

    // Zemin + çerçeve
    ctx.fillStyle = paper;
    ctx.fillRect(0, 0, W, H);
    ctx.strokeStyle = ink;
    ctx.lineWidth = 16;
    ctx.strokeRect(8, 8, W - 16, H - 16);

    // Üst bant
    ctx.fillStyle = ink;
    ctx.fillRect(24, 24, W - 48, 160);
    ctx.fillStyle = paper;
    ctx.font = '600 42px "IBM Plex Mono"';
    ctx.fillText('TASNİF // ALANINI BUL', 64, 118);
    if (displayName.trim()) {
      ctx.fillStyle = signal;
      ctx.font = '600 34px "IBM Plex Mono"';
      const nameLabel = `${displayName.trim().toLocaleUpperCase('tr-TR')} // ${(result.archetype?.title ?? '').toLocaleUpperCase('tr-TR')}`;
      ctx.fillText(nameLabel.slice(0, 48), 64, 162);
    }

    // Etiket
    ctx.fillStyle = signal;
    ctx.font = '600 30px "IBM Plex Mono"';
    ctx.fillText('ALAN ANALİZİ KARNESİ', 64, 260);

    // Arketip unvanı
    ctx.fillStyle = ink;
    ctx.font = '900 92px Archivo';
    let y = wrapText(ctx, result.archetype?.title ?? '', 64, 380, W - 128, 104);

    // Ana kategori + güven
    y += 80;
    ctx.font = '600 40px "IBM Plex Mono"';
    ctx.fillStyle = muted;
    ctx.fillText(
      `${result.predicted_category || 'Sınıflandırılmamış'} · GÜVEN ${formatPercent(result.confidence_score)}`,
      64,
      y,
    );

    // İlk 3 yatkınlık çubuğu
    y += 80;
    ctx.fillStyle = ink;
    ctx.font = '600 26px "IBM Plex Mono"';
    ctx.fillText('İLK 3 YATKINLIK', 64, y);
    y += 34;
    for (const [index, match] of (result.top_matches ?? []).entries()) {
      const meta = categoryMeta(match.category);
      const color = v(`--cat-${meta.key}-solid`, ink);
      ctx.fillStyle = ink;
      ctx.font = '500 28px "IBM Plex Mono"';
      ctx.fillText(`${index + 1}. ${match.category}`, 64, y + 26);
      ctx.strokeStyle = ink;
      ctx.lineWidth = 3;
      ctx.strokeRect(64, y + 40, W - 260, 34);
      ctx.fillStyle = color;
      ctx.fillRect(66, y + 42, Math.max(6, (W - 264) * match.score), 30);
      ctx.fillStyle = ink;
      ctx.font = '500 26px "IBM Plex Mono"';
      ctx.fillText(formatPercent(match.score), W - 180, y + 66);
      y += 96;
    }

    // Sıradaki 3 beceri
    y += 40;
    ctx.fillStyle = ink;
    ctx.font = '600 26px "IBM Plex Mono"';
    ctx.fillText('SIRADAKİ 3 BECERİ', 64, y);
    y += 30;
    let chipX = 64;
    for (const skill of result.recommended_skills ?? []) {
      const label = skill.toLocaleUpperCase('tr-TR');
      ctx.font = '600 30px "IBM Plex Mono"';
      const width = ctx.measureText(label).width + 44;
      ctx.fillStyle = '#FCFAF4';
      ctx.fillRect(chipX, y, width, 58);
      ctx.strokeStyle = ink;
      ctx.lineWidth = 3;
      ctx.strokeRect(chipX, y, width, 58);
      ctx.fillStyle = ink;
      ctx.fillText(label, chipX + 22, y + 40);
      chipX += width + 18;
    }

    // Mini proje satırı (alt banttan önce)
    if (result.archetype?.mini_project) {
      ctx.fillStyle = ink;
      ctx.font = '600 24px "IBM Plex Mono"';
      ctx.fillText('BU HAFTA YAPABİLECEĞİN MİNİ PROJE', 64, H - 268);
      ctx.font = '500 25px Archivo';
      const miniText = result.archetype.mini_project;
      wrapText(
        ctx,
        miniText.length > 118 ? `${miniText.slice(0, 117)}…` : miniText,
        64,
        H - 234,
        W - 128,
        32,
      );
    }

    // Alt bilgi şeridi
    ctx.fillStyle = ink;
    ctx.fillRect(24, H - 150, W - 48, 126);
    ctx.fillStyle = paper;
    ctx.font = '500 32px "IBM Plex Mono"';
    ctx.fillText('tasnif.yilmazcs.xyz/discover', 64, H - 92);
    ctx.font = '500 24px "IBM Plex Mono"';
    ctx.fillText(`Model: ${result.adapter_used ?? '-'}`, 64, H - 52);

    canvas.toBlob((blob) => {
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'alanini-bul.png';
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 30000);
    }, 'image/png');
  }

  async function copyResult() {
    const summary = summaryText();
    try {
      if (navigator.share) {
        await navigator.share({ title: 'Alanını Bul', text: summary });
      } else {
        await navigator.clipboard.writeText(summary);
        copied = true;
        setTimeout(() => (copied = false), 1800);
      }
    } catch {
      copied = false;
    }
  }
</script>

<svelte:head>
  <title>Alanını Bul — TASNİF</title>
</svelte:head>

<div class="discover">
  <header class="page-head">
    <p class="mono-label kicker"><span class="kicker-sq" aria-hidden="true"></span> Giriş gerekmez · 20 saniye</p>
    <h1 class="display page-title">Alanını Bul</h1>
    <p class="page-sub">
      İlgi alanlarını, bildiğin teknolojileri veya sevdiğin dersleri 2 cümleyle yaz
      — ya da CV PDF'ini bırak.
    </p>
  </header>

  <form class="form-card" onsubmit={analyze}>
    <label class="mono-label" for="discover-name">Adın / takma adın (opsiyonel, karnede görünür)</label>
    <input
      id="discover-name"
      type="text"
      maxlength="40"
      bind:value={displayName}
      placeholder="Örn. Yılmaz"
    />

    <label class="mono-label" for="discover-text">2 cümleyle kendin</label>
    <textarea
      id="discover-text"
      rows={5}
      bind:value={text}
      maxlength="15000"
      placeholder="Örn. Python ile veri analizi yaptım, görselleştirmeyi seviyorum. Makine öğrenmesi ilgimi çekiyor."
    ></textarea>

    <span class="mono-label preset-title">Hızlı doldur</span>
    <div class="preset-row">
      {#each PRESETS as preset}
        <button type="button" class="preset-chip" onclick={() => applyPreset(preset)}>
          {preset.label}
        </button>
      {/each}
    </div>

    <div class="file-row">
      <label class="file-btn">
        <span class="mono-label">PDF CV (opsiyonel)</span>
        <input type="file" accept="application/pdf,.pdf" onchange={handleFile} />
      </label>
      {#if fileName}
        <span class="file-name mono-meta">{fileName}</span>
        <button type="button" class="file-clear" onclick={clearFile} aria-label="Dosyayı kaldır">×</button>
      {/if}
    </div>

    {#if error}
      <Banner kind="error" title="Hata">{error}</Banner>
    {/if}

    <Button type="submit" variant="primary" loading={loading}>Analiz Et</Button>
  </form>

  {#if result}
    <article class="result-card" aria-label="Alan analizi sonucu">
      <div class="result-head">
        <span class="mono-label">Analiz karnesi</span>
        <span class="result-lang mono-meta">dil: {result.language}</span>
      </div>

      <h2 class="display result-category">
        {result.predicted_category || 'Sınıflandırılmamış'}
      </h2>
      <p class="headline result-archetype">{result.archetype.title}</p>
      <p class="result-summary">{result.archetype.summary}</p>
      {#if result.archetype.mini_project}
        <div class="mini-project">
          <span class="mono-label mini-title">Mini proje önerisi</span>
          <p>{result.archetype.mini_project}</p>
        </div>
      {/if}

      <div class="result-meta">
        <CategoryChip categoryValue={result.predicted_category} />
        <span class="conf-pill mono">GÜVEN {formatPercent(result.confidence_score)}</span>
      </div>

      {#if result.top_matches.length}
        <h3 class="mono-label section">İlk 3 yatkınlık</h3>
        <div class="matches">
          {#each result.top_matches as match, index (match.category)}
            {@const meta = categoryMeta(match.category)}
            <div class="match-row">
              <span class="match-rank mono">{index + 1}</span>
              <span class="match-name">
                <CategoryIcon icon={meta.icon} size={14} />
                {match.category}
              </span>
              <span class="match-bar">
                <span
                  class="match-fill fill-{meta.key}"
                  style="width: {Math.max(4, Math.round(match.score * 100))}%"
                ></span>
              </span>
              <span class="match-score mono">{formatPercent(match.score)}</span>
            </div>
          {/each}
        </div>
      {/if}

      {#if result.detected_skills.length}
        <h3 class="mono-label section">Tespit edilen beceriler</h3>
        <div class="chip-row">
          {#each result.detected_skills as skill}
            <span class="skill-chip">{skill}</span>
          {/each}
        </div>
      {/if}

      {#if result.reasons.length}
        <h3 class="mono-label section">Gerekçe</h3>
        <div class="chip-row">
          {#each result.reasons as reason}
            <span class="reason-chip">{reason}</span>
          {/each}
        </div>
      {/if}

      {#if result.recommended_skills.length}
        <div class="next-skills">
          <h3 class="mono-label next-title">Sıradaki 3 beceri</h3>
          <ol class="next-list">
            {#each result.recommended_skills as skill}
              <li>{skill}</li>
            {/each}
          </ol>
        </div>
      {/if}

      <footer class="result-footer">
        <span class="mono-meta adapter-note">
          Model: {result.adapter_used} · Verilerin sunucuda saklanmaz.
        </span>
        <div class="footer-actions">
          <Button type="button" variant="outline" onclick={retry}>Tekrar Dene</Button>
          <Button type="button" variant="ink" onclick={copyResult}>
            {copied ? 'Kopyalandı' : 'Sonucu Kopyala'}
          </Button>
          <Button type="button" variant="outline" onclick={downloadReport}>
            Karneyi İndir (PNG)
          </Button>
          <a class="apk-link mono-label" href="/downloads/tasnif.apk" download>
            Android APK İndir
          </a>
        </div>
      </footer>
    </article>
  {/if}
</div>

<style>
  .discover {
    max-width: 760px;
    margin: 0 auto;
    padding: var(--space-5) var(--space-4) var(--space-7);
  }

  .kicker {
    display: inline-flex;
    align-items: center;
    gap: var(--space-2);
    color: var(--signal-text);
  }

  .kicker-sq {
    width: 12px;
    height: 12px;
    background: var(--signal);
    border: 2px solid var(--ink);
    display: inline-block;
  }

  .page-title {
    font-size: 38px;
    margin: var(--space-2) 0;
  }

  .page-sub {
    color: var(--muted);
    margin: 0 0 var(--space-5);
    max-width: 560px;
  }

  .form-card {
    border: var(--border);
    background: var(--card);
    padding: var(--space-4);
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
  }

  textarea {
    width: 100%;
    max-width: 100%;
    border: var(--border);
    background: var(--paper);
    color: var(--ink);
    border-radius: 0;
    padding: var(--space-3);
    font-size: 16px;
    line-height: 1.5;
    resize: vertical;
  }

  textarea:focus,
  #discover-name:focus {
    outline: 2px solid var(--ink);
    outline-offset: 2px;
  }

  textarea::placeholder,
  #discover-name::placeholder {
    color: var(--muted);
    opacity: 0.85;
  }

  .preset-title {
    margin-top: var(--space-2);
  }

  .preset-row {
    display: flex;
    flex-wrap: wrap;
    gap: var(--space-2);
  }

  .preset-chip {
    border: 2px solid var(--ink);
    background: var(--paper);
    color: var(--ink);
    border-radius: 0;
    min-height: 44px;
    padding: 0 var(--space-3);
    font-family: var(--font-mono);
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    max-width: 100%;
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

  .file-row {
    display: flex;
    align-items: center;
    gap: var(--space-2);
    flex-wrap: wrap;
    margin: var(--space-2) 0;
  }

  .file-btn {
    display: inline-flex;
    flex-direction: column;
    gap: 4px;
    border: 2px dashed var(--ink);
    background: var(--paper);
    padding: var(--space-2) var(--space-3);
    cursor: pointer;
    min-height: 48px;
    justify-content: center;
    transition:
      transform 0.12s var(--ease-out-expo),
      box-shadow 0.12s var(--ease-out-expo),
      border-color 0.12s ease;
  }

  .file-btn:hover {
    border-style: solid;
    box-shadow: 3px 3px 0 var(--hard-shadow);
    transform: translate(-1px, -1px);
  }

  .file-btn:focus-within {
    outline: 2px solid var(--ink);
    outline-offset: 2px;
  }

  .file-btn input {
    display: none;
  }

  .file-name {
    color: var(--muted);
    overflow: hidden;
    text-overflow: ellipsis;
    max-width: 200px;
    white-space: nowrap;
  }

  .file-clear {
    border: var(--border);
    background: var(--card);
    color: var(--ink);
    width: 44px;
    height: 44px;
    font-size: 20px;
    border-radius: 0;
    transition: background-color 0.12s ease, color 0.12s ease;
  }

  .file-clear:hover {
    background: var(--ink);
    color: var(--paper);
  }

  .result-card {
    margin-top: var(--space-5);
    border: var(--border);
    border-top: 10px solid var(--signal);
    background: var(--card);
    padding: var(--space-4);
    animation: rise 0.4s var(--ease-out-expo, ease-out);
    overflow-wrap: anywhere;
  }

  .result-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--space-2);
  }

  .result-lang {
    color: var(--muted);
  }

  .result-category {
    font-size: 30px;
    margin: var(--space-3) 0 0;
  }

  .result-archetype {
    font-size: 20px;
    color: var(--signal-text);
    margin: var(--space-1) 0 var(--space-2);
  }

  .result-summary {
    margin: 0 0 var(--space-3);
    line-height: 1.55;
  }

  .mini-project {
    border: var(--border);
    background: var(--paper);
    padding: var(--space-3);
    margin: 0 0 var(--space-3);
  }

  .mini-project p {
    margin: var(--space-1) 0 0;
    line-height: 1.5;
  }

  .mini-title {
    color: var(--signal-text);
  }

  #discover-name {
    width: 100%;
    border: var(--border);
    background: var(--paper);
    color: var(--ink);
    border-radius: 0;
    padding: var(--space-3);
    font-size: 16px;
    margin-bottom: var(--space-2);
  }

  .result-meta {
    display: flex;
    align-items: center;
    gap: var(--space-2);
    flex-wrap: wrap;
  }

  .conf-pill {
    border: var(--border);
    padding: 2px var(--space-2);
    font-size: 11px;
    font-weight: 600;
  }

  .section {
    margin: var(--space-4) 0 var(--space-2);
    color: var(--muted);
  }

  .matches {
    display: flex;
    flex-direction: column;
    gap: 6px;
  }

  .match-row {
    display: grid;
    grid-template-columns: 18px minmax(0, 1fr) minmax(0, 2fr) 44px;
    align-items: center;
    gap: var(--space-2);
  }

  .match-rank {
    font-weight: 600;
    color: var(--muted);
  }

  .match-name {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    font-size: 12px;
    font-weight: 600;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .match-bar {
    display: block;
    height: 14px;
    border: 2px solid var(--ink);
    background: var(--paper);
  }

  .match-fill {
    display: block;
    height: 100%;
  }

  .fill-frontend { background: var(--cat-frontend-solid); }
  .fill-backend { background: var(--cat-backend-solid); }
  .fill-mobile { background: var(--cat-mobile-solid); }
  .fill-data { background: var(--cat-data-solid); }
  .fill-devops { background: var(--cat-devops-solid); }
  .fill-qa { background: var(--cat-qa-solid); }
  .fill-uiux { background: var(--cat-uiux-solid); }
  .fill-network { background: var(--cat-network-solid); }
  .fill-unclassified { background: var(--cat-unclassified-solid); }

  .match-score {
    text-align: right;
    font-size: 12px;
  }

  .chip-row {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }

  .skill-chip,
  .reason-chip {
    border: 2px solid var(--ink);
    background: var(--paper);
    padding: 1px var(--space-2);
    font-family: var(--font-mono);
    font-size: 11px;
    font-weight: 600;
  }

  .reason-chip {
    border-style: dashed;
    border-color: var(--signal-text);
    color: var(--signal-text);
  }

  .next-skills {
    margin-top: var(--space-4);
    border: var(--border);
    background: var(--paper);
    padding: var(--space-3);
  }

  .next-title {
    color: var(--signal-text);
    margin-bottom: var(--space-2);
  }

  .next-list {
    margin: 0;
    padding-left: 20px;
    font-weight: 600;
  }

  .next-list li {
    line-height: 1.6;
  }

  .result-footer {
    margin-top: var(--space-4);
    border-top: var(--border);
    padding-top: var(--space-3);
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
  }

  .adapter-note {
    color: var(--muted);
  }

  .footer-actions {
    display: flex;
    gap: var(--space-2);
    flex-wrap: wrap;
    align-items: center;
  }

  .apk-link {
    display: inline-flex;
    align-items: center;
    min-height: 44px;
    padding: 0 var(--space-2);
    color: var(--signal-text);
    text-decoration: underline;
    text-underline-offset: 3px;
  }

  @media (max-width: 430px) {
    .discover {
      padding: var(--space-3) var(--space-2) var(--space-6);
    }

    .page-title {
      font-size: 32px;
    }

    .match-row {
      grid-template-columns: 16px minmax(0, 1.15fr) minmax(0, 1fr) 36px;
      gap: 6px;
    }

    .match-name,
    .match-score {
      font-size: 11px;
    }
  }

  /* sade discover görünümü */
  .preset-chip:hover, .file-btn:hover { box-shadow: none; transform: none; background: var(--card); color: var(--ink); }
  .preset-chip:active, .file-btn:active { transform: none; box-shadow: none; }
  .preset-chip, .file-btn { border: 1px solid var(--hairline); background: var(--paper); }
  .result-card { border: 1px solid var(--hairline); border-top: 3px solid var(--ink); }
  .result-archetype { color: var(--ink); }
  .mini-project { border: 1px solid var(--hairline); background: var(--paper); }
  .match-bar { height: 6px; border: 0; background: var(--hairline); }
  .match-fill { background: var(--ink); }
  .form-card { border: 1px solid var(--hairline); }
  .match-name { font-weight: 600; }
</style>
