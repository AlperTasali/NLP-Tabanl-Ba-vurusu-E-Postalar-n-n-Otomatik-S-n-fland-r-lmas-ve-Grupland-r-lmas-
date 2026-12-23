<script>
  import { onDestroy, tick } from 'svelte';

  import Banner from '#lib/components/Banner.svelte';
  import Button from '#lib/components/Button.svelte';
  import CategoryChip from '#lib/components/CategoryChip.svelte';
  import CategoryIcon from '#lib/components/CategoryIcon.svelte';
  import { api } from '#lib/api.js';
  import { categoryMeta } from '#lib/categories.js';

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

  const MAX_FILE_BYTES = 5 * 1024 * 1024;

  const SKILL_LABELS = {
    react: 'React',
    'react native': 'React Native',
    typescript: 'TypeScript',
    javascript: 'JavaScript',
    html: 'HTML',
    css: 'CSS',
    git: 'Git',
    python: 'Python',
    django: 'Django',
    postgresql: 'PostgreSQL',
    sql: 'SQL',
    pandas: 'Pandas',
    numpy: 'NumPy',
    'scikit-learn': 'scikit-learn',
    istatistik: 'İstatistik',
    'machine learning': 'Makine Öğrenmesi',
    'rest api': 'REST API',
    'machine learning': 'Makine Öğrenmesi',
    linux: 'Linux',
    docker: 'Docker',
    kubernetes: 'Kubernetes',
    terraform: 'Terraform',
    'ci/cd': 'CI/CD',
    monitoring: 'İzleme',
    'state management': 'State Yönetimi',
    kotlin: 'Kotlin',
    swift: 'Swift',
    test: 'Test',
    'test automation': 'Test Otomasyonu',
    'api test': 'API Testi',
    playwright: 'Playwright',
    pytest: 'Pytest',
    'bug reporting': 'Hata Raporlama',
    figma: 'Figma',
    'user research': 'Kullanıcı Araştırması',
    wireframe: 'Wireframe',
    prototype: 'Prototip',
    accessibility: 'Erişilebilirlik',
    typography: 'Tipografi',
    'tcp/ip': 'TCP/IP',
    routing: 'Yönlendirme',
    firewall: 'Güvenlik Duvarı',
    wireshark: 'Wireshark',
    'cloud networking': 'Bulut Ağları',
    'problem solving': 'Problem Çözme',
    'ingilizce dokümantasyon': 'İngilizce Dokümantasyon',
    'proje yönetimi': 'Proje Yönetimi',
  };

  // Canvas karnesi her temada baskı gibi aynı kalır.
  const REPORT = {
    paper: '#F4F0E6',
    card: '#FCFAF4',
    ink: '#171410',
    muted: '#5C5546',
    hairline: '#D8D0BC',
    track: '#E7E1D3',
    signal: '#D92B1F',
  };

  const CAT_COLORS = {
    frontend: { text: '#1E3A8A', tint: '#DCE4FA', solid: '#2239A3' },
    backend: { text: '#9A1B10', tint: '#FADBD4', solid: '#B91F14' },
    mobile: { text: '#4C1D6E', tint: '#EEE2F2', solid: '#7A3A8F' },
    data: { text: '#7A4E00', tint: '#FCE8C4', solid: '#B97D06' },
    devops: { text: '#0F4F57', tint: '#DEEDEA', solid: '#146B73' },
    qa: { text: '#7A1F3D', tint: '#F5E1E4', solid: '#9A2B4B' },
    uiux: { text: '#7C2D12', tint: '#F6E3D0', solid: '#A84A14' },
    network: { text: '#0B5B4C', tint: '#D2EBE2', solid: '#0E7A5F' },
    unclassified: { text: '#3F3A30', tint: '#E7E1D3', solid: '#6B6455' },
  };

  let text = $state('');
  let displayName = $state('');
  let file = $state(null);
  let fileName = $state('');
  let loading = $state(false);
  let error = $state('');
  let result = $state(null);
  let shareState = $state(''); // '' | copied | shared
  let copying = $state(false);
  let downloading = $state(false);
  let copyError = $state('');
  let downloadError = $state('');
  let dragActive = $state(false);

  let formEl = $state(null);
  let textareaEl = $state(null);
  let resultEl = $state(null);
  let fileInput = $state(null);
  let shareTimer = null;

  const activePreset = $derived(PRESETS.find((preset) => preset.text === text)?.label ?? '');
  const reasonList = $derived(
    result ? [...new Set((result.reasons ?? []).map((item) => String(item).trim()).filter(Boolean))] : [],
  );
  const detectedSkills = $derived(
    result
      ? [...new Set((result.detected_skills ?? []).map((item) => String(item).trim()).filter(Boolean))]
      : [],
  );
  const extraSkills = $derived(
    detectedSkills.filter((skill) => !reasonList.some((reason) => reason.toLowerCase() === skill.toLowerCase())),
  );

  function skillLabel(value) {
    const key = String(value ?? '').trim().toLowerCase();
    if (SKILL_LABELS[key]) return SKILL_LABELS[key];
    return key.charAt(0).toLocaleUpperCase('tr-TR') + key.slice(1);
  }

  function resultCategoryMeta() {
    if (!result?.predicted_category) return categoryMeta('');
    return categoryMeta(result.predicted_category);
  }

  function prefersReducedMotion() {
    return (
      typeof window !== 'undefined' &&
      window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
    );
  }

  function applyPreset(preset) {
    text = preset.text;
    error = '';
  }

  function isPdf(selected) {
    return selected?.type === 'application/pdf' || /\.pdf$/i.test(selected?.name ?? '');
  }

  function acceptFile(selected, fromInput = false) {
    if (!selected) return;
    if (!isPdf(selected)) {
      error = 'Yalnızca PDF CV yükleyebilirsin.';
      if (fromInput && fileInput) fileInput.value = '';
      return;
    }
    if (selected.size > MAX_FILE_BYTES) {
      error = 'PDF CV en fazla 5 MB olabilir.';
      if (fromInput && fileInput) fileInput.value = '';
      return;
    }
    file = selected;
    fileName = selected.name;
    error = '';
  }

  function handleFile(event) {
    acceptFile(event.target.files?.[0] ?? null, true);
  }

  function clearFile() {
    file = null;
    fileName = '';
    dragActive = false;
    if (fileInput) fileInput.value = '';
  }

  function handleDragOver(event) {
    if (!event.dataTransfer?.types?.includes('Files')) return;
    event.preventDefault();
    dragActive = true;
  }

  function handleDragLeave(event) {
    if (event.currentTarget?.contains(event.relatedTarget)) return;
    dragActive = false;
  }

  function handleDrop(event) {
    event.preventDefault();
    dragActive = false;
    const dropped = event.dataTransfer?.files?.[0];
    if (dropped) acceptFile(dropped);
  }

  async function revealResult() {
    if (typeof window === 'undefined') return;
    await tick();
    if (!resultEl) return;
    resultEl.focus({ preventScroll: true });
    if (!window.matchMedia('(max-width: 920px)').matches) return;
    resultEl.scrollIntoView({
      behavior: prefersReducedMotion() ? 'auto' : 'smooth',
      block: 'start',
    });
  }

  async function analyze(event) {
    event.preventDefault();
    if (loading) return;
    error = '';
    copyError = '';
    downloadError = '';
    shareState = '';
    if (!text.trim() && !file) {
      error = 'Kendini anlatan kısa bir metin yaz veya PDF CV yükle.';
      textareaEl?.focus();
      return;
    }
    loading = true;
    result = null;
    try {
      result = await api.discover.analyze(text.trim(), file);
    } catch (err) {
      error = err.message || 'Analiz yapılamadı. Lütfen tekrar dene.';
    } finally {
      loading = false;
    }
    if (result) await revealResult();
  }

  async function retry() {
    result = null;
    error = '';
    copyError = '';
    downloadError = '';
    shareState = '';
    await tick();
    if (prefersReducedMotion()) {
      formEl?.scrollIntoView({ block: 'start' });
    } else {
      formEl?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
    textareaEl?.focus({ preventScroll: true });
  }

  function summaryText() {
    if (!result) return '';
    const top = (result.top_matches ?? []).map((match) => match.category).join(', ');
    const skills = (result.recommended_skills ?? []).map(skillLabel).join(', ');
    const nameLine = displayName.trim()
      ? `${displayName.trim()} için alan karnesi`
      : 'Alan karnem';
    return [
      nameLine,
      `${result.archetype?.title ?? 'Keşif Modunda'} · ${result.predicted_category || 'Yön aranıyor'}`,
      result.archetype?.summary,
      top ? `En yakın alanlar: ${top}` : null,
      skills ? `Sıradaki 3 beceri: ${skills}` : null,
      result.archetype?.mini_project ? `Bu haftanın ilk adımı: ${result.archetype.mini_project}` : null,
      'tasnif.yilmazcs.xyz/discover',
    ]
      .filter(Boolean)
      .join('\n');
  }

  function showShareState(state) {
    shareState = state;
    clearTimeout(shareTimer);
    shareTimer = setTimeout(() => (shareState = ''), 2400);
  }

  function legacyCopy(value) {
    const area = document.createElement('textarea');
    area.value = value;
    area.setAttribute('readonly', '');
    area.style.position = 'fixed';
    area.style.top = '-1000px';
    area.style.opacity = '0';
    document.body.appendChild(area);
    area.select();
    let ok = false;
    try {
      ok = document.execCommand('copy');
    } catch {
      ok = false;
    }
    area.remove();
    return ok;
  }

  async function copyResult() {
    if (!result || copying) return;
    copying = true;
    copyError = '';
    const summary = summaryText();
    try {
      let shared = false;
      if (navigator.share) {
        try {
          await navigator.share({ title: 'Alanını Bul', text: summary });
          shared = true;
        } catch (err) {
          if (err?.name === 'AbortError') return;
        }
      }
      if (!shared) {
        let copied = false;
        if (navigator.clipboard?.writeText) {
          try {
            await navigator.clipboard.writeText(summary);
            copied = true;
          } catch {
            copied = false;
          }
        }
        if (!copied) copied = legacyCopy(summary);
        if (!copied) throw new Error('copy unavailable');
      }
      showShareState(shared ? 'shared' : 'copied');
    } catch {
      copyError = 'Sonuç kopyalanamadı. Lütfen tekrar dene.';
    } finally {
      copying = false;
    }
  }

  onDestroy(() => clearTimeout(shareTimer));

  function wrapLines(ctx, value, maxWidth) {
    const words = String(value ?? '').trim().split(/\s+/).filter(Boolean);
    if (!words.length) return [];
    const lines = [];
    let line = '';
    for (const word of words) {
      const candidate = line ? `${line} ${word}` : word;
      if (ctx.measureText(candidate).width <= maxWidth || !line) {
        line = candidate;
      } else {
        lines.push(line);
        line = word;
      }
    }
    if (line) lines.push(line);
    return lines;
  }

  function limitLines(ctx, lines, maxWidth, maxLines) {
    if (lines.length <= maxLines) return lines;
    const clipped = lines.slice(0, maxLines);
    let last = `${clipped[maxLines - 1]}…`;
    while (last.length > 1 && ctx.measureText(last).width > maxWidth) {
      last = `${last.slice(0, -2).trimEnd()}…`;
    }
    clipped[maxLines - 1] = last;
    return clipped;
  }

  function drawLines(ctx, lines, x, baseline, lineHeight) {
    lines.forEach((line, index) => ctx.fillText(line, x, baseline + index * lineHeight));
    return baseline + Math.max(lines.length - 1, 0) * lineHeight;
  }

  function drawChips(ctx, labels, x, top, maxWidth) {
    const height = 46;
    const gap = 10;
    let cursorX = x;
    let cursorY = top;
    ctx.font = '600 21px "IBM Plex Mono"';
    for (const label of labels) {
      const textValue = String(label).toLocaleUpperCase('tr-TR');
      const width = ctx.measureText(textValue).width + 32;
      if (cursorX + width > x + maxWidth && cursorX > x) {
        cursorX = x;
        cursorY += height + gap;
      }
      ctx.fillStyle = REPORT.card;
      ctx.fillRect(cursorX, cursorY, width, height);
      ctx.strokeStyle = REPORT.ink;
      ctx.lineWidth = 2;
      ctx.strokeRect(cursorX, cursorY, width, height);
      ctx.fillStyle = REPORT.ink;
      ctx.fillText(textValue, cursorX + 16, cursorY + 30);
      cursorX += width + gap;
    }
    return cursorY + height;
  }

  async function downloadReport() {
    if (!result || downloading) return;
    downloading = true;
    downloadError = '';
    try {
      await document.fonts.ready;
      const W = 1080;
      const H = 1350;
      const canvas = document.createElement('canvas');
      canvas.width = W;
      canvas.height = H;
      const ctx = canvas.getContext('2d');
      if (!ctx) throw new Error('canvas unavailable');
      ctx.textBaseline = 'alphabetic';
      ctx.textAlign = 'left';

      // Zemin ve çerçeve
      ctx.fillStyle = REPORT.paper;
      ctx.fillRect(0, 0, W, H);
      ctx.strokeStyle = REPORT.ink;
      ctx.lineWidth = 14;
      ctx.strokeRect(7, 7, W - 14, H - 14);

      // Üst bant
      ctx.fillStyle = REPORT.ink;
      ctx.fillRect(24, 24, W - 48, 116);
      ctx.fillStyle = REPORT.signal;
      ctx.fillRect(62, 66, 16, 16);
      ctx.fillStyle = REPORT.paper;
      ctx.font = '600 30px "IBM Plex Mono"';
      ctx.fillText('TASNİF', 92, 96);
      ctx.textAlign = 'right';
      ctx.font = '600 23px "IBM Plex Mono"';
      const nameLabel = displayName.trim()
        ? displayName.trim().toLocaleUpperCase('tr-TR')
        : 'ALANINI BUL';
      const fittedName = nameLabel.length > 26 ? `${nameLabel.slice(0, 25)}…` : nameLabel;
      ctx.fillText(fittedName, W - 62, 96);
      ctx.textAlign = 'left';

      // Kicker
      ctx.fillStyle = REPORT.signal;
      ctx.font = '600 25px "IBM Plex Mono"';
      ctx.fillText('ALAN KARNESİ', 64, 226);

      // Arketip başlığı
      ctx.fillStyle = REPORT.ink;
      ctx.font = '900 76px Archivo';
      const titleLines = limitLines(
        ctx,
        wrapLines(ctx, result.archetype?.title ?? 'Keşif Modunda', W - 128),
        W - 128,
        2,
      );
      const titleTop = 252;
      drawLines(ctx, titleLines, 64, titleTop + 60, 84);
      let y = titleTop + 60 + (titleLines.length - 1) * 84 + 50;

      // Kategori çipi
      const meta = resultCategoryMeta();
      const palette = CAT_COLORS[meta.key] ?? CAT_COLORS.unclassified;
      ctx.font = '600 27px "IBM Plex Mono"';
      let categoryText = result.predicted_category || 'Yön aranıyor';
      const chipMaxTextWidth = W - 128 - 44;
      if (ctx.measureText(categoryText).width > chipMaxTextWidth) {
        while (
          categoryText.length > 1 &&
          ctx.measureText(`${categoryText}…`).width > chipMaxTextWidth
        ) {
          categoryText = categoryText.slice(0, -1);
        }
        categoryText = `${categoryText.trimEnd()}…`;
      }
      const chipWidth = Math.min(ctx.measureText(categoryText).width + 44, W - 128);
      ctx.fillStyle = palette.tint;
      ctx.fillRect(64, y, chipWidth, 48);
      ctx.strokeStyle = palette.solid;
      ctx.lineWidth = 2;
      ctx.strokeRect(64, y, chipWidth, 48);
      ctx.fillStyle = palette.text;
      ctx.fillText(categoryText, 86, y + 32);
      y += 48 + 40;

      // Özet
      ctx.fillStyle = REPORT.ink;
      ctx.font = '500 28px Archivo';
      const summaryLines = limitLines(
        ctx,
        wrapLines(ctx, result.archetype?.summary ?? '', W - 128),
        W - 128,
        3,
      );
      y = drawLines(ctx, summaryLines, 64, y + 24, 38);
      y += 58;

      // En yakın 3 alan
      ctx.fillStyle = REPORT.muted;
      ctx.font = '600 21px "IBM Plex Mono"';
      ctx.fillText('EN YAKIN 3 ALAN', 64, y);
      y += 26;
      const matches = (result.top_matches ?? []).slice(0, 3);
      for (const [index, match] of matches.entries()) {
        const matchMeta = categoryMeta(match.category);
        const matchColor = CAT_COLORS[matchMeta.key] ?? CAT_COLORS.unclassified;
        const barX = 64;
        const barY = y + 36;
        const barWidth = W - 128 - 108;
        ctx.fillStyle = REPORT.ink;
        ctx.font = '500 24px "IBM Plex Mono"';
        const lineName = `${index + 1}. ${match.category}`;
        ctx.fillText(lineName.length > 38 ? `${lineName.slice(0, 37)}…` : lineName, 64, y + 22);
        ctx.fillStyle = REPORT.track;
        ctx.fillRect(barX, barY, barWidth, 22);
        ctx.fillStyle = matchColor.solid;
        const fillWidth = Math.max(6, Math.round(barWidth * Math.max(0, Math.min(1, match.score))));
        ctx.fillRect(barX, barY, fillWidth, 22);
        ctx.strokeStyle = REPORT.ink;
        ctx.lineWidth = 2;
        ctx.strokeRect(barX, barY, barWidth, 22);
        y += 74;
      }

      // Sıradaki 3 beceri
      y += 12;
      const skills = (result.recommended_skills ?? []).slice(0, 3).map(skillLabel);
      if (skills.length) {
        ctx.fillStyle = REPORT.muted;
        ctx.font = '600 21px "IBM Plex Mono"';
        ctx.fillText('SIRADAKİ 3 BECERİ', 64, y);
        y = drawChips(ctx, skills, 64, y + 18, W - 128) + 34;
      }

      // Bu haftanın ilk adımı
      y += 8;
      const boxTop = y;
      const footerTop = H - 170;
      const boxX = 64;
      const boxW = W - 128;
      ctx.font = '500 26px Archivo';
      let miniLines = wrapLines(ctx, result.archetype?.mini_project ?? '', boxW - 72);
      const maxMiniLines = Math.max(2, Math.min(3, Math.floor((footerTop - 24 - (boxTop + 82)) / 34)));
      miniLines = limitLines(ctx, miniLines, boxW - 72, maxMiniLines);
      const boxH = 74 + miniLines.length * 34 + 18;
      ctx.fillStyle = REPORT.card;
      ctx.fillRect(boxX, boxTop, boxW, boxH);
      ctx.strokeStyle = REPORT.hairline;
      ctx.lineWidth = 2;
      ctx.strokeRect(boxX, boxTop, boxW, boxH);
      ctx.fillStyle = REPORT.signal;
      ctx.fillRect(boxX, boxTop, 8, boxH);
      ctx.fillStyle = REPORT.signal;
      ctx.font = '600 21px "IBM Plex Mono"';
      ctx.fillText('BU HAFTANIN İLK ADIMI', boxX + 32, boxTop + 38);
      ctx.fillStyle = REPORT.ink;
      ctx.font = '500 26px Archivo';
      drawLines(ctx, miniLines, boxX + 32, boxTop + 76, 34);

      // Alt bant
      ctx.fillStyle = REPORT.ink;
      ctx.fillRect(24, footerTop, W - 48, H - 24 - footerTop);
      ctx.fillStyle = REPORT.paper;
      ctx.font = '600 30px "IBM Plex Mono"';
      ctx.fillText('tasnif.yilmazcs.xyz/discover', 64, footerTop + 64);
      ctx.globalAlpha = 0.72;
      ctx.font = '500 22px "IBM Plex Mono"';
      ctx.fillText('20 saniyede alanını keşfet', 64, footerTop + 104);
      ctx.globalAlpha = 1;

      const blob = await new Promise((resolve, reject) => {
        canvas.toBlob((value) => {
          if (value) resolve(value);
          else reject(new Error('empty blob'));
        }, 'image/png');
      });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'alanini-bul.png';
      a.style.display = 'none';
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 30000);
    } catch {
      downloadError = 'Karne indirilemedi. Lütfen tekrar dene.';
    } finally {
      downloading = false;
    }
  }
