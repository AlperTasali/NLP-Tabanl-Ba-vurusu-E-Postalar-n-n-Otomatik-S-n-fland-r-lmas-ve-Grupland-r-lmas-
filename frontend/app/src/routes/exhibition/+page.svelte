<script>
  import QRCode from 'qrcode';
  import { onDestroy, onMount } from 'svelte';

  import BrandMark from '#lib/components/BrandMark.svelte';
  import CategoryChip from '#lib/components/CategoryChip.svelte';
  import CategoryIcon from '#lib/components/CategoryIcon.svelte';
  import EyeGlyph from '#lib/components/EyeGlyph.svelte';
  import { api } from '#lib/api.js';
  import { templatesForTaxonomy } from '#lib/mailTemplates.js';
  import { TERMINAL_PREFIX, detailLines, timeOf } from '#lib/processing.js';
  import { buildColumns, loadTaxonomy, metaFor, taxonomy } from '#lib/taxonomy.js';
  import { formatDateTime, formatPercent } from '#lib/tr.js';

  const SYNC_MIN_INTERVAL_MS = 30000;
  const ATTRACT_INTERVAL_MS = 25000;
  const RECENT_WINDOW_MS = 15 * 60 * 1000;
  const EXHIBITION_MAIL_ADDRESS = 'oddspruce@gmail.com';
  const PIPELINE_STEPS = [
    { title: 'Mail gönder', text: 'QR’ı okutup oddspruce@gmail.com adresine yaz.' },
    { title: 'Kutuya düşer', text: 'Bağlı IMAP kutusu yeni postayı çeker.' },
    { title: 'Ayrıştırılır', text: 'Konu, gövde ve ekler okunur.' },
    { title: 'Sınıflandırılır', text: 'Model kategori ve güven skoru üretir.' },
    { title: 'Kart olur', text: 'Canlı akışta ve panoda görünür.' },
  ];

  const columnDefs = $derived(buildColumns($taxonomy));

  let rootEl = $state(null);
  let terminalEl = $state(null);

  let running = $state(true);
  let polling = $state(false);
  let pollSeconds = $state(6);
  let nextIn = $state(6);
  let lastUpdate = $state(null);
  let pollError = $state('');
  let isFullscreen = $state(false);

  let imapConfigured = $state(false);
  let syncState = $state('');
  let syncInFlight = false;

  let qrSvg = $state('');
  let qrMeta = $state({
    mode: 'mail',
    label: 'Sergi postası',
    address: EXHIBITION_MAIL_ADDRESS,
    hint: 'Telefonunla QR’ı okut, bu adrese mail gönder; canlı akışta işlenişini izle.',
    url: `mailto:${EXHIBITION_MAIL_ADDRESS}`,
  });

  let events = $state([]);
  let flashIds = $state(new Set());
  let latestApps = $state([]);
  let summary = $state(null);
  let lastEventId = 0;
  let lastSyncAt = 0;
  let lastSeenAppId = null;

  let countdownTimer = null;

  // Stant köprüsü (yalnız admin kontrolleri)
  let isAdmin = $state(false);
  let standEnabled = $state(false);
  let standToken = $state('');
  let standCount = $state(0);
  let standBusy = $state(false);
  let lastStatusAt = 0;

  let sampleCursor = 0;
  let sampleBusy = $state(false);
  let workspaceTemplates = $state([]);
  let activeTemplate = $state('');
  let templateBusy = $state(false);
  let resetBusy = $state(false);

  // Oto vitrin (attract mode): 25 sn'de bir örnek fırlat; ziyaretçi mesajı gelince durur
  let attractMode = $state(false);
  let attractTimer = null;
  let lastStandSeen = null;
  let attractNotice = $state('');
  let attractNoticeTimer = null;

  const spot = $derived(latestApps[0] ?? null);
  const spotMeta = $derived(
    spot
      ? metaFor(
          $taxonomy,
          spot.manual_category === 'unclassified'
            ? ''
            : spot.manual_category || spot.predicted_category,
        )
      : null,
  );
  const spotAdapter = $derived.by(() => {
    if (!spot) return '-';
    const classified = [...events]
      .reverse()
      .find((event) => event.step === 'classified' && event.application?.id === spot.id);
    return (
      spot?.decision_trace?.adapter ??
      classified?.detail?.adapter ??
      ($taxonomy.profile === 'student'
        ? 'Adapter-5 (öğrenci TF-IDF)'
        : $taxonomy.profile === 'custom'
          ? 'Adapter-6 (özel hibrit)'
          : '-')
    );
  });
  const spotTrace = $derived(spot?.decision_trace ?? null);
  const secondMatch = $derived(spotTrace?.top_matches?.[1] ?? null);
  const totalCount = $derived(summary?.total ?? 0);

  function isNew(app) {
    return (
      app?.created_at &&
      Date.now() - new Date(app.created_at).getTime() < RECENT_WINDOW_MS
    );
  }

  function countFor(column) {
    if (!summary) return 0;
    if (column.groupKey === 'unclassified') return summary.unclassified ?? 0;
    return summary.by_category?.[column.name] ?? 0;
  }

  function termParts(event) {
    return {
      time: timeOf(event.created_at),
      prefix: (TERMINAL_PREFIX[event.step] ?? 'LOG').trim(),
      step: event.step,
      text: detailLines(event).join(' · '),
    };
  }

  function flashAttract(message) {
    attractNotice = message;
    clearTimeout(attractNoticeTimer);
    attractNoticeTimer = setTimeout(() => (attractNotice = ''), 8000);
  }

  async function renderQr() {
    if (typeof location === 'undefined') return;
    const origin = location.origin;
    const host = location.host;
    // Sergi ekranındaki varsayılan QR, afişteki Alanını Bul yerine canlı mail akışına katar.
    const mailSubject = encodeURIComponent('İş Başvurusu · Sergi Testi');
    const mailBody = encodeURIComponent(
      'Merhaba, sergi standından başvurum. Bu maili canlı pipeline akışını denemek için gönderiyorum.',
    );
    let target = `mailto:${EXHIBITION_MAIL_ADDRESS}?subject=${mailSubject}&body=${mailBody}`;
    let meta = {
      mode: 'mail',
      label: 'Sergi postası',
      address: EXHIBITION_MAIL_ADDRESS,
      hint: 'Telefonunla QR’ı okut, bu adrese mail gönder; canlı akışta işlenişini izle.',
      url: target,
    };

    if (isAdmin && standEnabled && standToken) {
      const url = `${origin}/stand?t=${encodeURIComponent(standToken)}`;
      target = url;
      meta = {
        mode: 'stand',
        label: 'Ziyaretçi QR’ı açık',
        address: `${host}/stand?t=${standToken}`,
        hint: 'Telefonunla okut, mesajını yaz → kartın anında duvarda belirsin.',
        url,
      };
    }

    qrMeta = meta;
    try {
      qrSvg = await QRCode.toString(target, {
        type: 'svg',
        margin: 1,
        width: 96,
        errorCorrectionLevel: 'M',
        color: { dark: '#171410', light: '#ffffff' },
      });
    } catch {
      qrSvg = '';
    }
  }

  async function refreshTemplates() {
    try {
      const list = await api.workspace.templates();
      workspaceTemplates = Array.isArray(list) ? list : [];
      const active = workspaceTemplates.find((item) => item.active);
      activeTemplate = active?.key ?? '';
    } catch {
      workspaceTemplates = [];
      activeTemplate = '';
    }
  }

  async function changeTemplate(event) {
    const key = event.currentTarget.value;
    if (!key || templateBusy || key === activeTemplate) return;
    const next = workspaceTemplates.find((item) => item.key === key);
    const label = next?.name ?? key;
    if (
      !window.confirm(
        `Şablon "${label}" olarak değişsin mi? Şeritler ve durumlar güncellenir.`,
      )
    ) {
      event.currentTarget.value = activeTemplate;
      return;
    }
    templateBusy = true;
    pollError = '';
    try {
      await api.workspace.applyTemplate(key);
      workspaceTemplates = workspaceTemplates.map((item) => ({
        ...item,
        active: item.key === key,
      }));
      activeTemplate = key;
      await Promise.all([loadTaxonomy(), refreshTemplates()]);
      await tick(true);
      flashAttract(`Şablon değiştirildi: ${label}`);
    } catch (err) {
      pollError = err.message || 'Şablon değiştirilemedi.';
      event.currentTarget.value = activeTemplate;
    } finally {
      templateBusy = false;
    }
  }

  async function refreshStandStatus() {
    lastStatusAt = Date.now();
    try {
      const data = await api.stand.status();
      const changed =
        standEnabled !== !!data.enabled || standToken !== (data.token || '');
      standEnabled = !!data.enabled;
      standToken = data.token || '';
      standCount = data.stand_count ?? 0;
      if (changed) {
        pollSeconds = standEnabled ? 3 : 6;
        nextIn = pollSeconds;
        await renderQr();
      }
      return true;
    } catch {
      // admin değilse veya hata: kontroller gizli kalır
      return false;
    }
  }

  async function toggleStand() {
    if (standBusy) return;
    standBusy = true;
    pollError = '';
    try {
      const data = await api.stand.toggle({ enabled: !standEnabled });
      standEnabled = !!data.enabled;
      standToken = data.token || '';
      standCount = data.stand_count ?? 0;
      pollSeconds = standEnabled ? 3 : 6;
      nextIn = pollSeconds;
      await renderQr();
      flashAttract(
        standEnabled
          ? 'Ziyaretçi QR’ı açıldı — telefonlar /stand sayfasına gider.'
          : 'Ziyaretçi QR’ı kapandı.',
      );
    } catch (err) {
      pollError = err.message || 'Stant açılamadı.';
    } finally {
      standBusy = false;
    }
  }

  async function clearStand() {
    if (standBusy) return;
    standBusy = true;
    try {
      const res = await api.stand.clear();
      await refreshStandStatus();
      await tick(true);
      flashAttract(
        res?.deleted
          ? `${res.deleted} ziyaretçi kartı kaldırıldı.`
          : 'Kaldırılacak ziyaretçi kartı yoktu.',
      );
    } catch (err) {
      pollError = err.message || 'Temizlenemedi.';
    } finally {
      standBusy = false;
    }
  }

  async function removeSpot(id) {
    if (standBusy) return;
    standBusy = true;
    try {
      await api.stand.remove(id);
      await refreshStandStatus();
      await tick(true);
      flashAttract('Kart duvardan kaldırıldı.');
    } catch (err) {
      pollError = err.message || 'Kart kaldırılamadı.';
    } finally {
      standBusy = false;
    }
  }

  async function resetExhibition() {
    if (resetBusy) return;
    if (
      !window.confirm(
        'Sergi geçmişi ve test/ziyaretçi kartları silinsin mi? IMAP ve manuel başvurular korunur.',
      )
    )
      return;
    resetBusy = true;
    pollError = '';
    try {
      const res = await api.applications.exhibitionReset();
      if (attractMode) stopAttract();
      events = [];
      flashIds = new Set();
      lastEventId = 0;
      latestApps = [];
      lastSeenAppId = null;
      await refreshStandStatus();
      await tick(true);
      flashAttract(
        `${res?.cleared_cards ?? 0} kart, ${res?.cleared_events ?? 0} geçmiş kaydı silindi.`,
      );
    } catch (err) {
      pollError = err.message || 'Sergi sıfırlanamadı.';
    } finally {
      resetBusy = false;
    }
  }

  async function launchSample(manual = true) {
    if (sampleBusy) return;
    const samples = templatesForTaxonomy($taxonomy);
    if (!samples.length) {
      flashAttract('Örnek için önce Atölye’de bir şablon/şerit seçin.');
      return;
    }
    sampleBusy = true;
    const sample = samples[sampleCursor % samples.length];
    sampleCursor += 1;
    try {
      await api.testEmail.send({
        name: sample.name || 'Sergi Örneği',
        email: sample.email || 'ornek@sergi.local',
        position: sample.position || '',
        subject: sample.subject,
        body: sample.body,
      });
      await tick(true);
      if (manual) flashAttract('Örnek kart duvara eklendi.');
    } catch (err) {
      pollError = err.message || 'Örnek gönderilemedi.';
    } finally {
      sampleBusy = false;
    }
  }

  function startAttract() {
    attractMode = true;
    clearInterval(attractTimer);
    attractTimer = setInterval(() => {
      if (attractMode && running && !polling) launchSample(false);
    }, ATTRACT_INTERVAL_MS);
    flashAttract('Oto vitrin açık: 25 saniyede bir örnek kart eklenir.');
  }

  function stopAttract() {
    attractMode = false;
    clearInterval(attractTimer);
    attractTimer = null;
  }

  function toggleAttract() {
    if (attractMode) {
      stopAttract();
      flashAttract('Oto vitrin durduruldu.');
    } else {
      startAttract();
    }
  }

  function isTypingTarget(target) {
    const tag = target?.tagName?.toLowerCase();
    return (
      tag === 'input' || tag === 'textarea' || tag === 'select' || target?.isContentEditable
    );
  }

  function handleGlobalKey(event) {
    if (isTypingTarget(event.target) || !isAdmin) return;
    if (event.key === 'd' || event.key === 'D') launchSample(true);
    if (event.key === 'o' || event.key === 'O') toggleAttract();
    if (event.key === 'n' || event.key === 'N') {
      if (standCount > 0) clearStand();
    }
  }

  async function tick(force = false) {
    if (polling) return;
    if (!running && !force) return;
    polling = true;
    try {
      const data = await api.applications.activity(lastEventId);
      if (data.events?.length) {
        const ids = data.events.map((event) => event.id);
        const initialBatch = lastEventId === 0 && events.length === 0;
        events = [...events, ...data.events].slice(-200);
        if (!initialBatch) {
          flashIds = new Set([...flashIds, ...ids]);
          setTimeout(() => {
            const remaining = new Set(flashIds);
            ids.forEach((id) => remaining.delete(id));
            flashIds = remaining;
          }, 2600);
        }
      }
      if (typeof data.latest_event_id === 'number') {
        lastEventId = Math.max(lastEventId, data.latest_event_id);
      }
      const apps = data.latest_applications ?? [];
      latestApps = apps;
      const newest = apps[0];
      if (newest?.source === 'stand' && newest.id !== lastSeenAppId) {
        lastSeenAppId = newest.id;
        if (attractMode) {
          stopAttract();
          flashAttract('Ziyaretçi geldi — oto vitrin duraklatıldı.');
        }
      }
      summary = await api.applications.summary();
      lastUpdate = new Date();
      pollError = '';

      if (isAdmin && Date.now() - lastStatusAt > 10000) {
        await refreshStandStatus();
      }

      if (imapConfigured && Date.now() - lastSyncAt > SYNC_MIN_INTERVAL_MS && !syncInFlight) {
        lastSyncAt = Date.now();
        syncInFlight = true;
        syncState = 'senkron…';
        api.imap
          .sync()
          .then((res) => {
            syncState = `senkron ✓ ${res.saved ?? 0} yeni`;
          })
          .catch(() => {
            syncState = 'senkron atlandı';
          })
          .finally(() => {
            syncInFlight = false;
          });
      }
    } catch (err) {
      pollError = err.message || 'Akış alınamadı.';
    } finally {
      polling = false;
      nextIn = pollSeconds;
    }
  }

  async function toggleFullscreen() {
    try {
      if (!document.fullscreenElement) await rootEl?.requestFullscreen();
      else await document.exitFullscreen();
    } catch {
      // tarayıcı izin vermezse görünüm aynı kalır
    }
  }

  function handleFullscreenChange() {
    isFullscreen = !!document.fullscreenElement;
  }

  onMount(async () => {
    document.addEventListener('fullscreenchange', handleFullscreenChange);
    window.addEventListener('keydown', handleGlobalKey);

    const settings = await api.imap.getSettings().catch(() => null);
    imapConfigured = !!settings?.host;

    try {
      const me = await api.auth.me();
      isAdmin = me?.role_code === 'admin';
    } catch {
      isAdmin = false;
    }
    if (isAdmin) {
      await Promise.all([refreshStandStatus(), refreshTemplates()]);
      if (standEnabled) {
        pollSeconds = 3;
        nextIn = pollSeconds;
      }
    }
    await loadTaxonomy();
    await renderQr();
    await tick(true);

    countdownTimer = setInterval(() => {
      if (!running) return;
      nextIn -= 1;
      if (nextIn <= 0) tick();
    }, 1000);
  });

  onDestroy(() => {
    clearInterval(countdownTimer);
    clearInterval(attractTimer);
    clearTimeout(attractNoticeTimer);
    window.removeEventListener('keydown', handleGlobalKey);
    document.removeEventListener('fullscreenchange', handleFullscreenChange);
  });

  $effect(() => {
    const count = events.length;
    if (count && terminalEl) terminalEl.scrollTop = terminalEl.scrollHeight;
  });
