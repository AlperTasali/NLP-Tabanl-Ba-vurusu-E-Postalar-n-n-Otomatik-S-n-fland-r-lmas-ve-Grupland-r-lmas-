<script>
  import QRCode from 'qrcode';
  import { onDestroy, onMount } from 'svelte';
  import { get } from 'svelte/store';

  import Banner from '#lib/components/Banner.svelte';
  import BrandMark from '#lib/components/BrandMark.svelte';
  import Button from '#lib/components/Button.svelte';
  import CategoryChip from '#lib/components/CategoryChip.svelte';
  import CategoryIcon from '#lib/components/CategoryIcon.svelte';
  import { api } from '#lib/api.js';
  import { templatesForProfile } from '#lib/mailTemplates.js';
  import { timeOf } from '#lib/processing.js';
  import { buildColumns, loadTaxonomy, metaFor, taxonomy } from '#lib/taxonomy.js';

  const SYNC_MIN_INTERVAL_MS = 30000;
  const ATTRACT_INTERVAL_MS = 25000;
  const RECENT_WINDOW_MS = 15 * 60 * 1000;

  let rootEl = $state(null);

  // checking | ok | denied | offline
  let authState = $state('checking');

  let running = $state(true);
  let polling = $state(false);
  let pollSeconds = $state(6);
  let nextIn = $state(6);
  let lastUpdate = $state(null);
  let pollError = $state('');
  let loadedOnce = $state(false);
  let isFullscreen = $state(false);

  let latestApps = $state([]);
  let summary = $state(null);
  let freshId = $state(null);
  let lastSeenAppId = null;

  let qrSvg = $state('');
  let qrUrl = $state('');
  let qrShort = $state('');
  let qrMode = $state('discover'); // stand | discover

  let lastEventId = 0;
  let lastSyncAt = 0;
  let imapConfigured = false;

  // Admin sahne araçları
  let isAdmin = $state(false);
  let standEnabled = $state(false);
  let standToken = $state('');
  let standCount = $state(0);
  let standBusy = $state(false);
  let lastStatusAt = 0;

  let toolsOpen = $state(false);
  let toolMessage = $state('');
  let toolError = $state('');
  let toolMessageTimer = null;

  // Oto vitrin: 25 sn'de bir örnek kart; ziyaretçi kartı gelince durur.
  let attractMode = $state(false);
  let attractTimer = null;
  let attractNotice = $state('');
  let attractNoticeTimer = null;

  let sampleBusy = $state(false);
  let sampleCursor = 0;

  let countdownTimer = null;
  let freshTimer = null;

  const columnDefs = $derived(buildColumns($taxonomy));
  const profile = $derived($taxonomy.profile ?? 'hr');
  const stageTitle = $derived(
    profile === 'student'
      ? 'Öğrenci Postası Duvarı'
      : profile === 'custom'
        ? 'Atölye Duvarı'
        : 'Başvuru Duvarı',
  );
  const spot = $derived(latestApps[0] ?? null);
  const totalCount = $derived(summary?.total ?? 0);

  function effectiveCode(app) {
    return app?.manual_category === 'unclassified'
      ? ''
      : app?.manual_category || app?.predicted_category || '';
  }

  function spotMeta(app) {
    return app ? metaFor($taxonomy, effectiveCode(app)) : null;
  }

  function countFor(column) {
    if (!summary) return 0;
    if (column.groupKey === 'unclassified') return summary.unclassified ?? 0;
    return summary.by_category?.[column.name] ?? 0;
  }

  function isRecent(iso) {
    if (!iso) return false;
    const created = new Date(iso).getTime();
    return Number.isFinite(created) && Date.now() - created < RECENT_WINDOW_MS;
  }

  function reasonTags(app) {
    const reasons = (app?.prediction_reason ?? [])
      .map((item) => String(item).trim())
      .filter(Boolean);
    return [...new Set(reasons)].slice(0, 4);
  }

  function notice(message) {
    toolMessage = message;
    toolError = '';
    clearTimeout(toolMessageTimer);
    toolMessageTimer = setTimeout(() => (toolMessage = ''), 4500);
  }

  function flashAttract(message) {
    attractNotice = message;
    clearTimeout(attractNoticeTimer);
    attractNoticeTimer = setTimeout(() => (attractNotice = ''), 8000);
  }

  async function renderQr() {
    const origin = typeof location !== 'undefined' ? location.origin : '';
    const host = typeof location !== 'undefined' ? location.host : 'tasnif.yilmazcs.xyz';
    const useStand = isAdmin && standEnabled && standToken;
    qrMode = useStand ? 'stand' : 'discover';
    const path = useStand ? `/stand?t=${encodeURIComponent(standToken)}` : '/discover';
    qrUrl = origin ? `${origin}${path}` : path;
    qrShort = `${host}${useStand ? '/stand' : '/discover'}`;
    if (!origin) {
      qrSvg = '';
      return;
    }
    try {
      qrSvg = await QRCode.toString(qrUrl, {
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

  async function refreshStandStatus() {
    lastStatusAt = Date.now();
    try {
      const data = await api.stand.status();
      standEnabled = !!data.enabled;
      standToken = data.token || '';
      standCount = data.stand_count ?? 0;
      return true;
    } catch {
      return false;
    }
  }

  function applyLatestApps(apps) {
    const newest = apps?.[0] ?? null;
    latestApps = apps ?? [];
    if (newest) {
      if (lastSeenAppId !== null && newest.id > lastSeenAppId) {
        freshId = newest.id;
        clearTimeout(freshTimer);
        freshTimer = setTimeout(() => {
          if (freshId === newest.id) freshId = null;
        }, 9000);
        if (newest.source === 'stand' && attractMode) {
          stopAttract();
          flashAttract('Ziyaretçi kartı geldi — oto vitrin durdu.');
        }
      }
      lastSeenAppId = Math.max(lastSeenAppId ?? 0, newest.id);
    }
  }

  function stopPollingForAuth() {
    authState = 'denied';
    clearInterval(countdownTimer);
    countdownTimer = null;
    stopAttract();
  }

  function handleFetchError(err) {
    if (err?.status === 401 || err?.status === 403) {
      stopPollingForAuth();
      return;
    }
    pollError = 'Canlı akış şu an yenilenemedi. Bağlantını kontrol edip tekrar dene.';
  }

  async function tick(force = false) {
    if (polling || authState !== 'ok') return;
    if (!running && !force) return;
    polling = true;
    try {
      const data = await api.applications.activity(lastEventId);
      if (typeof data.latest_event_id === 'number') {
        lastEventId = Math.max(lastEventId, data.latest_event_id);
      }
      applyLatestApps(data.latest_applications ?? []);
      summary = await api.applications.summary();
      lastUpdate = new Date();
      pollError = '';

      if (isAdmin && Date.now() - lastStatusAt > 12000) {
        const before = `${standEnabled}|${standToken}`;
        await refreshStandStatus();
        if (`${standEnabled}|${standToken}` !== before) {
          pollSeconds = standEnabled ? 3 : 6;
          await renderQr();
        }
      }

      if (imapConfigured && Date.now() - lastSyncAt > SYNC_MIN_INTERVAL_MS) {
        lastSyncAt = Date.now();
        api.imap.sync().catch(() => {});
      }
    } catch (err) {
      handleFetchError(err);
    } finally {
      polling = false;
      loadedOnce = true;
      nextIn = pollSeconds;
    }
  }

  async function forceRefresh() {
    if (authState !== 'ok') return;
    try {
      const data = await api.applications.activity(lastEventId);
      if (typeof data.latest_event_id === 'number') {
        lastEventId = Math.max(lastEventId, data.latest_event_id);
      }
      applyLatestApps(data.latest_applications ?? []);
      summary = await api.applications.summary();
      lastUpdate = new Date();
      pollError = '';
    } catch (err) {
      handleFetchError(err);
    }
  }

  async function boot() {
    authState = 'checking';
    pollError = '';
    try {
      const me = await api.auth.me();
      isAdmin = me?.role_code === 'admin';
    } catch (err) {
      authState = err?.status === 401 || err?.status === 403 ? 'denied' : 'offline';
      return;
    }

    authState = 'ok';

    if (!get(taxonomy).loaded) {
      await loadTaxonomy();
    }

    const settings = await api.imap.getSettings().catch(() => null);
    imapConfigured = !!settings?.host;

    if (isAdmin) {
      await refreshStandStatus();
      pollSeconds = standEnabled ? 3 : 6;
      nextIn = pollSeconds;
    }

    await renderQr();
    await tick(true);

    clearInterval(countdownTimer);
    countdownTimer = setInterval(() => {
      if (!running || authState !== 'ok') return;
      nextIn -= 1;
      if (nextIn <= 0) tick();
    }, 1000);
  }

  async function toggleStand() {
    if (standBusy) return;
    standBusy = true;
    toolError = '';
    try {
      const data = await api.stand.toggle({ enabled: !standEnabled });
      standEnabled = !!data.enabled;
      standToken = data.token || '';
      standCount = data.stand_count ?? 0;
      pollSeconds = standEnabled ? 3 : 6;
      nextIn = pollSeconds;
      await renderQr();
      notice(
        standEnabled
          ? 'Ziyaretçi QR’ı açıldı: telefonlar /stand sayfasına gider.'
          : 'Ziyaretçi QR’ı kapandı: ekranda Alanını Bul QR’ı var.',
      );
    } catch (err) {
      toolError = err?.message || 'Ziyaretçi QR’ı değiştirilemedi.';
    } finally {
      standBusy = false;
    }
  }

  async function clearStand() {
    if (standBusy) return;
    standBusy = true;
    toolError = '';
    try {
      const res = await api.stand.clear();
      await refreshStandStatus();
      await forceRefresh();
      notice(
        res?.deleted
          ? `${res.deleted} ziyaretçi kartı kaldırıldı.`
          : 'Kaldırılacak ziyaretçi kartı yoktu.',
      );
    } catch (err) {
      if (err?.status === 401) handleFetchError(err);
      else toolError = err?.message || 'Ziyaretçi kartları temizlenemedi.';
    } finally {
      standBusy = false;
    }
  }

  async function removeCard(id) {
    if (standBusy) return;
    standBusy = true;
    toolError = '';
    try {
      await api.stand.remove(id);
      await refreshStandStatus();
      await forceRefresh();
      notice('Kart duvardan kaldırıldı.');
    } catch (err) {
      if (err?.status === 401) handleFetchError(err);
      else toolError = err?.message || 'Kart kaldırılamadı.';
    } finally {
      standBusy = false;
    }
  }

  async function launchSample(manual = true) {
    if (sampleBusy || authState !== 'ok') return;
    sampleBusy = true;
    if (manual) toolError = '';
    const samples = templatesForProfile(profile === 'student' ? 'student' : 'hr');
    if (!samples.length) {
      sampleBusy = false;
      if (manual) toolError = 'Örnek kart şablonu bulunamadı.';
      return;
    }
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
      await forceRefresh();
      if (manual) notice('Örnek kart duvara eklendi.');
    } catch (err) {
      if (err?.status === 401) handleFetchError(err);
      else if (manual) toolError = err?.message || 'Örnek kart gönderilemedi.';
    } finally {
      sampleBusy = false;
    }
  }

  function startAttract() {
    attractMode = true;
    clearInterval(attractTimer);
    attractTimer = setInterval(() => {
      if (attractMode && running && authState === 'ok') launchSample(false);
    }, ATTRACT_INTERVAL_MS);
    notice('Oto vitrin açık: 25 saniyede bir örnek kart eklenir.');
  }

  function stopAttract() {
    attractMode = false;
    clearInterval(attractTimer);
    attractTimer = null;
  }

  function toggleAttract() {
    if (attractMode) {
      stopAttract();
      notice('Oto vitrin durduruldu.');
    } else {
      startAttract();
    }
  }

  async function toggleFullscreen() {
    try {
      if (!document.fullscreenElement) await rootEl?.requestFullscreen();
      else await document.exitFullscreen();
    } catch {
      // Tarayıcı izin vermezse görünüm aynı kalır.
    }
  }

  function handleFullscreenChange() {
    isFullscreen = !!document.fullscreenElement;
  }

  function handleVisibility() {
    if (document.visibilityState === 'visible' && authState === 'ok' && running) {
      tick(true);
    }
  }

  onMount(() => {
    document.addEventListener('fullscreenchange', handleFullscreenChange);
    document.addEventListener('visibilitychange', handleVisibility);
    boot();
  });

  onDestroy(() => {
    clearInterval(countdownTimer);
    clearInterval(attractTimer);
    clearTimeout(attractNoticeTimer);
    clearTimeout(toolMessageTimer);
    clearTimeout(freshTimer);
    document.removeEventListener('fullscreenchange', handleFullscreenChange);
    document.removeEventListener('visibilitychange', handleVisibility);
  });
</script>

<svelte:head>
  <title>Sergi Modu — TASNİF</title>
  <meta
    name="description"
    content="TASNİF sergi ekranı: son gelen kartlar, kategori sayaçları ve ziyaretçiler için QR."
  />
</svelte:head>

<div class="exhibition" bind:this={rootEl}>
  <header class="stage-head">
    <div class="stage-brand">
      <BrandMark size={36} />
      <div class="stage-brand-copy">
        <span class="mono-label stage-kicker">TASNİF · Sergi Modu</span>
        <h1 class="display stage-title">{stageTitle}</h1>
      </div>
    </div>

    {#if authState === 'ok'}
      <div class="stage-state" role="status" aria-live="polite">
        <span class="live-dot" class:paused={!running} class:warn={!!pollError}></span>
        <span class="mono-label stage-state-text">
          {#if pollError}
            Bağlantı sorunu
          {:else if !running}
            Duraklatıldı
          {:else}
            Canlı
          {/if}
        </span>
        {#if lastUpdate}
          <span class="mono-meta stage-updated">
            son güncelleme {lastUpdate.toLocaleTimeString('tr-TR', { hour12: false })}
          </span>
        {/if}
        {#if attractMode}
          <span class="attract-badge mono-label">Oto vitrin açık</span>
        {/if}
      </div>
    {/if}

    <div class="stage-actions">
      {#if isAdmin && authState === 'ok'}
        <button
          type="button"
          class="stage-btn"
          aria-expanded={toolsOpen}
          aria-controls="stage-tools"
          onclick={() => (toolsOpen = !toolsOpen)}
        >
          {toolsOpen ? 'Araçları Kapat' : 'Sahne Araçları'}
        </button>
      {/if}
      {#if authState === 'ok'}
        <button type="button" class="stage-btn" onclick={toggleFullscreen}>
          {isFullscreen ? 'Tam Ekrandan Çık' : 'Tam Ekran'}
        </button>
      {/if}
    </div>
  </header>

  {#if attractNotice}
    <p class="attract-notice" role="status" aria-live="polite">{attractNotice}</p>
  {/if}

  {#if authState === 'checking'}
    <section class="stage-message" role="status" aria-live="polite">
      <span class="loading-block" aria-hidden="true"></span>
      <h2 class="headline">Sergi ekranı hazırlanıyor…</h2>
    </section>
  {:else if authState === 'denied'}
    <section class="stage-message">
      <span class="mono-label stage-msg-kicker">Oturum gerekli</span>
      <h2 class="headline">Sergi ekranı için giriş yap</h2>
      <p class="mono-meta stage-msg-copy">
        Bu ekran şirketinin canlı akışını gösterir. Giriş sayfasına yönlendiriliyorsun; açılmazsa
        aşağıdaki bağlantıyı kullan.
      </p>
      <a class="stage-link" href="/login">Giriş sayfasına git</a>
    </section>
  {:else if authState === 'offline'}
    <section class="stage-message">
      <span class="mono-label stage-msg-kicker">Bağlantı yok</span>
      <h2 class="headline">Sergi ekranına ulaşılamadı</h2>
      <p class="mono-meta stage-msg-copy">
        Sunucuya şu an ulaşılamıyor. İnternet bağlantını kontrol edip tekrar dene.
      </p>
      <Button type="button" variant="ink" onclick={boot}>Tekrar Dene</Button>
    </section>
  {:else}
    {#if pollError}
      <div class="poll-banner">
        <Banner kind="warning" title="Canlı akış kesildi">{pollError}</Banner>
        <Button type="button" variant="outline" onclick={() => tick(true)}>Şimdi Yenile</Button>
      </div>
    {/if}

    {#if !loadedOnce}
      <section class="stage-message" role="status" aria-live="polite">
        <span class="loading-block" aria-hidden="true"></span>
        <h2 class="headline">Kartlar getiriliyor…</h2>
      </section>
    {:else}
      <div class="stage-grid">
        <main class="stage-main">
          <section
            class="hero-card"
            class:fresh={!!spot && freshId === spot.id}
            data-cat={spotMeta(spot)?.key ?? 'unclassified'}
            aria-label="Son gelen kart"
          >
            {#if spot}
              <div class="hero-top">
                <span class="mono-label hero-kicker">Son gelen kart</span>
                {#if freshId === spot.id}
                  <span class="new-badge">AZ ÖNCE</span>
                {:else if isRecent(spot.created_at)}
                  <span class="new-badge">YENİ</span>
                {/if}
                {#if spot.source === 'stand'}
                  <span class="source-flag mono-label">Ziyaretçi</span>
                {/if}
                <span class="hero-time mono-meta">{timeOf(spot.created_at)}</span>
                {#if isAdmin && spot.source === 'stand'}
                  <button
                    type="button"
                    class="hero-remove"
                    disabled={standBusy}
                    onclick={() => removeCard(spot.id)}
                  >
                    Kartı Kaldır
                  </button>
                {/if}
              </div>

              <h2 class="hero-subject">{spot.subject || '(konusuz mesaj)'}</h2>
              <p class="hero-sender mono-meta">
                {spot.sender_name || spot.sender_email || 'Sergi Ziyaretçisi'}
                {#if spot.sender_name && spot.sender_email && !spot.sender_email.endsWith('@sergi.local')}
                  <span class="hero-email">&lt;{spot.sender_email}&gt;</span>
                {/if}
              </p>

              <div class="hero-foot">
                <span class="hero-chip">
                  <CategoryChip categoryValue={effectiveCode(spot)} />
                </span>
                {#if spot.attachment_count > 0}
                  <span class="meta-pill mono-label">{spot.attachment_count} ek dosya</span>
                {/if}
                {#if reasonTags(spot).length}
                  <span class="hero-reasons">
                    <span class="mono-meta">Öne çıkanlar:</span>
                    {#each reasonTags(spot) as reason}
                      <span class="reason-chip">{reason}</span>
                    {/each}
                  </span>
                {/if}
              </div>
            {:else}
              <div class="hero-empty">
                <span class="mono-label hero-kicker">Sergi duvarı boş</span>
                <h2 class="display hero-empty-title">İlk kartı sen gönder</h2>
                <p class="mono-meta hero-empty-copy">
                  {#if qrMode === 'stand'}
                    Yandaki QR’ı telefonunla okut, mesajını yaz; kartın burada belirsin.
                  {:else}
                    Yandaki QR’ı okutup Alanını Bul’u dene veya bir örnek kart gönder.
                  {/if}
                </p>
              </div>
            {/if}
          </section>

          <section class="recent-section" aria-labelledby="recent-title">
            <div class="section-head">
              <h2 id="recent-title" class="mono-label">Son gelen kartlar</h2>
              <span class="mono-meta">{totalCount} kart</span>
            </div>
            <div class="recent-grid">
              {#each latestApps.slice(0, 6) as app, index (app.id)}
                <article
                  class="recent-card"
                  class:fresh={freshId === app.id}
                  data-cat={metaFor($taxonomy, effectiveCode(app)).key}
                >
                  <div class="recent-top">
                    <span class="recent-rank mono-meta">{String(index + 1).padStart(2, '0')}</span>
                    {#if isRecent(app.created_at)}
                      <span class="new-badge small">YENİ</span>
                    {/if}
                    <span class="recent-time mono-meta">{timeOf(app.created_at)}</span>
                  </div>
                  <h3 class="recent-subject">{app.subject || '(konusuz)'}</h3>
                  <p class="recent-sender mono-meta">
                    {app.sender_name || app.sender_email || 'Sergi Ziyaretçisi'}
                  </p>
                  <span class="recent-chip">
                    <CategoryChip small categoryValue={effectiveCode(app)} />
                  </span>
                </article>
              {:else}
                <p class="recent-empty mono-meta">
                  Henüz kart yok. İlk gelen kart burada görünecek.
                </p>
              {/each}
            </div>
          </section>
        </main>

        <aside class="stage-side">
          <section class="scan-card" aria-labelledby="scan-title">
            <div class="qr-box" class:qr-empty={!qrSvg}>
              {#if qrSvg}
                {@html qrSvg}
              {:else}
                <span class="mono-label qr-fallback">QR<br />hazırlanıyor</span>
              {/if}
            </div>
            <div class="scan-copy">
              <span class="mono-label scan-kicker">
                {qrMode === 'stand' ? 'Ziyaretçi QR’ı' : 'Alanını Bul'}
              </span>
              <h2 id="scan-title" class="headline scan-title">
                {qrMode === 'stand'
                  ? 'Mesajını gönder, ekranda görünsün'
                  : '20 saniyede alanını keşfet'}
              </h2>
              <p class="mono-meta scan-desc">
                {qrMode === 'stand'
                  ? 'Telefonunla okut, birkaç satır yaz. Kartın anında bu duvarda belirir.'
                  : 'Telefonunla okut, hesap açmadan en yakın alanını ve sıradaki adımını öğren.'}
              </p>
              <a class="scan-url" href={qrUrl || '/discover'} target="_blank" rel="noopener">
                {qrShort}
              </a>
            </div>
          </section>

          <section class="counts-card" aria-labelledby="counts-title">
            <div class="section-head">
              <h2 id="counts-title" class="mono-label">Kategori sayaçları</h2>
              <span class="mono-meta">{totalCount} toplam</span>
            </div>
            <div class="counts-grid">
              {#each columnDefs as column (column.groupKey)}
                {@const count = countFor(column)}
                <div class="count-tile" class:zero={count === 0} data-cat={column.key}>
                  <span class="count-top">
                    <CategoryIcon icon={column.icon} size={15} />
                    <span class="count-name mono-label">
                      {column.groupKey === 'unclassified' ? 'Sınıflandırılmamış' : column.short}
                    </span>
                  </span>
                  <span class="count-value">{count}</span>
                </div>
              {/each}
            </div>
          </section>
        </aside>
      </div>

      {#if isAdmin && toolsOpen}
        <section id="stage-tools" class="tools-panel" aria-label="Sahne araçları">
          <div class="tools-head">
            <h2 class="mono-label">Sahne araçları</h2>
            {#if toolMessage}
              <span class="tools-msg mono-meta" role="status" aria-live="polite">{toolMessage}</span>
            {/if}
            {#if toolError}
              <span class="tools-err mono-meta" role="alert">{toolError}</span>
            {/if}
          </div>
          <div class="tools-row">
            <Button
              type="button"
              variant={standEnabled ? 'primary' : 'outline'}
              loading={standBusy}
              onclick={toggleStand}
            >
              {standEnabled ? 'Ziyaretçi QR’ını Kapat' : 'Ziyaretçi QR’ını Aç'}
            </Button>
            <Button
              type="button"
              variant={attractMode ? 'primary' : 'outline'}
              onclick={toggleAttract}
            >
              {attractMode ? 'Oto Vitrini Durdur' : 'Oto Vitrini Başlat'}
            </Button>
            <Button
              type="button"
              variant="outline"
              loading={sampleBusy}
              onclick={() => launchSample(true)}
            >
              Örnek Kart Gönder
            </Button>
            <Button type="button" variant="outline" onclick={() => tick(true)}>
              Şimdi Yenile
            </Button>
            <Button type="button" variant="outline" onclick={() => (running = !running)}>
              {running ? 'Akışı Duraklat' : 'Akışı Başlat'}
            </Button>
            <Button
              type="button"
              variant="outline"
              disabled={standBusy || standCount === 0}
              onclick={clearStand}
            >
              Ziyaretçi Kartlarını Temizle ({standCount})
            </Button>
          </div>
          <p class="mono-meta tools-hint">
            Ziyaretçi QR’ı açıkken ekrandaki QR, telefonla mesaj yazılan /stand sayfasına gider.
            Kapalıyken her zaman çalışan /discover QR’ı gösterilir. Oto vitrin 25 saniyede bir örnek
            kart ekler; ziyaretçi kartı gelince durur.
          </p>
        </section>
      {/if}
    {/if}
  {/if}
</div>

<style>
  .exhibition {
    display: flex;
    flex-direction: column;
    gap: var(--space-3);
    min-height: calc(100dvh - 152px);
  }

  .exhibition:fullscreen {
    min-height: 100dvh;
    height: 100dvh;
    overflow-y: auto;
    padding: var(--space-5);
    background: var(--paper);
  }

  .stage-head {
    display: flex;
    align-items: center;
    gap: var(--space-4);
    flex-wrap: wrap;
    border-bottom: var(--border);
    padding-bottom: var(--space-3);
  }

  .stage-brand {
    display: flex;
    align-items: center;
    gap: var(--space-3);
    min-width: 0;
  }

  .stage-brand-copy {
    display: flex;
    flex-direction: column;
    gap: 2px;
    min-width: 0;
  }

  .stage-kicker {
    color: var(--signal-text);
  }

  .stage-title {
    font-size: clamp(22px, 2.4vw, 30px);
    line-height: 1.08;
  }

  .stage-state {
    display: inline-flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 7px var(--space-2);
    border: 1px solid var(--hairline);
    background: var(--card);
    padding: 6px 12px;
    min-height: 36px;
  }

  .stage-state-text {
    color: var(--ink);
  }

  .stage-updated {
    color: var(--muted);
  }

  .live-dot {
    width: 10px;
    height: 10px;
    flex: 0 0 auto;
    background: var(--success-text);
    animation: live-pulse 2s ease-in-out infinite;
  }

  .live-dot.paused {
    background: var(--muted);
    animation: none;
  }

  .live-dot.warn {
    background: var(--warning-text);
    animation: none;
  }

  @keyframes live-pulse {
    50% {
      opacity: 0.35;
    }
  }

  .attract-badge {
    border: 1px solid var(--signal-text);
    color: var(--signal-text);
    padding: 2px 6px;
    font-size: 10px;
  }

  .stage-actions {
    display: flex;
    align-items: center;
    gap: var(--space-2);
    margin-left: auto;
    flex-wrap: wrap;
  }

  .stage-btn {
    min-height: 40px;
    padding: 0 var(--space-3);
    border: 1px solid var(--ink);
    border-radius: 0;
    background: var(--card);
    color: var(--ink);
    font-family: var(--font-mono);
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    transition: background-color 0.12s ease, color 0.12s ease;
  }

  .stage-btn:hover {
    background: var(--ink);
    color: var(--paper);
  }

  .attract-notice {
    margin: 0;
    align-self: flex-start;
    border: var(--border);
    background: var(--signal);
    color: #fff;
    font-family: var(--font-mono);
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    padding: 6px 12px;
    animation: rise 0.25s ease-out;
  }

  .stage-message {
    margin: var(--space-5) auto;
    max-width: 560px;
    width: 100%;
    border: var(--border);
    border-top: 8px solid var(--ink);
    background: var(--card);
    padding: var(--space-6) var(--space-5);
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: var(--space-3);
  }

  .stage-message .headline {
    font-size: 24px;
    margin: 0;
  }

  .stage-msg-kicker {
    color: var(--signal-text);
  }

  .stage-msg-copy {
    color: var(--muted);
    margin: 0;
    line-height: 1.55;
  }

  .stage-link {
    font-family: var(--font-mono);
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    min-height: 44px;
    display: inline-flex;
    align-items: center;
  }

  .loading-block {
    width: 28px;
    height: 28px;
    background: var(--signal);
    animation: block-step 1.4s steps(4) infinite;
  }

  @keyframes block-step {
    to {
      transform: rotate(360deg);
    }
  }

  .poll-banner {
    display: flex;
    align-items: center;
    gap: var(--space-3);
    flex-wrap: wrap;
    border: 1px solid var(--warning-text);
    background: var(--warning-bg);
    padding: var(--space-2) var(--space-3);
  }

  .poll-banner :global(.banner) {
    flex: 1 1 260px;
    border: 0;
    background: transparent;
    padding: 0;
  }

  .stage-grid {
    flex: 1;
    display: grid;
    grid-template-columns: minmax(0, 1.6fr) minmax(300px, 0.78fr);
    gap: var(--space-4);
    align-items: start;
  }

  .stage-main {
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: var(--space-4);
  }

  .hero-card {
    border: var(--border);
    border-left: 10px solid var(--cat-color-solid, var(--ink));
    background: var(--card);
    padding: var(--space-5);
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
    min-height: 238px;
    min-width: 0;
  }

  .hero-card.fresh {
    animation: hero-in 0.5s var(--ease-out-expo);
    box-shadow: 6px 6px 0 var(--cat-color-solid, var(--ink));
  }

  @keyframes hero-in {
    from {
      opacity: 0;
      transform: translateY(-8px);
    }
    to {
      opacity: 1;
      transform: translateY(0);
    }
  }

  .hero-top {
    display: flex;
    align-items: center;
    gap: var(--space-2);
    flex-wrap: wrap;
    margin-bottom: var(--space-1);
  }

  .hero-kicker {
    color: var(--cat-color-text, var(--muted));
  }

  .new-badge {
    background: var(--signal);
    color: #fff;
    font-family: var(--font-mono);
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 0.06em;
    padding: 2px 7px;
  }

  .new-badge.small {
    font-size: 9px;
    padding: 1px 5px;
  }

  .source-flag {
    border: 1px solid var(--hairline);
    color: var(--muted);
    padding: 2px 6px;
    font-size: 10px;
  }

  .hero-time {
    margin-left: auto;
    color: var(--muted);
  }

  .hero-remove {
    min-height: 36px;
    padding: 0 10px;
    border: 1px solid var(--hairline);
    border-radius: 0;
    background: var(--paper);
    color: var(--ink);
    font-family: var(--font-mono);
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 0.04em;
    text-transform: uppercase;
  }

  .hero-remove:hover:not(:disabled) {
    border-color: var(--ink);
    background: var(--ink);
    color: var(--paper);
  }

  .hero-remove:disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }

  .hero-subject {
    margin: 0;
    font-size: clamp(26px, 3.4vw, 44px);
    font-weight: 900;
    font-stretch: 118%;
    line-height: 1.1;
    overflow-wrap: anywhere;
    word-break: break-word;
  }

  .hero-sender {
    margin: 0;
    color: var(--muted);
    font-size: 13px;
    overflow-wrap: anywhere;
  }

  .hero-email {
    color: var(--muted);
  }

  .hero-foot {
    display: flex;
    align-items: center;
    gap: var(--space-2) var(--space-3);
    flex-wrap: wrap;
    margin-top: auto;
    padding-top: var(--space-2);
    border-top: 1px solid var(--hairline);
  }

  .hero-chip :global(.chip) {
    font-size: 13px;
    padding: 5px 11px;
  }

  .hero-chip :global(.chip svg) {
    width: 16px;
    height: 16px;
  }

  .meta-pill {
    color: var(--muted);
  }

  .hero-reasons {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    flex-wrap: wrap;
    color: var(--muted);
  }

  .reason-chip {
    border: 1px solid var(--ink);
    background: var(--paper);
    color: var(--ink);
    padding: 1px 6px;
    font-family: var(--font-mono);
    font-size: 10.5px;
    font-weight: 600;
    line-height: 1.4;
  }

  .hero-empty {
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: flex-start;
    gap: var(--space-2);
    flex: 1;
  }

  .hero-empty-title {
    font-size: clamp(28px, 3.4vw, 42px);
    margin: 0;
  }

  .hero-empty-copy {
    margin: 0;
    color: var(--muted);
    line-height: 1.55;
    max-width: 52ch;
  }

  .recent-section {
    min-width: 0;
  }

  .section-head {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: var(--space-3);
    margin-bottom: var(--space-2);
  }

  .section-head h2 {
    margin: 0;
  }

  .section-head .mono-meta {
    color: var(--muted);
  }

  .recent-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: var(--space-3);
  }

  .recent-card {
    border: 1px solid var(--hairline);
    border-left: 6px solid var(--cat-color-solid, var(--ink));
    background: var(--card);
    padding: var(--space-3);
    display: flex;
    flex-direction: column;
    gap: 6px;
    min-width: 0;
    min-height: 142px;
  }

  .recent-card.fresh {
    animation: rise 0.35s var(--ease-out-expo);
    border-color: var(--ink);
  }

  .recent-top {
    display: flex;
    align-items: center;
    gap: 6px;
  }

  .recent-rank {
    color: var(--muted);
  }

  .recent-time {
    margin-left: auto;
    color: var(--muted);
  }

  .recent-subject {
    margin: 0;
    font-size: 15px;
    font-weight: 700;
    font-stretch: 108%;
    line-height: 1.25;
    overflow-wrap: anywhere;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }

  .recent-sender {
    margin: 0;
    color: var(--muted);
    font-size: 11px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .recent-chip {
    margin-top: auto;
    padding-top: 4px;
    min-width: 0;
  }

  .recent-empty {
    grid-column: 1 / -1;
    margin: 0;
    border: 1px dashed var(--hairline);
    padding: var(--space-4);
    color: var(--muted);
  }

  .stage-side {
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: var(--space-4);
  }

  .scan-card {
    display: flex;
    align-items: center;
    gap: var(--space-3);
    border: var(--border);
    border-top: 8px solid var(--signal);
    background: var(--card);
    padding: var(--space-3);
    min-width: 0;
  }

  .qr-box {
    flex: 0 0 auto;
    width: clamp(112px, 10vw, 150px);
    aspect-ratio: 1;
    background: #fff;
    border: 2px solid #171410;
    padding: 6px;
    display: grid;
    place-items: center;
  }

  .qr-box :global(svg) {
    display: block;
    width: 100%;
    height: 100%;
  }

  .qr-box.qr-empty {
    border-style: dashed;
  }

  .qr-fallback {
    color: #5c5546;
    text-align: center;
    line-height: 1.4;
  }

  .scan-copy {
    display: flex;
    flex-direction: column;
    gap: 4px;
    min-width: 0;
  }

  .scan-kicker {
    color: var(--signal-text);
  }

  .scan-title {
    margin: 0;
    font-size: clamp(17px, 1.6vw, 21px);
    line-height: 1.18;
    font-stretch: 108%;
  }

  .scan-desc {
    margin: 0;
    color: var(--muted);
    font-size: 11.5px;
    line-height: 1.5;
  }

  .scan-url {
    font-family: var(--font-mono);
    font-size: 11px;
    font-weight: 600;
    color: var(--ink);
    overflow-wrap: anywhere;
    text-underline-offset: 3px;
  }

  .counts-card {
    border: 1px solid var(--hairline);
    background: var(--card);
    padding: var(--space-3);
    min-width: 0;
  }

  .counts-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 8px;
  }

  .count-tile {
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 4px;
    min-height: 62px;
    padding: 7px 9px;
    border: 1px solid var(--cat-color-solid, var(--hairline));
    border-left: 6px solid var(--cat-color-solid, var(--ink));
    background: var(--cat-color-tint, var(--card));
    color: var(--cat-color-text, var(--ink));
    min-width: 0;
  }

  .count-tile.zero {
    border-color: var(--hairline);
    border-left-color: var(--hairline);
    background: var(--paper);
    color: var(--muted);
  }

  /* Tek kalan kutu tam satıra yayılsın: simetrik ızgara */
  .count-tile:last-child:nth-child(odd) {
    grid-column: 1 / -1;
    flex-direction: row;
    align-items: center;
    justify-content: space-between;
    min-height: 44px;
  }

  .count-top {
    display: flex;
    align-items: center;
    gap: 5px;
    min-width: 0;
  }

  .count-name {
    font-size: 10px;
    letter-spacing: 0.04em;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    color: inherit;
  }

  .count-value {
    font-size: 26px;
    font-weight: 900;
    font-stretch: 122%;
    line-height: 1;
  }

  .count-tile.zero .count-value {
    font-size: 22px;
    color: var(--muted);
  }

  .tools-panel {
    border: var(--border);
    border-top: 8px solid var(--ink);
    background: var(--card);
    padding: var(--space-4);
    display: flex;
    flex-direction: column;
    gap: var(--space-3);
    animation: rise 0.25s ease-out;
  }

  .tools-head {
    display: flex;
    align-items: center;
    gap: var(--space-2) var(--space-3);
    flex-wrap: wrap;
  }

  .tools-head h2 {
    margin: 0;
  }

  .tools-msg {
    color: var(--success-text);
  }

  .tools-err {
    color: var(--error-text);
  }

  .tools-row {
    display: flex;
    flex-wrap: wrap;
    gap: var(--space-2);
  }

  .tools-hint {
    margin: 0;
    color: var(--muted);
    line-height: 1.55;
  }

  @media (max-width: 1080px) {
    .stage-grid {
      grid-template-columns: minmax(0, 1fr);
    }

    .stage-side {
      display: grid;
      grid-template-columns: minmax(0, 1fr) minmax(0, 1.2fr);
      align-items: start;
    }
  }

  @media (max-width: 760px) {
    .exhibition {
      min-height: 0;
    }

    .stage-head {
      gap: var(--space-2);
    }

    .stage-actions {
      margin-left: 0;
      width: 100%;
    }

    .recent-grid {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }

    .stage-side {
      grid-template-columns: minmax(0, 1fr);
    }

    .hero-card {
      padding: var(--space-4);
    }

    .hero-time {
      margin-left: 0;
    }
  }

  @media (max-width: 520px) {
    .recent-grid {
      grid-template-columns: minmax(0, 1fr);
    }

    .recent-card {
      min-height: 0;
    }

    .scan-card {
      align-items: flex-start;
    }

    .qr-box {
      width: 104px;
    }
  }
</style>
