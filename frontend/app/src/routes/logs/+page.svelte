<script>
  import { onMount } from 'svelte';

  import Banner from '#lib/components/Banner.svelte';
  import CategoryChip from '#lib/components/CategoryChip.svelte';
  import EmptyState from '#lib/components/EmptyState.svelte';
  import Skeleton from '#lib/components/Skeleton.svelte';
  import { api } from '#lib/api.js';
  import { COLUMNS, categoryMeta } from '#lib/categories.js';
  import { formatDateTime, formatPercent } from '#lib/tr.js';

  let info = $state(null);
  let applications = $state([]);
  let selectedId = $state(null);
  let events = $state([]);
  let loading = $state(true);
  let logLoading = $state(false);
  let error = $state('');

  const STEP_ICONS = {
    fetched: '01',
    received: '01',
    parsed: '02',
    attachment_extracted: '03',
    cleaned: '04',
    classified: '05',
    extracted: '06',
    saved: '07',
    manual_corrected: '08',
    status_changed: '09',
  };

  function detailLines(event) {
    const d = event.detail ?? {};
    switch (event.step) {
      case 'fetched':
        return [
          `Posta kutusu: ${d.mailbox ?? '-'} · UID ${d.uid ?? '-'} · UIDVALIDITY ${d.uid_validity ?? '-'}`,
          d.host ? `Sunucu: ${d.host}` : null,
        ].filter(Boolean);
      case 'received':
        return [`Kanal: ${d.channel ?? d.source ?? '-'}`];
      case 'parsed':
        return [
          `Konu: ${d.subject ?? '-'}`,
          `Gönderen: ${d.sender_email ?? '-'}`,
          `Gövde: ${d.body_chars ?? 0} karakter · HTML: ${d.html_chars ?? 0} karakter`,
          d.message_id ? `Message-ID: ${d.message_id}` : null,
        ].filter(Boolean);
      case 'attachment_extracted':
        return [
          `${d.count ?? 0} ek işlendi · ${d.text_chars ?? 0} karakter metin çıkarıldı`,
          d.filenames?.length ? `Dosyalar: ${d.filenames.join(', ')}` : null,
        ].filter(Boolean);
      case 'cleaned':
        return [`Temiz metin: ${d.chars ?? 0} karakter`];
      case 'classified':
        return [
          `${d.adapter ?? ''}`,
          `Kategori: ${d.category ?? '-'} · Güven: ${formatPercent(d.confidence)}`,
          d.reasons?.length ? `Gerekçe: ${d.reasons.join(', ')}` : 'Gerekçe: eşleşen anahtar kelime yok',
        ];
      case 'extracted':
        return [
          `Telefon: ${d.phone_found ? 'bulundu' : 'bulunamadı'} · Beceri: ${d.skills_count ?? 0} · Deneyim: ${d.experience_years ? `${d.experience_years} yıl` : '-'}`,
        ];
      case 'saved':
        return [`Kaynak: ${d.source ?? '-'}`];
      case 'manual_corrected':
        return [`${d.from ?? '-'} → ${d.to ?? '-'}${event.actor_email ? ` · ${event.actor_email}` : ''}`];
      case 'status_changed':
        return [`${d.from ?? '-'} → ${d.to ?? '-'}${event.actor_email ? ` · ${event.actor_email}` : ''}`];
      default:
        return Object.entries(d).map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(', ') : v}`);
    }
  }

  async function selectApplication(id) {
    selectedId = id;
    logLoading = true;
    events = [];
    try {
      events = await api.applications.processingLog(id);
    } catch (err) {
      error = err.message || 'Günlük yüklenemedi.';
    } finally {
      logLoading = false;
    }
  }

  onMount(async () => {
    try {
      const [infoData, listData] = await Promise.all([
        api.mlInfo(),
        api.applications.listAll({}),
      ]);
      info = infoData;
      applications = listData.slice(0, 30);
      if (applications.length) {
        await selectApplication(applications[0].id);
      }
    } catch (err) {
      error = err.message || 'Bilgiler yüklenemedi.';
    } finally {
      loading = false;
    }
  });

  const datasetTotal = $derived(
    info ? Object.values(info.dataset.per_class).reduce((a, b) => a + b, 0) : 0,
  );

  const TERMINAL_PREFIX = {
    fetched: 'IMAP',
    received: 'IN',
    parsed: 'PARSE',
    attachment_extracted: 'EKOKU',
    cleaned: 'CLEAN',
    classified: 'ML',
    extracted: 'CV',
    saved: 'DB',
    manual_corrected: 'MANUEL',
    status_changed: 'DURUM',
  };

  function timeOf(iso) {
    if (!iso) return '--:--:--';
    return new Date(iso).toLocaleTimeString('tr-TR', { hour12: false });
  }

  const terminalText = $derived.by(() => {
    const app = applications.find((a) => a.id === selectedId);
    const header = app
      ? `$ basvuru pipeline replay --application #${app.id} "${(app.subject || '').slice(0, 48)}"`
      : '$ basvuru pipeline replay';
    const lines = events.map((event) => {
      const prefix = (TERMINAL_PREFIX[event.step] ?? 'LOG').padEnd(7, ' ');
      return `[${timeOf(event.created_at)}] ${prefix} ${detailLines(event).join(' · ')}`;
    });
    return [header, ...lines, `$ exit 0 · ${events.length} adım tamamlandı`].join('\n');
  });

  let copied = $state(false);
  async function copyTerminal() {
    try {
      await navigator.clipboard.writeText(terminalText);
      copied = true;
      setTimeout(() => (copied = false), 1800);
    } catch {
      copied = false;
    }
  }