</script>

<svelte:head>
  <title>Sergi Modu — Canlı Akış</title>
</svelte:head>

<div class="exhibition" bind:this={rootEl}>
  <header class="exh-header">
    <div class="brand-block">
      <BrandMark size={32} animated />
      <div class="brand-copy">
        <span class="mono-label kicker">TASNİF · Sergi Modu</span>
        <h1 class="display page-title">Canlı Pipeline</h1>
      </div>
      <span class="loop-state mono-label" role="status" aria-live="polite">
        <span class="dot" class:live={running && !polling} class:busy={polling}></span>
        {#if polling}
          çekiliyor…
        {:else if running}
          CANLI · {nextIn} sn
        {:else}
          DURAKLATILDI
        {/if}
      </span>
    </div>

    <div class="header-actions">
      <button
        type="button"
        class="ctrl-btn"
        aria-pressed={!running}
        onclick={() => (running = !running)}
      >
        {running ? 'Duraklat' : 'Başlat'}
      </button>
      <button type="button" class="ctrl-btn ctrl-red" onclick={() => tick(true)}>
        <EyeGlyph size={16} animated={polling} />
        Şimdi Çek
      </button>
      <button type="button" class="ctrl-btn" onclick={toggleFullscreen}>
        {isFullscreen ? 'Tam Ekrandan Çık' : 'Tam Ekran'}
      </button>
    </div>
  </header>

  <ol class="pipeline-steps" aria-label="Sistem nasıl çalışır">
    {#each PIPELINE_STEPS as step, index}
      <li class="pipeline-step">
        <span class="step-no mono-label">{String(index + 1).padStart(2, '0')}</span>
        <span class="step-copy">
          <strong class="step-title">{step.title}</strong>
          <span class="step-text mono-meta">{step.text}</span>
        </span>
      </li>
    {/each}
  </ol>

  <section class="exh-console" aria-label="Sergi postası ve kontroller">
    <div class="console-left">
      <div class="qr-box" class:qr-empty={!qrSvg}>
        {#if qrSvg}
          {@html qrSvg}
        {:else}
          <span class="qr-fallback mono-label">QR<br />yok</span>
        {/if}
      </div>
      <div class="address-block">
        <span class="mono-label console-kicker">
          {qrMeta.label} · {qrMeta.mode === 'stand' ? 'ziyaretçi formu' : 'canlı pipeline'}
        </span>
        {#if qrMeta.mode === 'mail'}
          <a class="strip-address" href={qrMeta.url} title="Sergi maili yaz">{qrMeta.address}</a>
        {:else}
          <a class="strip-address" href={qrMeta.url} target={qrMeta.url.startsWith('mailto:') ? undefined : '_blank'} rel="noopener">{qrMeta.address}</a>
        {/if}
        <span class="mono-meta strip-sub">{qrMeta.hint}</span>
        <div class="console-links">
          {#if isAdmin}
            <a class="console-link mono-label" href="/test-email">Test e-postası gönder →</a>
          {/if}
          {#if syncState}<span class="mono-meta">· {syncState}</span>{/if}
          {#if lastUpdate}
            <span class="mono-meta">· son çekim {lastUpdate.toLocaleTimeString('tr-TR', { hour12: false })}</span>
          {/if}
        </div>
      </div>
    </div>

    <div class="console-right">
      {#if attractNotice}
        <span class="attract-notice mono-label" role="status" aria-live="polite">{attractNotice}</span>
      {/if}
      {#if isAdmin}
        <div class="stand-controls" aria-label="Stant kontrolleri">
          <label class="template-picker">
            <span class="mono-label">Şablon</span>
            <select
              value={activeTemplate}
              onchange={changeTemplate}
              aria-label="Sergi şablonu"
              disabled={templateBusy || !workspaceTemplates.length}
            >
              <option value="" disabled>Şablon seç…</option>
              {#each workspaceTemplates as template (template.key)}
                <option value={template.key}>
                  {template.name}{template.custom ? ' · özel' : ''}{template.active ? ' ✓' : ''}
                </option>
              {/each}
            </select>
          </label>
          <button
            type="button"
            class="ctrl-btn"
            class:ctrl-on={standEnabled}
            disabled={standBusy}
            onclick={toggleStand}
          >
            Ziyaretçi QR: {standEnabled ? 'Açık' : 'Kapalı'}
          </button>
          <button
            type="button"
            class="ctrl-btn"
            class:ctrl-on={attractMode}
            onclick={toggleAttract}
          >
            Oto Vitrin: {attractMode ? 'Açık' : 'Kapalı'} (O)
          </button>
          <button
            type="button"
            class="ctrl-btn"
            disabled={sampleBusy}
            onclick={() => launchSample(true)}
          >
            Örnek Fırlat (D)
          </button>
          <button
            type="button"
            class="ctrl-btn"
            disabled={standBusy || standCount === 0}
            onclick={clearStand}
          >
            Ziyaretçi Temizle ({standCount}) (N)
          </button>
          <button
            type="button"
            class="ctrl-btn ctrl-red"
            disabled={resetBusy}
            onclick={resetExhibition}
            title="Test/ziyaretçi kartlarını ve terminal geçmişini siler"
          >
            {resetBusy ? 'Sıfırlanıyor…' : 'Sergiyi Sıfırla'}
          </button>
        </div>
      {:else}
        <p class="mono-meta guest-hint">
          Akışı izle; katılmak için QR’ı okutup {EXHIBITION_MAIL_ADDRESS} adresine mail gönder.
        </p>
      {/if}
    </div>
  </section>

  {#if pollError}
    <p class="poll-error mono-meta" role="alert">
      <span>Akış hatası: {pollError}</span>
      <button type="button" class="inline-retry" onclick={() => tick(true)}>Tekrar dene</button>
    </p>
  {/if}

  <div class="exh-grid">
    <section class="terminal-panel" aria-label="Canlı pipeline terminali">
      <div class="panel-head terminal-head">
        <span class="mono-label term-title"><EyeGlyph size={15} animated={running} /> Canlı pipeline</span>
        <span class="term-count">{events.length} satır · {running ? 'takip ediliyor' : 'duraklatıldı'}</span>
      </div>
      <div class="terminal-body" bind:this={terminalEl}>
        {#if events.length === 0}
          <p class="term-line term-muted">$ akış bekleniyor… İlk maili gönder veya Örnek Fırlat’a bas.</p>
        {:else}
          {#each events as event (event.id)}
            {@const line = termParts(event)}
            <p class="term-line" class:flash={flashIds.has(event.id)} data-step={line.step}>
              <span class="term-time">[{line.time}]</span>
              <span class="term-tag t-{line.step}">{line.prefix}</span>
              <span class="term-text">{line.text}</span>
            </p>
          {/each}
        {/if}
      </div>
    </section>

    <section class="right-panel" aria-label="Son gelen ve kategori tahtası">
      {#if spot}
        <article
          class="spot-card"
          class:fresh={isNew(spot)}
          data-cat={spotMeta?.key ?? 'unclassified'}
          aria-label="Son sınıflandırılan kart"
        >
          <div class="spot-head">
            <span class="mono-label spot-kicker"><EyeGlyph size={14} /> Son sınıflandırılan</span>
            {#if isNew(spot)}<span class="new-badge">YENİ</span>{/if}
            {#if spot.source === 'stand'}
              <span class="source-flag mono-label">Ziyaretçi</span>
            {/if}
            {#if isAdmin && spot.source === 'stand'}
              <button
                type="button"
                class="ctrl-btn spot-remove"
                disabled={standBusy}
                onclick={() => removeSpot(spot.id)}
              >
                Kartı Kaldır
              </button>
            {/if}
            <span class="mono-meta spot-time">{formatDateTime(spot.created_at)}</span>
          </div>
          <h2 class="spot-subject">{spot.subject || '(konusuz)'}</h2>
          <p class="spot-sender mono-meta">
            {spot.sender_name || spot.sender_email || 'Sergi Ziyaretçisi'}
            {#if spot.sender_name && spot.sender_email && !spot.sender_email.endsWith('@sergi.local')}
              &lt;{spot.sender_email}&gt;
            {/if}
          </p>
          <div class="spot-row">
            <CategoryChip
              categoryValue={spot.manual_category === 'unclassified'
                ? ''
                : spot.manual_category || spot.predicted_category}
            />
            <span class="conf-pill mono">
              GÜVEN {formatPercent(spot.confidence_score)}
            </span>
            <span class="adapter-pill mono">{spotAdapter}</span>
            {#if spot.attachment_count > 0}
              <span class="mono-meta">· {spot.attachment_count} ek</span>
            {/if}
          </div>
          {#if spotTrace}
            <p class="spot-xray mono-meta">
              {spotTrace.latency_ms} ms
              {#if secondMatch}
                · 2. aday: {secondMatch.label} {formatPercent(secondMatch.score)}
              {/if}
              {#if spotTrace.signals?.feedback_used}· öğrenildi{/if}
            </p>
          {/if}
          {#if spot.prediction_reason?.length}
            <div class="reason-row">
              {#each spot.prediction_reason.slice(0, 6) as reason}
                <span class="reason-chip">{reason}</span>
              {/each}
            </div>
          {/if}
          {#if spot.extracted_data?.skills?.length}
            <div class="skills-row mono-meta">
              <span>Beceri:</span>
              {#each spot.extracted_data.skills.slice(0, 8) as skill}
                <span class="skill-chip">{skill}</span>
              {/each}
            </div>
          {/if}
        </article>
      {:else}
        <article class="spot-card spot-empty">
          <span class="mono-label">Son sınıflandırılan</span>
          <p>Henüz kart yok. QR’ı okutup mail gönder veya yönetici örnek fırlatsın.</p>
        </article>
      {/if}

      <div class="board-feed">
        <div class="board" aria-label="Kategori sayaçları">
          {#each columnDefs as column (column.groupKey)}
            <div
              class="board-tile"
              class:zero={countFor(column) === 0}
              style="border-left-color: var(--cat-{column.key}-solid, var(--ink))"
              data-cat={column.key}
            >
              <span class="tile-top">
                <CategoryIcon icon={column.icon} size={15} />
                <span class="tile-name mono-label">
                  {column.groupKey === 'unclassified' ? 'Sınıflandırılmamış' : column.short}
                </span>
              </span>
              <span class="tile-count">{countFor(column)}</span>
            </div>
          {/each}
        </div>

        <div class="feed" aria-label="Son gelen kartlar">
          <div class="feed-head">
            <span class="mono-label feed-title">Son gelen kartlar</span>
            <span class="mono-meta">{totalCount} kart</span>
          </div>
          {#each latestApps.slice(0, 6) as app (app.id)}
            <div class="feed-row" class:fresh={isNew(app)}>
              <span
                class="feed-cat"
                style="background: var(--cat-{metaFor(
                  $taxonomy,
                  app.manual_category === 'unclassified'
                    ? ''
                    : app.manual_category || app.predicted_category,
                ).key}-solid, var(--ink))"
              ></span>
              <span class="feed-main">
                <span class="feed-subject">{app.subject || '(konusuz)'}</span>
                <span class="mono-meta feed-meta">
                  {app.sender_name || app.sender_email || 'Sergi Ziyaretçisi'} · {timeOf(app.created_at)}
                </span>
              </span>
              {#if isNew(app)}<span class="new-badge small">YENİ</span>{/if}
            </div>
          {:else}
            <p class="mono-meta feed-empty">Kart yok.</p>
          {/each}
        </div>
      </div>
    </section>
  </div>
</div>

<style>
  .exhibition {
    height: calc(100dvh - 148px);
    min-height: 580px;
    display: flex;
    flex-direction: column;
    gap: var(--space-3);
  }

  .exhibition:fullscreen {
    height: 100dvh;
    padding: var(--space-4);
    background: var(--paper);
    min-height: 0;
  }

  .exh-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--space-3);
    flex-wrap: wrap;
  }

  .brand-block {
    display: flex;
    align-items: center;
    gap: var(--space-3);
    min-width: 0;
  }

  .brand-copy {
    display: flex;
    flex-direction: column;
    gap: 1px;
    min-width: 0;
  }

  .kicker {
    color: var(--muted);
  }

  .page-title {
    font-size: clamp(22px, 2.6vw, 30px);
    line-height: 1;
    margin: 0;
  }

  .loop-state {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    color: var(--muted);
    border: 1px solid var(--hairline);
    background: var(--card);
    padding: 5px 9px;
    margin-left: var(--space-2);
    white-space: nowrap;
  }

  .dot {
    width: 8px;
    height: 8px;
    background: var(--muted);
    display: inline-block;
  }

  .dot.live {
    background: var(--success-text);
  }

  .dot.busy {
    background: var(--signal);
    animation: blink 0.8s steps(2) infinite;
  }

  @keyframes blink {
    50% { opacity: 0.2; }
  }

  .header-actions {
    display: flex;
    gap: var(--space-2);
    flex-wrap: wrap;
  }

  .ctrl-btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 7px;
    min-height: 40px;
    padding: 0 12px;
    border: 1px solid var(--ink);
    border-radius: 0;
    background: var(--card);
    color: var(--ink);
    font-family: var(--font-mono);
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.04em;
    transition:
      background-color 0.14s ease,
      color 0.14s ease,
      border-color 0.14s ease,
      transform 0.14s cubic-bezier(0.22, 1, 0.36, 1),
      box-shadow 0.14s cubic-bezier(0.22, 1, 0.36, 1);
  }

  .ctrl-btn:hover:not(:disabled) {
    background: var(--ink);
    color: var(--paper);
    transform: translate(-2px, -2px);
    box-shadow: 4px 4px 0 var(--hard-shadow);
  }

  .ctrl-btn:active:not(:disabled) {
    transform: translate(1px, 1px);
    box-shadow: 1px 1px 0 var(--hard-shadow);
  }

  .ctrl-btn:focus-visible,
  .inline-retry:focus-visible,
  .strip-address:focus-visible,
  .console-link:focus-visible {
    outline: 2px solid var(--signal);
    outline-offset: 2px;
  }

  .ctrl-btn:disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }

  .ctrl-red {
    background: var(--signal);
    border-color: var(--signal);
    color: #fff;
  }

  .ctrl-red:hover:not(:disabled) {
    background: var(--signal);
    border-color: var(--signal);
    color: #fff;
  }

  .ctrl-on {
    background: var(--success-bg);
    color: var(--success-text);
    border-color: var(--success-text);
  }

  .ctrl-on:hover:not(:disabled) {
    background: var(--success-text);
    color: #fff;
  }

  .pipeline-steps {
    display: grid;
    grid-template-columns: repeat(5, minmax(0, 1fr));
    gap: 8px;
    margin: 0;
    padding: 0;
    list-style: none;
  }

  .pipeline-step {
    display: flex;
    align-items: flex-start;
    gap: 8px;
    border: 1px solid var(--hairline);
    border-top: 2px solid var(--ink);
    background: var(--card);
    padding: 8px 10px;
    min-width: 0;
  }

  .step-no {
    color: var(--signal-text);
    flex: 0 0 auto;
    font-size: 10px;
  }

  .step-copy {
    display: flex;
    flex-direction: column;
    gap: 2px;
    min-width: 0;
  }

  .step-title {
    font-size: 12px;
    line-height: 1.2;
  }

  .step-text {
    color: var(--muted);
    font-size: 10px;
    line-height: 1.35;
    overflow-wrap: anywhere;
  }

  .exh-console {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--space-4);
    border: 1px solid var(--hairline);
    background: var(--card);
    padding: 10px 14px;
    flex-wrap: wrap;
  }

  .console-left {
    display: flex;
    align-items: center;
    gap: var(--space-3);
    min-width: 0;
    flex: 1 1 360px;
  }

  .qr-box {
    background: #fff;
    border: 1px solid var(--ink);
    padding: 3px;
    line-height: 0;
    flex: 0 0 auto;
  }

  .qr-box :global(svg) {
    display: block;
    width: 72px;
    height: 72px;
  }

  .qr-empty {
    width: 78px;
    height: 78px;
    display: flex;
    align-items: center;
    justify-content: center;
  }

  .qr-fallback {
    color: #171410;
  }

  .address-block {
    display: flex;
    flex-direction: column;
    gap: 2px;
    min-width: 0;
  }

  .console-kicker {
    color: var(--muted);
  }

  .strip-address {
    font-family: var(--font-mono);
    font-size: clamp(15px, 1.8vw, 20px);
    font-weight: 700;
    letter-spacing: 0.01em;
    color: var(--ink);
    text-decoration: none;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .strip-address:hover {
    text-decoration: underline;
    text-underline-offset: 3px;
  }

  .strip-sub {
    color: var(--muted);
  }

  .console-links {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 6px;
    margin-top: 2px;
    color: var(--muted);
  }

  .console-link {
    color: var(--signal-text);
    text-decoration: none;
    font-weight: 600;
  }

  .console-link:hover {
    text-decoration: underline;
    text-underline-offset: 3px;
  }

  .console-right {
    display: flex;
    flex-direction: column;
    align-items: flex-end;
    gap: 6px;
    min-width: 0;
  }

  .stand-controls {
    display: flex;
    gap: 6px;
    flex-wrap: wrap;
    justify-content: flex-end;
    align-items: center;
  }

  .template-picker {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    min-width: 0;
  }

  .template-picker select {
    min-height: 40px;
    max-width: 210px;
    border: 1px solid var(--ink);
    border-radius: 0;
    background: var(--card);
    color: var(--ink);
    font-family: var(--font-mono);
    font-size: 11px;
    font-weight: 600;
    padding: 0 8px;
  }

  .template-picker select:disabled {
    opacity: 0.55;
  }

  .guest-hint {
    margin: 0;
    color: var(--muted);
  }

  .attract-notice {
    background: var(--signal);
    color: #fff;
    padding: 3px 8px;
    font-size: 10px;
    animation: rise 0.3s ease-out;
  }

  .poll-error {
    margin: 0;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--space-3);
    color: var(--error-text);
    border: 1px solid var(--error-text);
    background: var(--error-bg);
    padding: 6px 10px;
  }

  .inline-retry {
    border: 1px solid currentColor;
    background: transparent;
    color: inherit;
    border-radius: 0;
    min-height: 32px;
    padding: 0 10px;
    font-family: var(--font-mono);
    font-size: 10px;
    font-weight: 700;
  }

  .exh-grid {
    flex: 1;
    min-height: 0;
    display: grid;
    grid-template-columns: minmax(0, 42fr) minmax(0, 58fr);
    gap: var(--space-3);
  }

  /* Terminal her temada koyu kalır: okunabilirlik ve gerçekçilik */
  .terminal-panel {
    min-height: 0;
    display: flex;
    flex-direction: column;
    border: 1px solid var(--ink);
    background: #171410;
    color: #f4f0e6;
  }

  .terminal-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--space-2);
    border-bottom: 1px solid #3a352c;
    padding: 9px 12px;
    background: #1d1a16;
  }

  .term-title {
    color: #f4f0e6;
    display: inline-flex;
    align-items: center;
    gap: 7px;
  }

  .term-count {
    font-family: var(--font-mono);
    font-size: 10px;
    color: #b8ae9c;
  }

  .terminal-body {
    flex: 1;
    overflow-y: auto;
    padding: 10px 12px;
    scrollbar-color: #5c5548 #171410;
  }

  .term-line {
    display: flex;
    align-items: baseline;
    gap: 8px;
    overflow-wrap: anywhere;
    margin: 0 0 5px;
    font-family: var(--font-mono);
    font-size: 12.5px;
    line-height: 1.5;
    white-space: normal;
    word-break: break-word;
    color: #f4f0e6;
  }

  .term-time {
    color: #9b927f;
    flex: 0 0 auto;
    font-size: 11px;
  }

  .term-tag {
    flex: 0 0 54px;
    color: #f0c674;
    font-weight: 700;
    font-size: 11px;
    letter-spacing: 0.03em;
  }

  .t-classified,
  .t-saved {
    color: #7ec699;
  }

  .t-parsed,
  .t-cleaned,
  .t-extracted,
  .t-attachment_extracted {
    color: #82b1ff;
  }

  .t-fetched,
  .t-received {
    color: #f0c674;
  }

  .t-filtered {
    color: #ff9e80;
  }

  .t-manual_corrected,
  .t-status_changed {
    color: #ff9e80;
  }

  .term-text {
    min-width: 0;
    flex: 1;
  }

  .term-line.flash {
    animation: term-flash 2.6s ease-out;
  }

  @keyframes term-flash {
    0% {
      background: #d92b1f;
      color: #fff;
    }
    100% {
      background: transparent;
    }
  }

  .term-muted {
    color: #b8ae9c;
  }

  .right-panel {
    min-height: 0;
    display: grid;
    grid-template-rows: auto 1fr;
    gap: var(--space-3);
  }

  .spot-card {
    border: 1px solid var(--hairline);
    border-top: 6px solid var(--cat-color-solid, var(--signal));
    background: var(--card);
    padding: 12px 16px;
    display: flex;
    flex-direction: column;
    gap: 5px;
    min-width: 0;
    animation: rise 0.35s var(--ease-out-expo, ease-out);
  }

  .spot-card.fresh {
    box-shadow: 4px 4px 0 var(--hard-shadow);
  }

  .spot-empty {
    border-top-color: var(--muted);
    color: var(--muted);
  }

  .spot-head {
    display: flex;
    align-items: center;
    gap: var(--space-2);
    flex-wrap: wrap;
  }

  .spot-kicker {
    color: var(--muted);
    display: inline-flex;
    align-items: center;
    gap: 6px;
  }

  .spot-time {
    margin-left: auto;
    color: var(--muted);
  }

  .new-badge {
    background: var(--signal);
    color: #fff;
    font-family: var(--font-mono);
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 0.05em;
    padding: 2px 6px;
  }

  .new-badge.small {
    font-size: 9px;
    padding: 1px 5px;
  }

  .source-flag {
    border: 1px solid var(--hairline);
    background: var(--paper);
    color: var(--muted);
    padding: 1px 6px;
    font-size: 9.5px;
  }

  .spot-remove {
    min-height: 30px;
    padding: 0 8px;
    font-size: 10px;
  }

  .spot-subject {
    overflow-wrap: anywhere;
    word-break: break-word;
    font-size: 22px;
    font-weight: 800;
    font-stretch: 112%;
    line-height: 1.2;
    margin: 0;
  }

  .spot-sender {
    margin: 0;
    color: var(--muted);
    overflow-wrap: anywhere;
  }

  .spot-row {
    display: flex;
    align-items: center;
    gap: var(--space-2);
    flex-wrap: wrap;
  }

  .conf-pill {
    border: 1px solid var(--hairline);
    padding: 2px 8px;
    font-size: 11px;
    font-weight: 600;
  }

  .adapter-pill {
    background: var(--ink);
    color: var(--paper);
    padding: 2px 8px;
    font-size: 11px;
    font-weight: 600;
  }

  .spot-xray {
    margin: 0;
    color: var(--muted);
    border-top: 1px solid var(--hairline);
    padding-top: 4px;
  }

  .reason-row,
  .skills-row {
    display: flex;
    align-items: center;
    gap: 6px;
    flex-wrap: wrap;
  }

  .reason-chip,
  .skill-chip {
    border: 1px solid var(--hairline);
    background: var(--paper);
    padding: 1px 6px;
    font-size: 11px;
    font-weight: 600;
    font-family: var(--font-mono);
  }

  .skill-chip {
    border-style: dashed;
    color: var(--muted);
  }

  .board-feed {
    min-height: 0;
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
    gap: var(--space-3);
  }

  .board {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
    grid-auto-rows: 1fr;
    gap: 6px;
    min-height: 0;
  }

  .board-tile {
    border: 1px solid var(--hairline);
    background: var(--card);
    padding: 6px 9px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    border-left: 5px solid var(--ink);
    min-height: 0;
    min-width: 0;
  }

  .board-tile.zero {
    opacity: 0.72;
  }

  .tile-top {
    display: flex;
    align-items: center;
    gap: 4px;
    min-width: 0;
  }

  .tile-name {
    font-size: 9.5px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .tile-count {
    font-weight: 900;
    font-stretch: 122%;
    font-size: 24px;
    line-height: 1;
  }

  .feed {
    border: 1px solid var(--hairline);
    background: var(--card);
    padding: 10px;
    overflow-y: auto;
    display: flex;
    flex-direction: column;
    gap: 6px;
    min-height: 0;
    min-width: 0;
  }

  .feed-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: var(--space-2);
  }

  .feed-title {
    color: var(--muted);
  }

  .feed-row {
    display: flex;
    align-items: center;
    gap: var(--space-2);
    border-bottom: 1px solid var(--hairline);
    padding-bottom: 5px;
    min-width: 0;
  }

  .feed-row:last-child {
    border-bottom: 0;
    padding-bottom: 0;
  }

  .feed-cat {
    width: 4px;
    height: 28px;
    flex: 0 0 auto;
  }

  .feed-main {
    display: flex;
    flex-direction: column;
    min-width: 0;
    flex: 1;
  }

  .feed-subject {
    min-width: 0;
    overflow-wrap: anywhere;
    font-weight: 600;
    font-size: 12.5px;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .feed-meta {
    color: var(--muted);
    overflow-wrap: anywhere;
  }

  .feed-empty {
    color: var(--muted);
  }

  @media (max-width: 1040px) {
    .exhibition {
      height: auto;
      min-height: 0;
    }

    .exh-grid {
      grid-template-columns: minmax(0, 1fr);
    }

    .terminal-panel {
      height: 340px;
    }

    .right-panel {
      grid-template-rows: auto auto;
    }

    .console-right {
      align-items: flex-start;
    }

    .stand-controls {
      justify-content: flex-start;
    }

    .pipeline-steps {
      grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
    }
  }

  @media (max-width: 680px) {
    .exhibition {
      gap: 10px;
    }

    .brand-block {
      flex-wrap: wrap;
    }

    .loop-state {
      margin-left: 0;
    }

    .exh-console {
      padding: 10px;
      gap: 10px;
    }

    .console-left {
      flex-basis: 100%;
    }

    .qr-box :global(svg) {
      width: 64px;
      height: 64px;
    }

    .console-right {
      width: 100%;
    }

    .stand-controls {
      width: 100%;
      justify-content: flex-start;
    }

    .template-picker {
      flex: 1 1 100%;
    }

    .template-picker select {
      flex: 1;
      max-width: none;
    }

    .stand-controls .ctrl-btn,
    .header-actions .ctrl-btn {
      flex: 1 1 auto;
    }

    .terminal-head {
      flex-wrap: wrap;
      gap: 4px;
    }

    .spot-card {
      padding: 12px;
    }

    .spot-subject {
      font-size: 20px;
    }

    .board-feed {
      grid-template-columns: minmax(0, 1fr);
    }

    .term-line {
      font-size: 12px;
      flex-wrap: wrap;
      gap: 2px 6px;
    }

    .term-tag {
      flex-basis: auto;
    }

    .pipeline-steps {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }
  }
</style>
