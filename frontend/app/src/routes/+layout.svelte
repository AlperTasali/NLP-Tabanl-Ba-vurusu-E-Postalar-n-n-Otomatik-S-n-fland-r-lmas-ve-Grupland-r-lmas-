<script>
  import '../lib/fonts.css';
  import '../lib/theme.css';

  import { goto } from '$app/navigation';
  import { page } from '$app/state';
  import { onMount } from 'svelte';

  import BrandMark from '#lib/components/BrandMark.svelte';
  import EyeGlyph from '#lib/components/EyeGlyph.svelte';
  import { initSession, logout, session } from '#lib/store.js';
  import { loadTaxonomy, resetTaxonomy, taxonomy } from '#lib/taxonomy.js';

  let { children } = $props();

  const PUBLIC_ROUTES = ['/', '/login', '/register', '/discover', '/stand'];

  onMount(async () => {
    await initSession();
  });

  // Oturum açan kullanıcı değişince taksonomiyi yükle; çıkışta sıfırla.
  let taxonomyLoadedFor = null;
  $effect(() => {
    const userId = $session.user?.id ?? null;
    if (userId && userId !== taxonomyLoadedFor) {
      taxonomyLoadedFor = userId;
      loadTaxonomy();
    } else if (!userId) {
      taxonomyLoadedFor = null;
      resetTaxonomy();
    }
  });

  const AUTH_ROUTES = ['/login', '/register'];

  $effect(() => {
    if (!$session.ready) return;
    const path = page.url.pathname;
    const isPublic = PUBLIC_ROUTES.includes(path);
    if (!$session.user && !isPublic) {
      goto('/login', { replaceState: true });
    } else if ($session.user && AUTH_ROUTES.includes(path)) {
      // Landing ('/') giris yapmis kullaniciya da acik; yalniz giris/kayit yonlendirir
      goto('/applications', { replaceState: true });
    }
  });

  // Demo hesabı koruması: API 403 "korumalı" döndürdüğünde temiz uyarı
  let protectedToast = $state('');
  let protectedTimer = null;
  $effect(() => {
    if (typeof window === 'undefined') return;
    const handler = (event) => {
      protectedToast = event.detail || 'Demo hesabında bu işlem korumalıdır.';
      clearTimeout(protectedTimer);
      protectedTimer = setTimeout(() => (protectedToast = ''), 4000);
    };
    window.addEventListener('demo-protected', handler);
    return () => window.removeEventListener('demo-protected', handler);
  });

  const path = $derived(page.url.pathname);
  const isActive = (href) => path === href || path.startsWith(`${href}/`);

  // Mobilde yatay menüde aktif bağlantıyı görünür alana kaydır
  $effect(() => {
    const current = path;
    const signedIn = $session.user?.id;
    if (typeof document === 'undefined' || !current || !signedIn) return;
    const nav = document.querySelector('.topnav');
    const active = nav?.querySelector('a.active');
    if (!nav || !active) return;
    const navRect = nav.getBoundingClientRect();
    const activeRect = active.getBoundingClientRect();
    if (activeRect.right > navRect.right || activeRect.left < navRect.left) {
      nav.scrollLeft +=
        activeRect.left + activeRect.width / 2 - (navRect.left + navRect.width / 2);
    }
  });

  let theme = $state('light');

  onMount(() => {
    theme = document.documentElement.dataset.theme === 'dark' ? 'dark' : 'light';
  });

  function toggleTheme() {
    theme = theme === 'dark' ? 'light' : 'dark';
    if (theme === 'dark') {
      document.documentElement.dataset.theme = 'dark';
    } else {
      delete document.documentElement.dataset.theme;
    }
    try {
      localStorage.setItem('theme', theme);
    } catch {}
  }

  async function handleLogout() {
    await logout();
    goto('/login');
  }
</script>

<svelte:head>
  <title>TASNİF — E-posta Gruplama Platformu</title>
</svelte:head>

