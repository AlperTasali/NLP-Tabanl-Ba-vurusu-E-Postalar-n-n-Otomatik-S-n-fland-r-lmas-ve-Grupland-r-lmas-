<script>
  import QRCode from 'qrcode';
  import { onDestroy, onMount } from 'svelte';

  import CategoryChip from '#lib/components/CategoryChip.svelte';
  import CategoryIcon from '#lib/components/CategoryIcon.svelte';
  import { api } from '#lib/api.js';
  import { buildColumns, metaFor, taxonomy } from '#lib/taxonomy.js';
  import { terminalLine, timeOf } from '#lib/processing.js';
  import { formatDateTime, formatPercent } from '#lib/tr.js';

  let pollSeconds = $state(6);
  const columnDefs = $derived(buildColumns($taxonomy));
  const SYNC_MIN_INTERVAL_MS = 30000;

  let rootEl = $state(null);
  let terminalEl = $state(null);

  let running = $state(true);
  let polling = $state(false);
  let nextIn = $state(6);
  let lastUpdate = $state(null);
  let pollError = $state('');

  let mailboxAddress = $state('');
  let imapConfigured = $state(false);
  let qrSvg = $state('');
  let syncState = $state('');

  let events = $state([]);
  let flashIds = $state(new Set());
  let latestApps = $state([]);
  let summary = $state(null);
  let lastEventId = 0;
  let lastSyncAt = 0;

  let countdownTimer = null;

  // Stant köprüsü (yalnız admin kontrolleri)
  let isAdmin = $state(false);
  let standEnabled = $state(false);
  let standToken = $state('');
  let standCount = $state(0);
  let standBusy = $state(false);
  let lastStatusAt = 0;

  const STAND_SAMPLES = {
    student: [
      { subject: 'Vize sınavı ne zaman?', body: 'BIL 201 vize sınavı tarihi belli oldu mu? A-201 salonunda olacağını duydum.' },
      { subject: 'Hackathon kayıtları açıldı mı?', body: '36 saatlik hackathon için takım arıyorum, kayıt linki nedir?' },
      { subject: 'Yaz stajı duyurusu', body: 'Staj başvuru formu ve evraklar nerede yayınlanıyor?' },
      { subject: 'Bu hafta sonu %40 indirim!', body: 'Tüm ürünlerde kampanya var, kod: HAFTA40.' },
    ],
    hr: [
      { subject: 'Frontend Developer başvurusu', body: 'React, TypeScript ve CSS ile arayüz geliştirdim.' },
      { subject: 'Backend Developer başvurusu', body: 'Django ve PostgreSQL ile REST API yazdım.' },
      { subject: 'Data Scientist başvurusu', body: 'Python, pandas ve makine öğrenmesi ile model eğittim.' },
      { subject: 'DevOps Engineer başvurusu', body: 'Docker, Kubernetes ve CI/CD deneyimim var.' },
    ],
  };
  let sampleCursor = 0;

  // Oto vitrin (attract mode): 25 sn'de bir örnek fırlat; ziyaretçi mesajı gelince durur
  let attractMode = $state(false);
  let attractTimer = null;
  let lastStandSeen = null;
  let attractNotice = $state('');
  let attractNoticeTimer = null;

  function startAttract() {
    attractMode = true;
    clearInterval(attractTimer);
    attractTimer = setInterval(() => {
      if (attractMode && !polling) launchSample();
    }, 25000);
  }

  function stopAttract() {
    attractMode = false;
    clearInterval(attractTimer);
    attractTimer = null;
  }

  function toggleAttract() {
    if (attractMode) stopAttract();
    else startAttract();
  }

  async function renderQr(content) {
    if (!content) {
      qrSvg = '';
      return;
    }
    qrSvg = await QRCode.toString(content, {
      type: 'svg', margin: 1, width: 72,
      color: { dark: '#171410', light: '#ffffff' },
    }).catch(() => '');
  }

  async function refreshStandStatus() {
    lastStatusAt = Date.now();
    try {
      const data = await api.stand.status();
      standEnabled = data.enabled;
      standToken = data.token;
      standCount = data.stand_count;
    } catch {
      // admin değilse veya hata: kontroller gizli kalır
    }
  }

  async function toggleStand() {
    standBusy = true;
    try {
      const data = await api.stand.toggle({ enabled: !standEnabled });
      standEnabled = data.enabled;
      standToken = data.token;
      standCount = data.stand_count;
      pollSeconds = standEnabled ? 3 : 6;
      nextIn = pollSeconds;
      if (standEnabled) {
        await renderQr(`${location.origin}/stand?t=${standToken}`);
      } else {
        await renderQr(defaultQrContent());
      }
    } catch (err) {
      pollError = err.message || 'Stant açılamadı.';
    } finally {
      standBusy = false;
    }
  }

  async function clearStand() {
    standBusy = true;
    try {
      await api.stand.clear();
      await refreshStandStatus();
      await tick(true);
    } catch (err) {
      pollError = err.message || 'Temizlenemedi.';
    } finally {
      standBusy = false;
    }
  }

  async function removeSpot(id) {
    try {
      await api.stand.remove(id);
      await tick(true);
    } catch (err) {
      pollError = err.message || 'Kart kaldırılamadı.';
    }
  }

  async function launchSample() {
    const profile = $taxonomy.profile === 'student' ? 'student' : 'hr';
    const samples = STAND_SAMPLES[profile];
    const sample = samples[sampleCursor % samples.length];
    sampleCursor += 1;
    try {
      await api.testEmail.send({
        name: 'Sergi Örneği',
        email: 'ornek@sergi.local',
        subject: sample.subject,
        body: sample.body,
      });
      await tick(true);
    } catch (err) {
      pollError = err.message || 'Örnek gönderilemedi.';
    }
  }

  function isTypingTarget(target) {
    const tag = target?.tagName?.toLowerCase();
    return tag === 'input' || tag === 'textarea' || tag === 'select' || target?.isContentEditable;
  }

  function handleGlobalKey(event) {
    if (isTypingTarget(event.target) || !isAdmin) return;
    if (event.key === 'd' || event.key === 'D') launchSample();
    if (event.key === 'o' || event.key === 'O') toggleAttract();
    if (event.key === 'n' || event.key === 'N') {
      if (standCount > 0) clearStand();
    }
  }

  function defaultQrContent() {
    if (mailboxAddress && /^\S+@\S+\.\S+$/.test(mailboxAddress)) {
      return `mailto:${mailboxAddress}?subject=Sergi%20Testi`;
    }
    return '';
  }

  const spot = $derived(latestApps[0] ?? null);
  const spotAdapter = $derived.by(() => {
    if (!spot) return '-';
    const classified = [...events]
      .reverse()
      .find((e) => e.step === 'classified' && e.application?.id === spot.id);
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

  const isNew = (app) =>
    app?.created_at && Date.now() - new Date(app.created_at).getTime() < 15 * 60 * 1000;

  function countFor(column) {
    if (!summary) return 0;
    if (column.groupKey === 'unclassified') return summary.unclassified ?? 0;
    return summary.by_category?.[column.name] ?? 0;
  }

  async function tick(force = false) {
    if (polling) return;
    if (!running && !force) return;
    polling = true;
    try {
      const data = await api.applications.activity(lastEventId);
      if (data.events?.length) {
        const ids = data.events.map((e) => e.id);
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
      if (data.latest_event_id) lastEventId = data.latest_event_id;
      latestApps = data.latest_applications ?? [];
      summary = await api.applications.summary();
      if (isAdmin && Date.now() - lastStatusAt > 10000) {
        await refreshStandStatus();
      }
      const newest = latestApps[0];
      if (newest?.source === 'stand' && newest.id !== lastStandSeen) {
        lastStandSeen = newest.id;
        if (attractMode) {
          stopAttract();
          attractNotice = 'ZİYARETÇİ GELDİ — OTO VİTRİN DURAKLATILDI';
          clearTimeout(attractNoticeTimer);
          attractNoticeTimer = setTimeout(() => (attractNotice = ''), 8000);
        }
      }
      lastUpdate = new Date();
      pollError = '';

      if (imapConfigured && Date.now() - lastSyncAt > SYNC_MIN_INTERVAL_MS) {
        lastSyncAt = Date.now();
        syncState = 'senkron…';
        api.imap
          .sync()
          .then((res) => {
            syncState = `senkron ✓ ${res.saved ?? 0} yeni`;
          })
          .catch(() => {
            syncState = 'senkron atlandı';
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
      if (!document.fullscreenElement) {
        await rootEl?.requestFullscreen();
      } else {
        await document.exitFullscreen();
      }
    } catch {
      // tarayıcı izin vermezse sessizce yoksay
    }
  }

  onMount(async () => {
    const settings = await api.imap.getSettings().catch(() => null);
    imapConfigured = !!settings?.host;
    const username = settings?.username ?? '';
    const isEmail = /^\S+@\S+\.\S+$/.test(username);
    mailboxAddress = isEmail
      ? username
      : imapConfigured
        ? `demo kutusu · ${settings.host}:${settings.port}`
        : '';
    try {
      const me = await api.auth.me();
      isAdmin = me?.role_code === 'admin';
    } catch {
      isAdmin = false;
    }
    if (isAdmin) {
      await refreshStandStatus();
      if (standEnabled) {
        pollSeconds = 3;
        nextIn = pollSeconds;
      }
    }
    await renderQr(
      standEnabled && standToken
        ? `${location.origin}/stand?t=${standToken}`
        : defaultQrContent(),
    );
    window.addEventListener('keydown', handleGlobalKey);

    await tick(true);
    countdownTimer = setInterval(() => {
      if (!running) return;
      nextIn -= 1;
      if (nextIn <= 0) tick();
    }, 1000);
  });

  onDestroy(() => {
    if (countdownTimer) clearInterval(countdownTimer);
    window.removeEventListener('keydown', handleGlobalKey);
    clearInterval(attractTimer);
    clearTimeout(attractNoticeTimer);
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
  <header class="exh-strip">
    <div class="strip-left">
      {#if qrSvg}
        <div class="qr-box">{@html qrSvg}</div>
      {:else}
        <div class="qr-fallback mono-label">DEMO<br />MODU</div>
      {/if}
      <div class="address-block">
        <span class="mono-label">
          Sergi modu · {imapConfigured ? 'canlı posta kutusu' : 'demo modu'}
        </span>
        <span class="strip-address">
          {mailboxAddress || 'IMAP tanımlı değil — test başvurusu ile akış çalışır'}
        </span>
        <span class="mono-meta strip-sub">
          {standEnabled
            ? 'TELEFONUNDAN MESAJ AT, EKRANDA İZLE'
            : "QR'ı okutup bu adrese mail atın → ekranda kart olarak belirsin."}
        </span>
      </div>
    </div>

    <div class="strip-controls">
      {#if attractNotice}
        <span class="attract-notice mono-label">{attractNotice}</span>
      {/if}
      {#if isAdmin}
        <div class="stand-controls" aria-label="Stant kontrolleri">
          <button
            type="button"
            class="ctrl-btn"
            class:ctrl-on={standEnabled}
            disabled={standBusy}
            onclick={toggleStand}
          >
            Ziyaretçi QR: {standEnabled ? 'Açık' : 'Kapalı'}
          </button>
          <button type="button" class="ctrl-btn" class:ctrl-on={attractMode} onclick={toggleAttract}>
            Oto Vitrin: {attractMode ? 'Açık' : 'Kapalı'} (O)
          </button>
          <button type="button" class="ctrl-btn" onclick={launchSample}>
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
        </div>
      {/if}
      <div class="loop-state mono-meta">
        <span class="dot" class:live={running && !polling} class:busy={polling}></span>
        {#if polling}
          çekiliyor…
        {:else if running}
          CANLI · sonraki çekim {nextIn} sn
        {:else}
          DURAKLATILDI
        {/if}
        {#if lastUpdate}<span>· son: {lastUpdate.toLocaleTimeString('tr-TR')}</span>{/if}
        {#if syncState}<span>· {syncState}</span>{/if}
      </div>
      <div class="control-buttons">
        <button type="button" class="ctrl-btn" onclick={() => (running = !running)}>
          {running ? 'Duraklat' : 'Başlat'}
        </button>
        <button type="button" class="ctrl-btn ctrl-red" onclick={() => tick(true)}>
          Şimdi Çek
        </button>
        <button type="button" class="ctrl-btn" onclick={toggleFullscreen}>
          Tam Ekran
        </button>
      </div>
    </div>
  </header>

  {#if pollError}
    <p class="poll-error mono-meta" role="alert">Akış hatası: {pollError}</p>
  {/if}

  <div class="exh-grid">
    <section class="terminal-panel" aria-label="Canlı pipeline terminali">
      <div class="panel-head terminal-head">
        <span class="mono-label term-title">Canlı pipeline</span>
        <span class="term-count">{events.length} satır</span>
      </div>
      <div class="terminal-body" bind:this={terminalEl}>
        {#if events.length === 0}
          <p class="term-line term-muted">$ akış bekleniyor…</p>
        {:else}
          {#each events as event (event.id)}
            <p class="term-line" class:flash={flashIds.has(event.id)}>
              {terminalLine(event)}
            </p>
          {/each}
        {/if}
      </div>
    </section>

    <section class="right-panel" aria-label="Son gelen ve kategori tahtası">
      {#if spot}
        <article class="spot-card">
          <div class="spot-head">
            <span class="mono-label">Son sınıflandırılan</span>
            {#if isNew(spot)}<span class="new-badge">YENİ</span>{/if}
            {#if spot.source === 'stand'}
              <button type="button" class="ctrl-btn spot-remove" onclick={() => removeSpot(spot.id)}>
                Bu Kartı Kaldır
              </button>
            {/if}
            <span class="mono-meta spot-time">{formatDateTime(spot.created_at)}</span>
          </div>
          <h2 class="spot-subject">{spot.subject || '(konusuz)'}</h2>
          <p class="spot-sender mono-meta">
            {spot.sender_name || spot.sender_email}
            {#if spot.sender_name}&lt;{spot.sender_email}&gt;{/if}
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
              {#each spot.prediction_reason as reason}
                <span class="reason-chip">{reason}</span>
              {/each}
            </div>
          {/if}
          {#if spot.extracted_data?.skills?.length}
            <div class="skills-row mono-meta">
              Beceri:
              {#each spot.extracted_data.skills.slice(0, 8) as skill}
                <span class="skill-chip">{skill}</span>
              {/each}
            </div>
          {/if}
        </article>
      {:else}
        <article class="spot-card spot-empty">
          <span class="mono-label">Son sınıflandırılan</span>
          <p>Henüz kart yok. Test E-postası ekranından bir başvuru gönderin.</p>
        </article>
      {/if}

      <div class="board-feed">
        <div class="board" aria-label="Kategori sayaçları">
          {#each columnDefs as column (column.groupKey)}
            <div class="board-tile tile-{column.key}">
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
          <span class="mono-label feed-title">Son gelen kartlar</span>
          {#each latestApps.slice(0, 5) as app (app.id)}
            <div class="feed-row">
              <span class="feed-cat cat-{metaFor($taxonomy, app.manual_category === 'unclassified' ? '' : app.manual_category || app.predicted_category).key}"></span>
              <span class="feed-main">
                <span class="feed-subject">{app.subject || '(konusuz)'}</span>
                <span class="mono-meta feed-meta">
                  {app.sender_name || app.sender_email} · {timeOf(app.created_at)}
                </span>
              </span>
              {#if isNew(app)}<span class="new-badge">YENİ</span>{/if}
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
    min-height: 540px;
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

  .exh-strip {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--space-4);
    border: var(--border);
    background: var(--card);
    padding: var(--space-2) var(--space-3);
    flex-wrap: wrap;
  }

  .strip-left {
    display: flex;
    align-items: center;
    gap: var(--space-3);
    min-width: 0;
  }

  .qr-box {
    background: #fff;
    border: var(--border);
    padding: 4px;
    line-height: 0;
    flex: 0 0 auto;
  }

  .qr-fallback {
    border: var(--border);
    padding: var(--space-2);
    text-align: center;
    color: var(--muted);
    min-width: 72px;
  }

  .address-block {
    display: flex;
    flex-direction: column;
    gap: 2px;
    min-width: 0;
  }

  .strip-address {
    font-family: var(--font-mono);
    font-size: 20px;
    font-weight: 600;
    letter-spacing: 0.02em;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .strip-sub {
    color: var(--muted);
  }

  .strip-controls {
    display: flex;
    flex-direction: column;
    align-items: flex-end;
    gap: var(--space-2);
  }

  .loop-state {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    color: var(--muted);
    font-weight: 600;
    letter-spacing: 0.04em;
  }

  .dot {
    width: 10px;
    height: 10px;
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
    50% {
      opacity: 0.2;
    }
  }

  .control-buttons {
    display: flex;
    gap: var(--space-2);
  }

  .ctrl-btn {
    min-height: 44px;
    padding: 0 var(--space-3);
    border: var(--border);
    border-radius: 0;
    background: var(--card);
    color: var(--ink);
    font-family: var(--font-mono);
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    transition:
      transform 0.12s var(--ease-out-expo),
      box-shadow 0.12s var(--ease-out-expo),
      background-color 0.12s ease,
      color 0.12s ease;
  }

  .ctrl-btn:hover:not(:disabled) {
    background: var(--ink);
    color: var(--paper);
    box-shadow: 3px 3px 0 var(--hard-shadow);
    transform: translate(-1px, -1px);
  }

  .ctrl-btn:disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }

  .ctrl-red {
    background: var(--signal);
    color: #fff;
  }

  .ctrl-red:hover:not(:disabled) {
    background: var(--signal);
    color: #fff;
  }

  .attract-notice {
    background: var(--signal);
    color: #fff;
    border: var(--border);
    padding: 2px 8px;
    animation: rise 0.3s ease-out;
  }

  .ctrl-on {
    background: var(--success-bg);
    color: var(--success-text);
    border-color: var(--success-text);
  }

  .stand-controls {
    display: flex;
    gap: var(--space-2);
    flex-wrap: wrap;
    justify-content: flex-end;
  }

  .poll-error {
    margin: 0;
    color: var(--error-text);
    border: 2px solid var(--error-text);
    background: var(--error-bg);
    padding: var(--space-1) var(--space-2);
  }

  .exh-grid {
    flex: 1;
    min-height: 0;
    display: grid;
    grid-template-columns: 35fr 65fr;
    gap: var(--space-3);
  }

  /* Terminal her temada koyu kalır: okunabilirlik ve gerçekçilik */
  .terminal-panel {
    min-height: 0;
    display: flex;
    flex-direction: column;
    border: var(--border);
    background: #171410;
    color: #f4f0e6;
  }

  .terminal-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    border-bottom: 2px solid #3a352c;
    padding: var(--space-2) var(--space-3);
    background: #1d1a16;
  }

  .term-title {
    color: #f4f0e6;
  }

  .term-count {
    font-family: var(--font-mono);
    font-size: 11px;
    color: #b8ae9c;
  }

  .terminal-body {
    flex: 1;
    overflow-y: auto;
    padding: var(--space-3);
  }

  .term-line {
    overflow-wrap: anywhere;
    margin: 0 0 4px;
    font-family: var(--font-mono);
    font-size: 12px;
    line-height: 1.5;
    white-space: pre-wrap;
    word-break: break-word;
    color: #f4f0e6;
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
    border: var(--border);
    border-top: 8px solid var(--signal);
    background: var(--card);
    padding: var(--space-3) var(--space-4);
    display: flex;
    flex-direction: column;
    gap: 6px;
    animation: rise 0.35s var(--ease-out-expo, ease-out);
  }

  .spot-empty {
    border-top-color: var(--muted);
    color: var(--muted);
  }

  .spot-head {
    display: flex;
    align-items: center;
    gap: var(--space-2);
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
    letter-spacing: 0.06em;
    padding: 2px 6px;
  }

  .spot-remove {
    min-height: 32px;
    padding: 0 var(--space-2);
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
    border: var(--border);
    padding: 2px var(--space-2);
    font-size: 11px;
    font-weight: 600;
  }

  .adapter-pill {
    background: var(--ink);
    color: var(--paper);
    padding: 2px var(--space-2);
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
    border: 2px solid var(--ink);
    background: var(--paper);
    padding: 0 var(--space-1);
    font-size: 11px;
    font-weight: 600;
    font-family: var(--font-mono);
  }

  .skill-chip {
    border-style: dashed;
    border-color: var(--muted);
    color: var(--muted);
  }

  .board-feed {
    min-height: 0;
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: var(--space-3);
  }

  .board {
    display: grid;
    grid-template-columns: 1fr 1fr;
    grid-auto-rows: 1fr;
    gap: 6px;
    min-height: 0;
  }

  .board-tile {
    border: var(--border);
    background: var(--card);
    padding: var(--space-1) var(--space-2);
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    border-left: 8px solid var(--ink);
    min-height: 0;
  }

  .tile-frontend { border-left-color: var(--cat-frontend-solid); }
  .tile-backend { border-left-color: var(--cat-backend-solid); }
  .tile-mobile { border-left-color: var(--cat-mobile-solid); }
  .tile-data { border-left-color: var(--cat-data-solid); }
  .tile-devops { border-left-color: var(--cat-devops-solid); }
  .tile-qa { border-left-color: var(--cat-qa-solid); }
  .tile-uiux { border-left-color: var(--cat-uiux-solid); }
  .tile-network { border-left-color: var(--cat-network-solid); }
  .tile-unclassified { border-left-color: var(--cat-unclassified-solid); }
  .tile-exam { border-left-color: var(--cat-exam-solid); }
  .tile-assignment { border-left-color: var(--cat-assignment-solid); }
  .tile-career { border-left-color: var(--cat-career-solid); }
  .tile-club { border-left-color: var(--cat-club-solid); }
  .tile-admin { border-left-color: var(--cat-admin-solid); }
  .tile-noise { border-left-color: var(--cat-noise-solid); }

  .tile-top {
    display: flex;
    align-items: center;
    gap: 4px;
    min-width: 0;
  }

  .tile-name {
    font-size: 10px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .tile-count {
    font-weight: 900;
    font-stretch: 122%;
    font-size: 26px;
    line-height: 1;
  }

  .feed {
    border: var(--border);
    background: var(--card);
    padding: var(--space-2);
    overflow-y: auto;
    display: flex;
    flex-direction: column;
    gap: 6px;
    min-height: 0;
  }

  .feed-title {
    color: var(--muted);
  }

  .feed-row {
    display: flex;
    align-items: center;
    gap: var(--space-2);
    border-bottom: 1px solid var(--hairline);
    padding-bottom: 4px;
  }

  .feed-cat {
    width: 10px;
    height: 26px;
    flex: 0 0 auto;
    background: var(--ink);
  }

  .feed-cat.cat-frontend { background: var(--cat-frontend-solid); }
  .feed-cat.cat-backend { background: var(--cat-backend-solid); }
  .feed-cat.cat-mobile { background: var(--cat-mobile-solid); }
  .feed-cat.cat-data { background: var(--cat-data-solid); }
  .feed-cat.cat-devops { background: var(--cat-devops-solid); }
  .feed-cat.cat-qa { background: var(--cat-qa-solid); }
  .feed-cat.cat-uiux { background: var(--cat-uiux-solid); }
  .feed-cat.cat-network { background: var(--cat-network-solid); }
  .feed-cat.cat-unclassified { background: var(--cat-unclassified-solid); }
  .feed-cat.cat-exam { background: var(--cat-exam-solid); }
  .feed-cat.cat-assignment { background: var(--cat-assignment-solid); }
  .feed-cat.cat-career { background: var(--cat-career-solid); }
  .feed-cat.cat-club { background: var(--cat-club-solid); }
  .feed-cat.cat-admin { background: var(--cat-admin-solid); }
  .feed-cat.cat-noise { background: var(--cat-noise-solid); }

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
    font-size: 13px;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .feed-meta {
    color: var(--muted);
  }

  .feed-empty {
    color: var(--muted);
  }

  @media (max-width: 1000px) {
    .exhibition {
      height: auto;
      min-height: 0;
    }

    .exh-grid {
      grid-template-columns: 1fr;
    }

    .terminal-panel {
      height: 320px;
    }

    .right-panel {
      grid-template-rows: auto auto;
    }

    .board-feed {
      grid-template-columns: 1fr;
    }

    .strip-controls {
      align-items: flex-start;
    }
  }
</style>