</script>

<h1 class="display page-title">İşlem Günlüğü</h1>
<p class="page-sub">
  Bir başvurunun kutudan karta dönüş yolculuğu ve onu sınıflandıran modelin karnesi.
</p>

{#if error}
  <Banner kind="error" title="Hata">{error}</Banner>
{/if}

{#if loading}
  <Skeleton rows={4} />
{:else if info}
  <div class="model-grid">
    <section class="model-card active-card" aria-label="Aktif model">
      <p class="mono-label card-tag">Aktif model · {info.model.version}</p>
      <h2 class="display model-name">{info.model.name}</h2>
      <p class="model-desc">
        {#if info.model.description.includes('lang-uk')}
          {@html info.model.description.replace('lang-uk', '<a class="inline-link" href="https://huggingface.co/datasets/lang-uk/recruitment-dataset-job-descriptions-english" target="_blank" rel="noreferrer">lang-uk</a>')}
        {:else}
          {info.model.description}
        {/if}
      </p>
      <div class="chip-row">
        {#each info.model.categories as category}
          <span class="reason-chip">{category}</span>
        {/each}
      </div>
      <p class="mono-meta card-note">
        Tip: {info.model.type} · Eşik davranışı: eşleşme yoksa Sınıflandırılmamış;
        güven tavanı %95.
      </p>
    </section>

    {#each info.adapters.slice(1) as adapter (adapter.name)}
      <section class="model-card muted-card" aria-label={adapter.name}>
        <p class="mono-label card-tag">
          {adapter.name} · {adapter.status === 'production'
            ? 'üretimde'
            : adapter.status === 'production-en'
              ? "İngilizce'de üretimde"
              : adapter.status === 'fallback'
                ? 'yedek katman'
                : 'üretimde değil'}
        </p>
        <h2 class="headline model-name-small">
          {#if adapter.url}
            <a class="inline-link" href={adapter.url} target="_blank" rel="noreferrer">{adapter.type}</a>
          {:else}
            {adapter.type}
          {/if}
        </h2>
        <div class="f1-row mono-meta">
          <span>Makro-F1: <strong>{adapter.macro_f1.toFixed(3)}</strong></span>
          <span>Doğruluk: %{Math.round(adapter.accuracy * 100)}</span>
          <span>
            Durum: {adapter.status === 'production'
              ? 'üretimde'
              : adapter.status === 'production-en'
                ? "İngilizce'de üretimde (otomatik yönlendirme)"
                : adapter.status === 'fallback'
                  ? 'yedek katman'
                  : 'değerlendirildi, üretimde değil'}
          </span>
        </div>
        {#if adapter.report}
          <p class="mono-meta card-note">Rapor: {adapter.report}</p>
        {/if}
      </section>
    {/each}

    <section class="model-card" aria-label="Veri seti">
      <p class="mono-label card-tag">Değerlendirme veri seti</p>
      <h2 class="headline model-name-small">
        {#if info.dataset.source_url}
          <a class="inline-link" href={info.dataset.source_url} target="_blank" rel="noreferrer">{info.dataset.name}</a>
        {:else}
          {info.dataset.name}
        {/if}
      </h2>
      <p class="model-desc">{info.dataset.note}</p>
      <div class="dist">
        {#if info.dataset.label_distribution}
          {#each info.dataset.label_distribution as row (row.label)}
            <div class="dist-row">
              <span class="dist-label mono-meta">{row.label}</span>
              <span class="dist-bar">
                <span
                  class="dist-fill"
                  class:fill-frontend={row.key === 'frontend'}
                  class:fill-backend={row.key === 'backend'}
                  class:fill-data={row.key === 'data'}
                  class:fill-network={row.key === 'network'}
                  class:fill-unclassified={row.key === 'unclassified'}
                  style="width: {datasetTotal ? Math.round((row.count / datasetTotal) * 100) : 0}%; background: {row.key ? '' : 'var(--ink)'}"
                ></span>
              </span>
              <span class="mono-meta dist-count">{row.count}</span>
            </div>
          {/each}
        {:else}
          {#each COLUMNS as col (col.key)}
            {@const count =
              col.key === 'unclassified'
                ? (info.dataset.per_class['Sınıflandırılmamış'] ?? 0)
                : (info.dataset.per_class[col.name] ?? 0)}
            <div class="dist-row">
              <span class="dist-label mono-meta">
                {col.key === 'unclassified' ? 'Sınıflandırılmamış' : col.short}
              </span>
              <span class="dist-bar">
                <span class="dist-fill fill-{col.key}" style="width: {datasetTotal ? Math.round((count / datasetTotal) * 100) : 0}%"></span>
              </span>
              <span class="mono-meta dist-count">{count}</span>
            </div>
          {/each}
        {/if}
      </div>
      <p class="mono-meta card-note">
        Toplam {info.dataset.size} örnek
        {#if info.dataset.source_url}
          · Kaynak: <a href={info.dataset.source_url} target="_blank" rel="noreferrer">Hugging Face</a>
        {/if}
      </p>
    </section>

    <section class="model-card stats-card" aria-label="Canlı istatistikler">
      <p class="mono-label card-tag">Şirketinizde canlı</p>
      <div class="live-stats">
        <div class="live-stat">
          <span class="display live-num">{info.live_stats.total_applications}</span>
          <span class="mono-label">işlenen başvuru</span>
        </div>
        <div class="live-stat">
          <span class="display live-num">{info.live_stats.classified}</span>
          <span class="mono-label">sınıflandırıldı</span>
        </div>
        <div class="live-stat">
          <span class="display live-num live-alert">{info.live_stats.unclassified}</span>
          <span class="mono-label">sınıflandırılmamış</span>
        </div>
        <div class="live-stat">
          <span class="display live-num">{info.live_stats.manual_corrections}</span>
          <span class="mono-label">manuel düzeltme</span>
        </div>
      </div>
      <p class="mono-meta card-note">
        Son senkron: {info.live_stats.last_sync_at
          ? formatDateTime(info.live_stats.last_sync_at)
          : 'henüz yapılmadı'}
      </p>
    </section>
  </div>

  {#if info.system}
    <section class="system-band" aria-label="Sistem bilgileri">
      <div class="sys-head">
        <span class="sys-sq" aria-hidden="true"></span>
        <span class="mono-label">Sistem</span>
      </div>
      <div class="sys-numbers">
        <div class="sys-stat">
          <span class="display sys-big">{info.system.database.engine}</span>
          <span class="mono-label">veritabanı · Django {info.system.database.django_version}</span>
        </div>
        <div class="sys-stat">
          <span class="display sys-big">{info.system.database.counts.applications}</span>
          <span class="mono-label">başvuru</span>
        </div>
        <div class="sys-stat">
          <span class="display sys-big">{info.system.database.counts.attachments}</span>
          <span class="mono-label">ek dosyası</span>
        </div>
        <div class="sys-stat">
          <span class="display sys-big">{info.system.database.counts.processing_events}</span>
          <span class="mono-label">işlem olayı</span>
        </div>
        <div class="sys-stat">
          <span class="display sys-big">{info.system.database.counts.history_entries}</span>
          <span class="mono-label">geçmiş kaydı</span>
        </div>
      </div>
      <ul class="sys-rows mono-meta">
        <li><span class="sys-marker" aria-hidden="true"></span><span class="sys-row-label">Python</span><span>{info.system.database.python_version}</span></li>
        {#each info.system.stack as row (row.label)}
          <li><span class="sys-marker" aria-hidden="true"></span><span class="sys-row-label">{row.label}</span><span>{row.value}</span></li>
        {/each}
        <li><span class="sys-marker" aria-hidden="true"></span><span class="sys-row-label">Kullanıcı / Şirket</span><span>{info.system.database.counts.users} kullanıcı · {info.system.database.counts.companies} şirket</span></li>
        <li><span class="sys-marker" aria-hidden="true"></span><span class="sys-row-label">Not</span><span>{info.system.database.counts.notes} not</span></li>
      </ul>
    </section>
  {/if}

  <section class="terminal-section" aria-label="Terminal akışı">
    <div class="terminal-head">
      <span class="mono-label">Terminal akışı — seçili başvuru</span>
      <button type="button" class="copy-btn" onclick={copyTerminal}>
        {copied ? 'Kopyalandı' : 'Kopyala'}
      </button>
    </div>
    <pre class="terminal">{terminalText}</pre>
  </section>

  <div class="log-layout">
    <section class="selector" aria-label="Başvuru seç">
      <p class="mono-label selector-title">Başvurular ({applications.length})</p>
      {#if applications.length === 0}
        <p class="mono-meta muted-text">Henüz başvuru yok.</p>
      {:else}
        {#each applications as app (app.id)}
          <button
            type="button"
            class="selector-item"
            class:active={selectedId === app.id}
            onclick={() => selectApplication(app.id)}
          >
            <span class="selector-subject">{app.subject || '(konusuz)'}</span>
            <span class="selector-meta mono-meta">
              {app.sender_name || app.sender_email} · {formatDateTime(app.sent_at || app.created_at)}
            </span>
            <CategoryChip
              categoryValue={app.manual_category === 'unclassified'
                ? ''
                : app.manual_category || app.predicted_category}
              small
            />
          </button>
        {/each}
      {/if}
    </section>

    <section class="timeline-wrap" aria-label="İşlem adımları">
      <p class="mono-label selector-title">Pipeline zaman çizelgesi</p>
      {#if logLoading}
        <Skeleton rows={5} />
      {:else if events.length === 0}
        <EmptyState
          title="Günlük kaydı yok"
          hint="Bu başvuru için adım günlüğü bulunamadı. Yeni senkron veya test başvurusu sonrası adımlar burada görünür."
        />
      {:else}
        <ol class="timeline">
          {#each events as event (event.step + event.created_at)}
            <li class="step" class:step-classified={event.step === 'classified'}>
              <span class="step-num" aria-hidden="true">{STEP_ICONS[event.step] ?? '•'}</span>
              <div class="step-body">
                <div class="step-head">
                  <span class="step-label mono-label">{event.label}</span>
                  <span class="step-time mono-meta">{formatDateTime(event.created_at)}</span>
                </div>
                {#each detailLines(event) as line}
                  <p class="step-line mono-meta">{line}</p>
                {/each}
              </div>
            </li>
          {/each}
        </ol>
      {/if}
    </section>
  </div>
{/if}

<style>
  .page-title {
    font-size: 34px;
    margin-bottom: var(--space-2);
  }

  .page-sub {
    color: var(--muted);
    margin: 0 0 var(--space-5);
    max-width: 640px;
  }

  .model-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
    gap: var(--space-4);
    margin-bottom: var(--space-6);
  }

  .model-card {
    border: var(--border);
    background: var(--card);
    padding: var(--space-4);
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
  }

  .active-card {
    border-top: 8px solid var(--signal);
  }

  .muted-card {
    border-top: 8px solid var(--muted);
  }

  .card-tag {
    color: var(--signal-text);
  }

  .muted-card .card-tag {
    color: var(--muted);
  }

  .model-name {
    font-size: 26px;
  }

  .model-name-small {
    font-size: 20px;
  }

  .model-desc {
    margin: 0;
    line-height: 1.55;
  }

  .chip-row {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }

  .reason-chip {
    border: 2px solid var(--ink);
    background: var(--paper);
    padding: 1px var(--space-2);
    font-size: 11px;
    font-weight: 600;
  }

  .card-note {
    color: var(--muted);
    margin: auto 0 0;
    padding-top: var(--space-2);
  }

  .f1-row {
    display: flex;
    flex-wrap: wrap;
    gap: var(--space-3);
  }

  .dist {
    display: flex;
    flex-direction: column;
    gap: 6px;
  }

  .dist-row {
    display: grid;
    grid-template-columns: 130px 1fr 30px;
    align-items: center;
    gap: var(--space-2);
  }

  .dist-label {
    text-transform: uppercase;
    letter-spacing: 0.04em;
    font-size: 11px;
    font-weight: 600;
  }

  .dist-bar {
    display: block;
    height: 12px;
    border: 2px solid var(--ink);
    background: var(--paper);
  }

  .dist-fill {
    display: block;
    height: 100%;
  }

  .fill-frontend { background: var(--cat-frontend-solid); }
  .fill-backend { background: var(--cat-backend-solid); }
  .fill-data { background: var(--cat-data-solid); }
  .fill-network { background: var(--cat-network-solid); }
  .fill-unclassified { background: var(--cat-unclassified-solid); }
  .fill-mobile { background: var(--cat-mobile-solid); }
  .fill-devops { background: var(--cat-devops-solid); }
  .fill-qa { background: var(--cat-qa-solid); }
  .fill-uiux { background: var(--cat-uiux-solid); }


  .dist-count {
    text-align: right;
  }

  .live-stats {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: var(--space-4);
  }

  .live-stat {
    display: flex;
    flex-direction: column;
    gap: 2px;
  }

  .live-num {
    font-size: 34px;
    line-height: 1;
  }

  .live-alert {
    color: var(--signal-text);
  }

  .terminal-section {
    margin-bottom: var(--space-6);
  }

  .system-band {
    border: var(--border);
    border-top: 8px solid var(--signal);
    background: var(--card);
    padding: var(--space-4);
    margin-bottom: var(--space-6);
  }

  .sys-head {
    display: flex;
    align-items: center;
    gap: var(--space-2);
    margin-bottom: var(--space-4);
  }

  .sys-sq {
    width: 14px;
    height: 14px;
    background: var(--signal);
    border: 2px solid var(--ink);
    display: inline-block;
  }

  .sys-numbers {
    display: flex;
    flex-wrap: wrap;
    gap: var(--space-5);
    margin-bottom: var(--space-4);
  }

  .sys-stat {
    display: flex;
    flex-direction: column;
    gap: 2px;
  }

  .sys-big {
    font-size: 30px;
    line-height: 1;
  }

  .sys-rows {
    list-style: none;
    margin: 0;
    padding: 0;
    display: flex;
    flex-direction: column;
  }

  .sys-rows li {
    display: grid;
    grid-template-columns: 18px 170px 1fr;
    align-items: center;
    gap: var(--space-2);
    padding: var(--space-2) 0;
    border-top: 1px solid var(--hairline);
  }

  .sys-marker {
    width: 8px;
    height: 8px;
    background: var(--signal);
  }

  .sys-row-label {
    text-transform: uppercase;
    letter-spacing: 0.06em;
    font-size: 11px;
    font-weight: 600;
    color: var(--muted);
  }

  .inline-link {
    color: var(--signal-text);
    text-decoration: underline;
    text-decoration-thickness: 2px;
    text-underline-offset: 3px;
  }

  .terminal-section {
    margin-bottom: var(--space-6);
  }

  .system-card {
    border: var(--border);
    border-top: 8px solid var(--ink);
    background: var(--card);
    padding: var(--space-4);
    margin-bottom: var(--space-6);
  }

  .system-card .card-tag {
    color: var(--signal-text);
    display: block;
    margin-bottom: var(--space-3);
  }

  .system-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
    gap: var(--space-5);
  }

  .system-title {
    font-size: 17px;
    margin-bottom: var(--space-2);
  }

  .tech-dl {
    margin: 0;
    display: flex;
    flex-direction: column;
    gap: 6px;
  }

  .tech-dl div {
    display: grid;
    grid-template-columns: 110px 1fr;
    gap: var(--space-2);
  }

  .tech-dl dt {
    color: var(--muted);
    text-transform: uppercase;
    letter-spacing: 0.05em;
    font-size: 11px;
    font-weight: 600;
    padding-top: 1px;
  }

  .tech-dl dd {
    margin: 0;
    word-break: break-word;
  }




  .terminal-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--space-3);
    margin-bottom: var(--space-2);
  }

  .copy-btn {
    border: var(--border);
    background: var(--card);
    color: var(--ink);
    min-height: 44px;
    padding: 0 var(--space-3);
    font-family: var(--font-mono);
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    border-radius: 0;
  }

  .terminal {
    background: #171410;
    color: #f4f0e6;
    border: var(--border);
    padding: var(--space-4);
    font-family: var(--font-mono);
    font-size: 12.5px;
    line-height: 1.65;
    overflow-x: auto;
    white-space: pre;
    margin: 0;
    max-height: 340px;
    overflow-y: auto;
  }

  .log-layout {
    display: grid;
    grid-template-columns: 360px 1fr;
    gap: var(--space-5);
    align-items: start;
  }

  @media (max-width: 900px) {
    .log-layout {
      grid-template-columns: 1fr;
    }
  }

  .selector-title {
    margin-bottom: var(--space-3);
    display: block;
  }

  .selector {
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
  }

  .selector-item {
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: 4px;
    text-align: left;
    border: var(--border);
    background: var(--card);
    border-radius: 0;
    padding: var(--space-3);
    color: var(--ink);
    min-height: 64px;
  }

  .selector-item.active {
    background: #171410;
    color: #f4f0e6;
  }

  .selector-item.active .selector-meta {
    color: var(--paper);
  }

  .selector-subject {
    font-weight: 600;
  }

  .selector-meta {
    color: var(--muted);
  }

  .muted-text {
    color: var(--muted);
  }

  .timeline {
    list-style: none;
    margin: 0;
    padding: 0;
    border-left: 3px solid var(--ink);
    margin-left: 19px;
    padding-left: var(--space-5);
    display: flex;
    flex-direction: column;
    gap: var(--space-4);
  }

  .step {
    position: relative;
  }

  .step-num {
    position: absolute;
    left: calc(-1 * var(--space-5) - 21px);
    top: 0;
    width: 38px;
    height: 38px;
    display: flex;
    align-items: center;
    justify-content: center;
    background: var(--card);
    border: var(--border);
    font-family: var(--font-mono);
    font-size: 12px;
    font-weight: 600;
  }

  .step-classified .step-num {
    background: var(--signal);
    color: #fff;
  }

  .step-head {
    display: flex;
    align-items: baseline;
    gap: var(--space-3);
    flex-wrap: wrap;
  }

  .step-time {
    color: var(--muted);
  }

  .step-line {
    margin: 2px 0 0;
    color: var(--ink);
    word-break: break-word;
  }

  .step-classified .step-label {
    color: var(--signal-text);
  }
</style>