</script>

<svelte:head>
  <title>Alanını Bul — TASNİF</title>
  <meta
    name="description"
    content="İki cümleyle kendini anlat: en yakın çalışma alanını, nedenini ve bu hafta yapabileceğin ilk adımı öğren."
  />
</svelte:head>

<div class="discover">
  <header class="page-head">
    <p class="eyebrow"><span class="kicker-sq" aria-hidden="true"></span> Giriş gerekmez · 20 saniye</p>
    <h1 class="display page-title">Alanını Bul</h1>
    <p class="page-sub">
      Ne yapmaktan keyif aldığını iki cümleyle anlat. Sana en yakın alanı, nedenini ve
      bu hafta atabileceğin ilk adımı gösterelim.
    </p>
    <ul class="hero-points" aria-label="Nasıl çalışır">
      <li>Hesap açmadan dene</li>
      <li>PDF CV yükleyebilirsin</li>
      <li>Yazdıkların kaydedilmez</li>
    </ul>
  </header>

  <div class="discover-grid">
    <section class="form-panel" aria-labelledby="form-title">
      <div class="panel-heading">
        <h2 id="form-title" class="headline panel-title">Kendini anlat</h2>
        <span class="mono-meta panel-step">1 / 1</span>
      </div>

      <form bind:this={formEl} onsubmit={analyze} novalidate>
        <label class="field-label mono-label" for="discover-name">
          Adın <span class="field-optional">(opsiyonel)</span>
        </label>
        <input
          id="discover-name"
          class="text-input"
          type="text"
          maxlength="40"
          autocomplete="given-name"
          bind:value={displayName}
          placeholder="Karnede görünsün, örn. Yılmaz"
        />

        <label class="field-label mono-label" for="discover-text">
          İlgi alanların, bildiğin araçlar ya da sevdiğin dersler
        </label>
        <textarea
          id="discover-text"
          class="text-input textarea"
          rows="5"
          maxlength="15000"
          bind:this={textareaEl}
          bind:value={text}
          oninput={() => {
            if (error) error = '';
            if (copyError) copyError = '';
          }}
          placeholder="Örn. Python ile veri analizi yaptım, görselleştirmeyi seviyorum. Makine öğrenmesi ilgimi çekiyor."
        ></textarea>

        <div class="preset-block">
          <span class="field-label mono-label">Hızlı başlangıç</span>
          <div class="preset-row" role="group" aria-label="Örnek metinler">
            {#each PRESETS as preset}
              <button
                type="button"
                class="preset-chip"
                class:selected={activePreset === preset.label}
                aria-pressed={activePreset === preset.label}
                onclick={() => applyPreset(preset)}
              >
                {preset.label}
              </button>
            {/each}
          </div>
        </div>

        <div class="upload-wrap" class:drag-active={dragActive}>
          <input
            id="discover-file"
            class="file-input"
            type="file"
            accept="application/pdf,.pdf"
            bind:this={fileInput}
            onchange={handleFile}
            aria-describedby="file-hint"
          />
          <label
            for="discover-file"
            class="upload-box"
            ondragover={handleDragOver}
            ondragleave={handleDragLeave}
            ondrop={handleDrop}
          >
            <span class="upload-plus" aria-hidden="true">+</span>
            <span class="upload-copy">
              <span class="upload-title">{fileName ? fileName : 'PDF CV yükle'}</span>
              <span id="file-hint" class="upload-hint mono-meta">
                {fileName ? 'Değiştirmek için tıkla' : 'Sürükle bırak veya seç · en fazla 5 MB'}
              </span>
            </span>
          </label>
          {#if fileName}
            <button
              type="button"
              class="file-clear"
              onclick={clearFile}
              aria-label={`${fileName} dosyasını kaldır`}
            >
              ×
            </button>
          {/if}
        </div>

        {#if error}
          <div class="form-error" aria-live="polite">
            <Banner kind="error" title="Kontrol et">{error}</Banner>
          </div>
        {/if}

        <div class="submit-row">
          <Button type="submit" variant="primary" loading={loading}>
            {loading ? 'Alanın çıkarılıyor…' : 'Alanımı Bul'}
          </Button>
        </div>
      </form>
    </section>

    <aside class="side-panel">
      {#if loading}
        <section class="result-card loading-card" role="status" aria-live="polite">
          <span class="loading-mark" aria-hidden="true"></span>
          <h2 class="headline loading-title">Alanın çıkarılıyor…</h2>
          <p class="mono-meta">Metnindeki sinyalleri okuyup en yakın alanları sıralıyoruz.</p>
        </section>
      {:else if result}
        <article class="result-card" tabindex="-1" bind:this={resultEl} aria-label="Alan analizi sonucu">
          <header class="result-head">
            <span class="eyebrow"><span class="kicker-sq" aria-hidden="true"></span> Alan karnesi</span>
            {#if displayName.trim()}
              <span class="result-name mono-meta">{displayName.trim()}</span>
            {/if}
          </header>

          <div class="result-hero">
            <div class="result-hero-copy">
              <span class="result-category mono-label">
                {result.predicted_category || 'Yön aranıyor'}
              </span>
              <h2 class="display result-archetype">
                {result.archetype?.title ?? 'Keşif Modunda'}
              </h2>
            </div>
            <span
              class="result-mark"
              data-cat={resultCategoryMeta().key}
              aria-hidden="true"
            >
              <CategoryIcon icon={resultCategoryMeta().icon} size={36} />
            </span>
          </div>

          <p class="result-summary">{result.archetype?.summary}</p>

          {#if result.archetype?.mini_project}
            <section class="first-step" aria-labelledby="first-step-title">
              <h3 id="first-step-title" class="mono-label first-step-label">
                Bu haftanın ilk adımı
              </h3>
              <p>{result.archetype.mini_project}</p>
            </section>
          {/if}

          {#if result.top_matches?.length}
            <section class="result-section" aria-labelledby="matches-title">
              <h3 id="matches-title" class="mono-label section-label">En yakın 3 alan</h3>
              <div class="matches">
                {#each result.top_matches as match, index (match.category)}
                  {@const meta = categoryMeta(match.category)}
                  <div class="match-row">
                    <span class="match-rank mono">{index + 1}</span>
                    <span class="match-name" title={match.category}>
                      <span
                        class="match-icon"
                        style="color: var(--cat-{meta.key}-text)"
                        aria-hidden="true"
                      >
                        <CategoryIcon icon={meta.icon} size={14} />
                      </span>
                      {match.category}
                    </span>
                    <span class="match-bar" aria-hidden="true">
                      <span
                        class="match-fill"
                        style="width: {Math.max(6, Math.min(100, Math.round(match.score * 100)))}%; background: var(--cat-{meta.key}-solid)"
                      ></span>
                    </span>
                  </div>
                {/each}
              </div>
            </section>
          {/if}

          {#if reasonList.length || extraSkills.length}
            <section class="result-section" aria-labelledby="signals-title">
              <h3 id="signals-title" class="mono-label section-label">Öne çıkan sinyaller</h3>
              <div class="tag-row">
                {#each reasonList as reason}
                  <span class="tag tag-strong">{skillLabel(reason)}</span>
                {/each}
                {#each extraSkills as skill}
                  <span class="tag">{skillLabel(skill)}</span>
                {/each}
              </div>
            </section>
          {/if}

          {#if result.recommended_skills?.length}
            <section class="next-skills" aria-labelledby="next-skills-title">
              <h3 id="next-skills-title" class="mono-label next-title">Sıradaki 3 beceri</h3>
              <ol class="next-list">
                {#each result.recommended_skills as skill, index}
                  <li>
                    <span class="next-no mono">{String(index + 1).padStart(2, '0')}</span>
                    <span>{skillLabel(skill)}</span>
                  </li>
                {/each}
              </ol>
            </section>
          {/if}

          <footer class="result-footer">
            <div class="result-actions-main">
              <Button type="button" variant="ink" loading={downloading} onclick={downloadReport}>
                {downloading ? 'Hazırlanıyor…' : 'Karneyi İndir (PNG)'}
              </Button>
              <Button type="button" variant="outline" loading={copying} onclick={copyResult}>
                {shareState === 'copied'
                  ? 'Kopyalandı'
                  : shareState === 'shared'
                    ? 'Paylaşıldı'
                    : 'Paylaş / Kopyala'}
              </Button>
            </div>
            <div class="result-actions-sub">
              <button type="button" class="text-btn" onclick={retry}>Yeni bir şey dene</button>
              <a class="apk-link mono-label" href="/downloads/tasnif.apk" download>
                Android uygulaması
              </a>
            </div>
            {#if copyError}
              <p class="action-error mono-meta" role="alert">{copyError}</p>
            {/if}
            {#if downloadError}
              <p class="action-error mono-meta" role="alert">{downloadError}</p>
            {/if}
            <p class="privacy-note mono-meta">
              Yazdıkların kaydedilmez; yalnızca bu analiz için kullanılır.
            </p>
          </footer>
        </article>
      {:else}
        <section class="promise-card" aria-labelledby="promise-title">
          <span class="eyebrow"><span class="kicker-sq" aria-hidden="true"></span> Sana ne vereceğiz?</span>
          <h2 id="promise-title" class="headline promise-title">
            İki cümleden sana özel bir yol haritası.
          </h2>
          <ol class="promise-list">
            <li>
              <span class="promise-no display">01</span>
              <div>
                <h3 class="heap">Yakın olduğun alan</h3>
                <p>Seni en iyi anlatan çalışma profili ve kısa bir açıklama.</p>
              </div>
            </li>
            <li>
              <span class="promise-no display">02</span>
              <div>
                <h3>Neden bu alan?</h3>
                <p>Metninde öne çıkan sinyaller ve diğer yakın alanlar.</p>
              </div>
            </li>
            <li>
              <span class="promise-no display">03</span>
              <div>
                <h3>Bu hafta ilk adım</h3>
                <p>Yapabileceğin somut bir mini proje ve sıradaki 3 beceri.</p>
              </div>
            </li>
          </ol>
          <p class="promise-foot mono-meta">
            Sonucu PNG karne olarak indirebilir veya arkadaşlarınla paylaşabilirsin.
          </p>
        </section>
      {/if}
    </aside>
  </div>
</div>

<style>
  .discover {
    max-width: 1120px;
    margin: 0 auto;
  }

  .page-head {
    margin-bottom: var(--space-5);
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

  .page-title {
    font-size: clamp(38px, 5vw, 54px);
    margin: var(--space-2) 0 var(--space-2);
  }

  .page-sub {
    color: var(--muted);
    margin: 0;
    max-width: 64ch;
    font-size: 16px;
    line-height: 1.6;
  }

  .hero-points {
    display: flex;
    flex-wrap: wrap;
    gap: var(--space-2) var(--space-4);
    list-style: none;
    padding: 0;
    margin: var(--space-3) 0 0;
    color: var(--muted);
    font-family: var(--font-mono);
    font-size: 11px;
    font-weight: 500;
    letter-spacing: 0.02em;
  }

  .hero-points li {
    display: inline-flex;
    align-items: center;
    gap: 7px;
  }

  .hero-points li::before {
    content: '';
    width: 5px;
    height: 5px;
    background: var(--ink);
    display: inline-block;
  }

  .discover-grid {
    display: grid;
    grid-template-columns: minmax(0, 0.92fr) minmax(0, 1.08fr);
    gap: var(--space-5);
    align-items: start;
  }

  .form-panel {
    scroll-margin-top: 76px;
    border: 1px solid var(--hairline);
    border-top: 3px solid var(--ink);
    background: var(--card);
    padding: var(--space-5);
  }

  .panel-heading {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: var(--space-3);
    padding-bottom: var(--space-3);
    margin-bottom: var(--space-4);
    border-bottom: 1px solid var(--hairline);
  }

  .panel-title {
    font-size: 22px;
  }

  .panel-step {
    color: var(--muted);
    letter-spacing: 0.04em;
  }

  .field-label {
    display: block;
    color: var(--ink);
    margin-bottom: 7px;
  }

  .field-optional {
    color: var(--muted);
    font-weight: 500;
    text-transform: none;
    letter-spacing: 0;
  }

  .text-input {
    width: 100%;
    max-width: 100%;
    border: 1px solid var(--hairline);
    border-radius: 0;
    background: var(--paper);
    color: var(--ink);
    padding: 12px 14px;
    font-size: 16px;
    line-height: 1.5;
    margin-bottom: var(--space-4);
    transition: border-color 0.12s ease;
  }

  .text-input:hover {
    border-color: var(--ink);
  }

  .text-input:focus {
    outline: none;
    border-color: var(--ink);
    box-shadow: 0 0 0 2px var(--paper), 0 0 0 4px var(--ink);
  }

  .text-input::placeholder {
    color: var(--muted);
    opacity: 0.82;
  }

  .textarea {
    min-height: 138px;
    resize: vertical;
  }

  .preset-block {
    margin-bottom: var(--space-4);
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
    letter-spacing: 0.035em;
    line-height: 1.25;
    text-align: left;
    transition: border-color 0.12s ease, background-color 0.12s ease, color 0.12s ease;
  }

  .preset-chip:hover {
    border-color: var(--ink);
    background: var(--card);
  }

  .preset-chip.selected {
    background: var(--ink);
    border-color: var(--ink);
    color: var(--paper);
  }

  .upload-wrap {
    position: relative;
    display: flex;
    align-items: stretch;
    gap: var(--space-2);
    margin-bottom: var(--space-4);
    border: 1px dashed var(--hairline);
    background: var(--paper);
    padding: 8px;
    transition: border-color 0.12s ease, background-color 0.12s ease;
  }

  .upload-wrap:hover,
  .upload-wrap.drag-active {
    border-color: var(--ink);
    background: var(--card);
  }

  .file-input {
    position: absolute;
    width: 1px;
    height: 1px;
    margin: -1px;
    padding: 0;
    overflow: hidden;
    clip: rect(0, 0, 0, 0);
    white-space: nowrap;
    border: 0;
  }

  .upload-box {
    flex: 1;
    min-width: 0;
    display: flex;
    align-items: center;
    gap: var(--space-3);
    min-height: 56px;
    padding: 6px 10px;
    cursor: pointer;
  }

  .file-input:focus-visible + .upload-box {
    outline: 2px solid var(--ink);
    outline-offset: 2px;
  }

  .upload-plus {
    display: inline-grid;
    place-items: center;
    width: 32px;
    height: 32px;
    flex: 0 0 auto;
    border: 1px solid var(--ink);
    color: var(--ink);
    font-family: var(--font-mono);
    font-size: 20px;
    line-height: 1;
  }

  .upload-copy {
    display: flex;
    flex-direction: column;
    gap: 2px;
    min-width: 0;
  }

  .upload-title {
    font-weight: 600;
    font-size: 14px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .upload-hint {
    color: var(--muted);
    font-size: 11px;
  }

  .file-clear {
    align-self: center;
    width: 44px;
    height: 44px;
    flex: 0 0 auto;
    border: 1px solid var(--hairline);
    border-radius: 0;
    background: var(--card);
    color: var(--ink);
    font-size: 20px;
    line-height: 1;
  }

  .file-clear:hover {
    background: var(--ink);
    color: var(--paper);
    border-color: var(--ink);
  }

  .form-error {
    margin-bottom: var(--space-3);
  }

  .submit-row {
    margin-top: var(--space-2);
  }

  .submit-row :global(.btn) {
    width: 100%;
    min-height: 50px;
  }

  .side-panel {
    min-width: 0;
  }

  .promise-card {
    border: 1px solid var(--hairline);
    background: var(--card);
    padding: var(--space-5);
    position: relative;
    overflow: hidden;
  }

  .promise-title {
    font-size: clamp(23px, 2.4vw, 30px);
    margin: var(--space-2) 0 var(--space-4);
    max-width: 20ch;
    line-height: 1.18;
  }

  .promise-list {
    list-style: none;
    padding: 0;
    margin: 0;
    display: flex;
    flex-direction: column;
  }

  .promise-list li {
    display: flex;
    gap: var(--space-3);
    padding: var(--space-3) 0;
    border-top: 1px solid var(--hairline);
  }

  .promise-no {
    flex: 0 0 auto;
    width: 34px;
    font-size: 18px;
    color: var(--signal-text);
    line-height: 1.3;
  }

  .promise-list h3 {
    font-size: 15px;
    font-weight: 700;
    margin: 0 0 3px;
    font-stretch: 108%;
  }

  .promise-list p {
    margin: 0;
    color: var(--muted);
    font-size: 13.5px;
    line-height: 1.5;
  }

  .promise-foot {
    margin: var(--space-3) 0 0;
    padding-top: var(--space-3);
    border-top: 1px solid var(--hairline);
    color: var(--muted);
    line-height: 1.55;
  }

  .loading-card {
    min-height: 260px;
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    justify-content: center;
    gap: var(--space-2);
    border-top: 3px solid var(--ink);
  }

  .loading-card p {
    margin: 0;
    color: var(--muted);
  }

  .loading-title {
    font-size: 24px;
    margin: 0;
  }

  .loading-mark {
    width: 26px;
    height: 26px;
    background: var(--signal);
    animation: loading-step 1.4s steps(4) infinite;
  }

  @keyframes loading-step {
    0% {
      transform: rotate(0deg);
    }
    100% {
      transform: rotate(360deg);
    }
  }

  .result-card {
    scroll-margin-top: 76px;
    border: 1px solid var(--hairline);
    border-top: 3px solid var(--ink);
    background: var(--card);
    padding: var(--space-5);
    overflow-wrap: anywhere;
    animation: rise 0.35s var(--ease-out-expo);
  }

  .result-card:focus {
    outline: none;
  }

  .result-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--space-2);
    margin-bottom: var(--space-4);
  }

  .result-name {
    color: var(--muted);
    font-weight: 600;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    max-width: 55%;
  }

  .result-hero {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: var(--space-3);
  }

  .result-hero-copy {
    min-width: 0;
  }

  .result-category {
    display: block;
    color: var(--muted);
    margin-bottom: 6px;
  }

  .result-archetype {
    font-size: clamp(30px, 4vw, 42px);
    line-height: 1.06;
    margin: 0;
  }

  .result-mark {
    flex: 0 0 auto;
    width: 70px;
    height: 70px;
    display: grid;
    place-items: center;
    border: 2px solid var(--cat-color-solid, var(--ink));
    background: var(--cat-color-tint, var(--paper));
    color: var(--cat-color-text, var(--ink));
  }

  .result-summary {
    margin: var(--space-3) 0 var(--space-4);
    color: var(--muted);
    font-size: 15px;
    line-height: 1.6;
  }

  .first-step {
    border: 1px solid var(--hairline);
    border-left: 4px solid var(--signal);
    background: var(--paper);
    padding: var(--space-3) var(--space-4);
    margin-bottom: var(--space-5);
  }

  .first-step-label {
    color: var(--signal-text);
    margin-bottom: 5px;
  }

  .first-step p {
    margin: 0;
    line-height: 1.55;
    font-weight: 500;
  }

  .result-section {
    margin-bottom: var(--space-4);
  }

  .section-label {
    color: var(--muted);
    margin: 0 0 var(--space-2);
  }

  .matches {
    display: flex;
    flex-direction: column;
    gap: 9px;
  }

  .match-row {
    display: grid;
    grid-template-columns: 18px minmax(0, 1.15fr) minmax(82px, 1.2fr);
    align-items: center;
    gap: var(--space-2);
  }

  .match-rank {
    color: var(--muted);
    font-size: 11px;
    font-weight: 600;
  }

  .match-name {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    min-width: 0;
    font-size: 12.5px;
    font-weight: 600;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .match-icon {
    display: inline-flex;
    flex: 0 0 auto;
  }

  .match-bar {
    display: block;
    height: 8px;
    background: var(--hairline);
    overflow: hidden;
  }

  .match-fill {
    display: block;
    height: 100%;
  }

  .tag-row {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }

  .tag {
    border: 1px solid var(--hairline);
    background: var(--paper);
    color: var(--ink);
    padding: 4px 9px;
    font-family: var(--font-mono);
    font-size: 11px;
    font-weight: 500;
    line-height: 1.3;
  }

  .tag-strong {
    border-color: var(--ink);
    font-weight: 600;
  }

  .next-skills {
    border: 1px solid var(--hairline);
    background: var(--paper);
    padding: var(--space-3) var(--space-4);
    margin: var(--space-4) 0 var(--space-5);
  }

  .next-title {
    color: var(--muted);
    margin-bottom: var(--space-2);
  }

  .next-list {
    list-style: none;
    margin: 0;
    padding: 0;
    display: flex;
    flex-direction: column;
  }

  .next-list li {
    display: flex;
    align-items: baseline;
    gap: var(--space-3);
    padding: 7px 0;
    border-top: 1px solid var(--hairline);
    font-weight: 600;
    font-size: 14px;
  }

  .next-list li:first-child {
    border-top: 0;
    padding-top: 0;
  }

  .next-list li:last-child {
    padding-bottom: 0;
  }

  .next-no {
    color: var(--signal-text);
    font-size: 10.5px;
    font-weight: 600;
    letter-spacing: 0.04em;
    flex: 0 0 auto;
  }

  .result-footer {
    border-top: 1px solid var(--hairline);
    padding-top: var(--space-4);
  }

  .result-actions-main {
    display: flex;
    flex-wrap: wrap;
    gap: var(--space-2);
    margin-bottom: var(--space-3);
  }

  .result-actions-sub {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--space-3);
    margin-bottom: var(--space-3);
  }

  .text-btn {
    border: 0;
    background: transparent;
    padding: 6px 0;
    min-height: 36px;
    color: var(--ink);
    font-family: var(--font-mono);
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    text-decoration: underline;
    text-underline-offset: 3px;
  }

  .text-btn:hover {
    color: var(--signal-text);
  }

  .apk-link {
    display: inline-flex;
    align-items: center;
    min-height: 36px;
    color: var(--muted);
    text-decoration: underline;
    text-underline-offset: 3px;
    font-size: 10.5px;
  }

  .apk-link:hover {
    color: var(--ink);
  }

  .action-error {
    margin: 0 0 var(--space-2);
    color: var(--error-text);
    line-height: 1.45;
  }

  .privacy-note {
    margin: 0;
    color: var(--muted);
    font-size: 11px;
    line-height: 1.5;
  }

  @media (max-width: 920px) {
    .discover-grid {
      grid-template-columns: 1fr;
      gap: var(--space-4);
    }

    .result-card,
    .promise-card,
    .form-panel {
      padding: var(--space-4);
    }

    .result-card,
    .form-panel {
      scroll-margin-top: 128px;
    }
  }

  @media (max-width: 560px) {
    .page-title {
      font-size: 36px;
    }

    .page-sub {
      font-size: 15px;
    }

    .panel-heading {
      margin-bottom: var(--space-3);
    }

    .match-row {
      grid-template-columns: 16px minmax(0, 1.25fr) minmax(54px, 0.9fr);
      gap: 6px;
    }

    .match-name {
      font-size: 11.5px;
    }

    .result-mark {
      width: 56px;
      height: 56px;
    }

    .result-actions-main :global(.btn) {
      flex: 1 1 150px;
    }

    .upload-wrap {
      padding: 6px;
    }

    .upload-box {
      padding: 4px 6px;
    }
  }

  @media (max-width: 360px) {
    .match-bar {
      display: none;
    }

    .match-row {
      grid-template-columns: 16px minmax(0, 1fr);
    }
  }
</style>