{#if $session.ready}
  <a class="skip-link" href="#main-content">İçeriğe geç</a>
  {#if $session.user}
    <header class="topbar">
      <a class="brand" href="/" aria-label="Ana sayfa">
        <BrandMark size={28} animated />
        <span class="brand-word">TASNİF</span>
        <span
          class="profile-badge badge-{$taxonomy.profile === 'student'
            ? 'student'
            : $taxonomy.profile === 'custom'
              ? 'custom'
              : 'hr'}"
        >
          {$taxonomy.profile === 'student'
            ? 'ÖĞRENCİ MODU'
            : $taxonomy.profile === 'custom'
              ? 'ATÖLYE MODU'
              : 'İK MODU'}
        </span>
      </a>
      <nav class="topnav" aria-label="Ana menü">
        <a href="/applications" class:active={isActive('/applications')} aria-current={isActive('/applications') ? 'page' : undefined}>Başvurular</a>
        <a href="/test-email" class:active={isActive('/test-email')} aria-current={isActive('/test-email') ? 'page' : undefined}>Test E-postası</a>
        <a href="/logs" class:active={isActive('/logs')} aria-current={isActive('/logs') ? 'page' : undefined}>İşlem Günlüğü</a>
        <a href="/imap" class:active={isActive('/imap')} aria-current={isActive('/imap') ? 'page' : undefined}>IMAP</a>
        <a href="/profile" class:active={isActive('/profile')} aria-current={isActive('/profile') ? 'page' : undefined}>Şirket</a>
        {#if $taxonomy.profile === 'custom'}
          <a href="/workspace" class:active={isActive('/workspace')} aria-current={isActive('/workspace') ? 'page' : undefined}>Atölye</a>
        {/if}
        <a href="/exhibition" class:active={isActive('/exhibition')} aria-current={isActive('/exhibition') ? 'page' : undefined}>Sergi</a>
      </nav>
      <div class="topbar-user">
        <span class="mono-meta user-mail">{$session.user.email}</span>
        <button
          type="button"
          class="theme-btn"
          onclick={toggleTheme}
          aria-label={theme === 'dark' ? 'Açık moda geç' : 'Koyu moda geç'}
          title={theme === 'dark' ? 'Açık mod' : 'Koyu mod'}
        >
          <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true">
            <rect x="3" y="3" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" />
            {#if theme === 'dark'}
              <rect x="5" y="5" width="14" height="14" fill="currentColor" />
            {:else}
              <path d="M12 3v18" stroke="currentColor" stroke-width="2" />
              <path d="M12 3h9v18h-9z" fill="currentColor" />
            {/if}
          </svg>
        </button>
        <button type="button" class="logout-btn" onclick={handleLogout}>Çıkış</button>
      </div>
    </header>
  {:else if path === '/'}
    <button
      type="button"
      class="theme-btn theme-btn-fixed"
      onclick={toggleTheme}
      aria-label={theme === 'dark' ? 'Açık moda geç' : 'Koyu moda geç'}
      title={theme === 'dark' ? 'Açık mod' : 'Koyu mod'}
    >
      <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true">
        <rect x="3" y="3" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" />
        {#if theme === 'dark'}
          <rect x="5" y="5" width="14" height="14" fill="currentColor" />
        {:else}
          <path d="M12 3v18" stroke="currentColor" stroke-width="2" />
          <path d="M12 3h9v18h-9z" fill="currentColor" />
        {/if}
      </svg>
    </button>
  {:else}
    <header class="public-topbar">
      <a class="brand" href="/" aria-label="TASNİF ana sayfa">
        <BrandMark size={26} animated />
        <span class="brand-word">TASNİF</span>
      </a>
      <nav class="public-nav" aria-label="Genel menü">
        <a href="/" class:active={path === '/'} aria-current={path === '/' ? 'page' : undefined}>Ana sayfa</a>
        <a
          href="/discover"
          class:active={isActive('/discover')}
          aria-current={isActive('/discover') ? 'page' : undefined}
        >Alanını Bul</a>
        <a href="/downloads/tasnif.apk" download>Android APK</a>
        {#if path !== '/login'}
          <a href="/login">Giriş</a>
        {/if}
        {#if path !== '/register'}
          <a class="public-cta" href="/register">Kayıt ol</a>
        {/if}
      </nav>
      <button
        type="button"
        class="theme-btn"
        onclick={toggleTheme}
        aria-label={theme === 'dark' ? 'Açık moda geç' : 'Koyu moda geç'}
        title={theme === 'dark' ? 'Açık mod' : 'Koyu mod'}
      >
        <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true">
          <rect x="3" y="3" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" />
          {#if theme === 'dark'}
            <rect x="5" y="5" width="14" height="14" fill="currentColor" />
          {:else}
            <path d="M12 3v18" stroke="currentColor" stroke-width="2" />
            <path d="M12 3h9v18h-9z" fill="currentColor" />
          {/if}
        </svg>
      </button>
    </header>
  {/if}

  {#if protectedToast}
    <div class="protected-toast" role="status">{protectedToast}</div>
  {/if}

  <main
    id="main-content"
    class="page"
    class:page-wide={$session.user || path === '/discover' || path === '/stand'}
    class:page-landing={path === '/'}
  >
    {@render children()}
  </main>
{:else}
  <div class="boot" role="status" aria-label="Yükleniyor">
    <EyeGlyph size={44} animated />
    <span class="mono-label">Yükleniyor</span>
  </div>
{/if}

<style>
  .protected-toast {
    position: fixed;
    right: var(--space-4);
    bottom: var(--space-4);
    z-index: 90;
    background: var(--warning-bg);
    color: var(--warning-text);
    border: var(--border);
    box-shadow: 6px 6px 0 var(--ink);
    font-family: var(--font-mono);
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 0.04em;
    padding: var(--space-3) var(--space-4);
    max-width: min(420px, calc(100vw - 32px));
    animation: rise 0.25s ease-out;
  }

  .boot {
    min-height: 100dvh;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: var(--space-3);
  }

  .public-topbar {
    position: sticky;
    top: 0;
    z-index: 40;
    display: flex;
    align-items: stretch;
    gap: 0 var(--space-4);
    min-height: 56px;
    padding: 0 var(--space-5);
    background: var(--paper);
    border-bottom: 1px solid var(--ink);
  }

  .public-topbar .brand {
    padding: 6px 0;
    gap: 10px;
    flex: 0 0 auto;
  }

  .public-topbar .brand-word {
    font-size: 17px;
    letter-spacing: 0.06em;
  }

  .public-nav {
    display: flex;
    align-items: stretch;
    gap: 2px;
    flex: 1;
    min-width: 0;
    justify-content: flex-end;
    overflow-x: auto;
    scrollbar-width: none;
    overscroll-behavior-x: contain;
  }

  .public-nav::-webkit-scrollbar {
    display: none;
  }

  .public-nav a {
    display: inline-flex;
    align-items: center;
    min-height: 56px;
    padding: 0 12px;
    color: var(--muted);
    text-decoration: none;
    font-family: var(--font-mono);
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.035em;
    text-transform: uppercase;
    white-space: nowrap;
    border-bottom: 2px solid transparent;
    transition: color 0.12s ease, border-color 0.12s ease;
  }

  .public-nav a:hover {
    color: var(--ink);
    border-bottom-color: var(--hairline);
  }

  .public-nav a.active {
    color: var(--ink);
    border-bottom-color: var(--signal);
  }

  .public-nav .public-cta {
    color: var(--ink);
    border-bottom-color: var(--ink);
  }

  .public-topbar .theme-btn {
    align-self: center;
    width: 38px;
    height: 38px;
    border: 1px solid var(--hairline);
    flex: 0 0 auto;
  }

  @media (max-width: 720px) {
    .public-topbar {
      flex-wrap: wrap;
      min-height: 52px;
      padding: 4px var(--space-3) 0;
      gap: 0 8px;
    }

    .public-topbar .brand {
      min-height: 44px;
    }

    .public-topbar .theme-btn {
      width: 40px;
      height: 40px;
      margin-left: auto;
    }

    .public-nav {
      order: 3;
      flex-basis: 100%;
      justify-content: flex-start;
      margin: 0 calc(-1 * var(--space-3));
      padding: 0 var(--space-3);
      border-top: 1px solid var(--hairline);
      scroll-padding-inline: var(--space-3);
    }

    .public-nav a {
      min-height: 44px;
      padding: 0 10px;
      font-size: 10.5px;
    }
  }

  .topbar {
    position: sticky;
    top: 0;
    z-index: 40;
    display: flex;
    align-items: stretch;
    gap: 0 var(--space-3);
    background: var(--paper);
    border-bottom: var(--border);
    padding: 0 var(--space-4);
    min-height: 60px;
    flex-wrap: wrap;
  }

  .brand {
    display: inline-flex;
    align-items: center;
    gap: var(--space-2);
    text-decoration: none;
    color: var(--ink);
    padding: var(--space-2) 0;
  }

  .brand :global(svg) {
    flex: 0 0 auto;
  }

  .profile-badge {
    font-family: var(--font-mono);
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 0.08em;
    border: 2px solid var(--ink);
    background: var(--card);
    color: var(--ink);
    padding: 2px 6px;
    white-space: nowrap;
  }

  /* Profil kimliği uzaktan okunur: İK kırmızı, öğrenci çivit, atölye hardal */
  .badge-hr {
    background: var(--profile-hr);
    color: #ffffff;
  }

  .badge-student {
    background: var(--profile-student);
    color: var(--paper);
  }

  .badge-custom {
    background: var(--profile-custom);
    color: var(--ink);
  }

  .brand-word {
    font-weight: 900;
    font-stretch: 125%;
    letter-spacing: 0.08em;
    font-size: 18px;
  }

  .topnav {
    display: flex;
    align-items: stretch;
    gap: 2px;
    flex: 1;
    min-width: 0;
    overflow-x: auto;
    scrollbar-width: none;
  }

  .topnav::-webkit-scrollbar {
    display: none;
  }

  .topnav a {
    display: inline-flex;
    align-items: center;
    padding: 0 var(--space-3);
    min-height: 56px;
    color: var(--ink);
    text-decoration: none;
    font-family: var(--font-mono);
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    white-space: nowrap;
    border-bottom: 4px solid transparent;
    transition: background-color 0.12s ease, border-color 0.12s ease;
  }

  .topnav a:hover {
    background: var(--card);
    border-bottom-color: var(--hairline);
  }

  .topnav a.active {
    border-bottom-color: var(--signal);
  }

  .topbar-user {
    display: inline-flex;
    align-items: center;
    gap: var(--space-3);
    margin-left: auto;
  }

  .user-mail {
    color: var(--muted);
  }

  @media (max-width: 1180px) {
    .topnav {
      order: 3;
      flex-basis: 100%;
      border-top: 2px solid var(--ink);
      margin: 0 calc(-1 * var(--space-4));
      padding: 0 var(--space-4);
    }

    .topnav a {
      min-height: 46px;
      font-size: 11px;
      padding: 0 var(--space-2);
    }
  }

  @media (max-width: 720px) {
    .user-mail {
      display: none;
    }

    .topbar-user {
      margin-left: auto;
    }

    .topnav a {
      min-height: 48px;
    }
  }

  .theme-btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 44px;
    height: 44px;
    border: var(--border);
    background: var(--card);
    color: var(--ink);
    border-radius: 0;
    padding: 0;
    transition:
      transform 0.12s var(--ease-out-expo),
      box-shadow 0.12s var(--ease-out-expo),
      background-color 0.12s ease;
  }

  .theme-btn:hover {
    box-shadow: 3px 3px 0 var(--hard-shadow);
    transform: translate(-1px, -1px);
  }

  .theme-btn:active {
    transform: translate(2px, 2px);
    box-shadow: none;
  }

  .theme-btn-fixed {
    position: fixed;
    top: 16px;
    right: 16px;
    z-index: 60;
  }

  .logout-btn {
    border: var(--border);
    background: var(--card);
    color: var(--ink);
    border-radius: 0;
    min-height: 44px;
    padding: 0 var(--space-3);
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

  .logout-btn:hover {
    background: var(--ink);
    color: var(--paper);
  }

  .logout-btn:active {
    transform: translate(2px, 2px);
  }

  .page {
    max-width: 560px;
    margin: 0 auto;
    padding: var(--space-5) var(--space-4) var(--space-7);
  }

  @media (max-width: 720px) {
    .topnav {
      order: 3;
      flex-basis: 100%;
      border-top: 2px solid var(--ink);
      margin: 0 calc(-1 * var(--space-4));
      padding: 0 var(--space-4);
    }

    .topnav a {
      min-height: 52px;
    }
  }

  .page-wide {
    max-width: 1360px;
  }

  .page-landing {
    max-width: 1560px;
    padding-inline: var(--space-5);
  }

  /* --- sade üst bar --- */
  .topbar {
    gap: 0 var(--space-4);
    padding: 0 var(--space-5);
    min-height: 56px;
    border-bottom: 1px solid var(--ink);
  }
  .brand {
    gap: 10px;
    padding: 6px 0;
  }
  .brand-word {
    font-size: 17px;
    letter-spacing: 0.06em;
  }
  .profile-badge {
    font-size: 9.5px;
    letter-spacing: 0.07em;
    border: 1px solid var(--hairline);
    background: transparent;
    color: var(--muted);
    padding: 2px 7px;
    display: inline-flex;
    align-items: center;
    gap: 5px;
  }
  .profile-badge::before {
    content: "";
    width: 6px;
    height: 6px;
    background: var(--muted);
    display: inline-block;
  }
  .badge-hr { background: transparent; color: var(--muted); }
  .badge-hr::before { background: var(--signal); }
  .badge-student { background: transparent; color: var(--muted); }
  .badge-student::before { background: var(--navy); }
  .badge-custom { background: transparent; color: var(--muted); }
  .badge-custom::before { background: var(--brass); }
  .topnav {
    gap: 0;
    align-items: stretch;
    overscroll-behavior-x: contain;
    -webkit-overflow-scrolling: touch;
  }
  .topnav a {
    min-height: 56px;
    padding: 0 11px;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.035em;
    color: var(--muted);
    border-bottom: 2px solid transparent;
  }
  .topnav a:hover {
    background: transparent;
    color: var(--ink);
    border-bottom-color: var(--hairline);
  }
  .topnav a.active {
    color: var(--ink);
    border-bottom-color: var(--signal);
  }
  .topbar-user {
    gap: 12px;
  }
  .user-mail {
    font-size: 11px;
    color: var(--muted);
  }
  .theme-btn {
    width: 38px;
    height: 38px;
    border: 1px solid var(--hairline);
    background: transparent;
  }
  .theme-btn:hover {
    background: var(--card);
    box-shadow: none;
    transform: none;
  }
  .theme-btn:active {
    transform: none;
    box-shadow: none;
  }
  .logout-btn {
    border: 0;
    background: transparent;
    color: var(--muted);
    min-height: 38px;
    padding: 0 4px;
    font-size: 11px;
    letter-spacing: 0.04em;
  }
  .logout-btn:hover {
    background: transparent;
    color: var(--ink);
    text-decoration: underline;
    text-underline-offset: 3px;
  }
  .logout-btn:active {
    transform: none;
  }
  .page {
    padding: 24px 24px 56px;
  }
  .page-wide {
    max-width: 1280px;
  }
  .page-landing {
    max-width: 1440px;
    padding-inline: 24px;
  }
  .protected-toast {
    border: var(--border);
    background: var(--card);
    color: var(--ink);
    box-shadow: none;
    font-size: 11px;
    padding: 10px 14px;
  }
  @media (max-width: 1100px) {
    .topnav {
      order: 3;
      flex-basis: 100%;
      border-top: 1px solid var(--hairline);
      margin: 0 calc(-1 * var(--space-5));
      padding: 0 var(--space-4);
    }
    .topnav a {
      min-height: 44px;
      padding: 0 10px;
    }
  }
  @media (max-width: 720px) {
    .topbar {
      padding: 0 var(--space-3);
      gap: 0 8px;
    }
    .topnav {
      margin: 0 -12px;
      padding: 0 8px;
    }
    .brand-word {
      font-size: 16px;
    }
    .profile-badge {
      display: none;
    }
    .theme-btn {
      width: 36px;
      height: 36px;
    }
    .logout-btn {
      min-height: 36px;
      padding: 0 2px;
    }
    .page {
      padding: 16px 16px calc(40px + env(safe-area-inset-bottom));
    }
    .page-landing {
      padding-inline: 16px;
    }
  }

  .skip-link {
    position: fixed;
    top: 8px;
    left: 8px;
    z-index: 200;
    background: var(--ink);
    color: var(--paper);
    padding: 10px 14px;
    font-family: var(--font-mono);
    font-size: 12px;
    text-decoration: none;
    transform: translateY(-200%);
  }
  .skip-link:focus {
    transform: translateY(0);
  }
</style>
