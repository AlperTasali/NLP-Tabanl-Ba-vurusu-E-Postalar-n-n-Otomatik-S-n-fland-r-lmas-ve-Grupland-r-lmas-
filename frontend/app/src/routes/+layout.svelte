<script>
  import '../lib/fonts.css';
  import '../lib/theme.css';

  import { goto } from '$app/navigation';
  import { page } from '$app/state';
  import { onMount } from 'svelte';

  import { initSession, logout, session } from '#lib/store.js';
  import { loadTaxonomy, taxonomy } from '#lib/taxonomy.js';

  let { children } = $props();

  const PUBLIC_ROUTES = ['/', '/login', '/register', '/discover', '/stand'];

  onMount(async () => {
    await initSession();
  });

  // Oturum açan kullanıcı değişince taksonomiyi yükle (hr | student)
  let taxonomyLoadedFor = null;
  $effect(() => {
    const userId = $session.user?.id ?? null;
    if (userId && userId !== taxonomyLoadedFor) {
      taxonomyLoadedFor = userId;
      loadTaxonomy();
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
  {#if $session.user}
    <header class="topbar">
      <a class="brand" href="/" aria-label="Ana sayfa">
        <span class="brand-mark" aria-hidden="true"></span>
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
        <a href="/applications" class:active={isActive('/applications')}>Başvurular</a>
        <a href="/profile" class:active={isActive('/profile')}>Şirket</a>
        <a href="/imap" class:active={isActive('/imap')}>IMAP</a>
        <a href="/test-email" class:active={isActive('/test-email')}>Test E-postası</a>
        <a href="/logs" class:active={isActive('/logs')}>İşlem Günlüğü</a>
        <a href="/exhibition" class:active={isActive('/exhibition')}>Sergi Modu</a>
        <a href="/discover" class:active={isActive('/discover')}>Alanını Bul</a>
        <a href="/workspace" class:active={isActive('/workspace')}>Atölye</a>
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
  {:else}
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
  {/if}

  {#if protectedToast}
    <div class="protected-toast" role="status">{protectedToast}</div>
  {/if}

  <main class="page" class:page-wide={$session.user} class:page-landing={path === '/'}>
    {@render children()}
  </main>
{:else}
  <div class="boot" role="status" aria-label="Yükleniyor">
    <span class="boot-mark" aria-hidden="true"></span>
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

  .boot-mark {
    width: 40px;
    height: 40px;
    background: var(--signal);
    border: var(--border);
    animation: boot-sq 0.9s steps(4) infinite;
  }

  @keyframes boot-sq {
    0% {
      transform: rotate(0deg);
    }
    100% {
      transform: rotate(360deg);
    }
  }

  .topbar {
    position: sticky;
    top: 0;
    z-index: 40;
    display: flex;
    align-items: stretch;
    gap: var(--space-3);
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

  .brand-mark {
    width: 22px;
    height: 22px;
    background: var(--signal);
    border: var(--border);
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
    overflow-x: auto;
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
  }

  .topnav a.active {
    border-bottom-color: var(--signal);
  }

  .topbar-user {
    display: inline-flex;
    align-items: center;
    gap: var(--space-3);
  }

  .user-mail {
    color: var(--muted);
  }

  @media (max-width: 720px) {
    .user-mail {
      display: none;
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
  }

  .theme-btn-fixed {
    position: fixed;
    top: 12px;
    right: 12px;
    z-index: 60;
  }

  .logout-btn {
    border: var(--border);
    background: var(--card);
    border-radius: 0;
    min-height: 44px;
    padding: 0 var(--space-3);
    font-family: var(--font-mono);
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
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
</style>
