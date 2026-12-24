<script>
  import '../lib/fonts.css';
  import '../lib/theme.css';

  import { goto } from '$app/navigation';
  import { page } from '$app/state';
  import { onMount } from 'svelte';

  import BrandMark from '#lib/components/BrandMark.svelte';
  import Button from '#lib/components/Button.svelte';
  import EyeGlyph from '#lib/components/EyeGlyph.svelte';
  import ThemeToggle from '#lib/components/ThemeToggle.svelte';
  import { initSession, logout, session } from '#lib/store.js';
  import { loadTaxonomy, resetTaxonomy, taxonomy } from '#lib/taxonomy.js';

  let { children } = $props();

  const PUBLIC_ROUTES = ['/', '/login', '/register', '/discover', '/stand'];
  const AUTH_ROUTES = ['/login', '/register'];

  onMount(() => {
    initSession();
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

  $effect(() => {
    if (!$session.ready) return;
    const current = page.url.pathname;
    const isPublic = PUBLIC_ROUTES.includes(current);
    if (!$session.user && !isPublic) {
      goto('/login', { replaceState: true });
    } else if ($session.user && AUTH_ROUTES.includes(current)) {
      // Landing ('/') giriş yapmış kullanıcıya da açık; yalnız giriş/kayıt yönlendirir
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

  const profileKey = $derived(
    $taxonomy.profile === 'student' ? 'student' : $taxonomy.profile === 'custom' ? 'custom' : 'hr',
  );
  const profileLabel = $derived(
    profileKey === 'student' ? 'ÖĞRENCİ MODU' : profileKey === 'custom' ? 'ATÖLYE MODU' : 'İK MODU',
  );
  const navItems = $derived([
    { href: '/applications', label: 'Başvurular' },
    { href: '/test-email', label: 'Test E-postası' },
    { href: '/logs', label: 'İşlem Günlüğü' },
    { href: '/imap', label: 'IMAP' },
    { href: '/profile', label: 'Şirket' },
    ...(profileKey === 'custom' ? [{ href: '/workspace', label: 'Atölye' }] : []),
    { href: '/exhibition', label: 'Sergi' },
  ]);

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
        <span class="profile-badge badge-{profileKey}">{profileLabel}</span>
      </a>
      <nav class="topnav" aria-label="Ana menü">
        {#each navItems as item}
          <a
            href={item.href}
            class:active={isActive(item.href)}
            aria-current={isActive(item.href) ? 'page' : undefined}
          >{item.label}</a>
        {/each}
      </nav>
      <div class="topbar-user">
        <span class="mono-meta user-mail">{$session.user.email}</span>
        <ThemeToggle />
        <button type="button" class="logout-btn" onclick={handleLogout}>Çıkış</button>
      </div>
    </header>
  {:else}
    <header class="public-topbar">
      <a class="brand" href="/" aria-label="TASNİF ana sayfa">
        <BrandMark size={28} animated />
        <span class="brand-word">TASNİF</span>
      </a>
      <nav class="public-nav" aria-label="Genel menü">
        <a
          class="public-link"
          href="/"
          aria-label="Ana sayfa"
          aria-current={path === '/' ? 'page' : undefined}
        >
          <span class="public-full" aria-hidden="true">Ana sayfa</span>
          <span class="public-short" aria-hidden="true">Ana</span>
        </a>
        <a
          class="public-link"
          href="/discover"
          aria-label="Alanını Bul"
          class:active={isActive('/discover')}
          aria-current={isActive('/discover') ? 'page' : undefined}
        >
          <span class="public-full" aria-hidden="true">Alanını Bul</span>
          <span class="public-short" aria-hidden="true">Alan Bul</span>
        </a>
        <a
          class="public-link"
          href="/downloads/tasnif.apk?v=20261224c"
          aria-label="Android APK indir"
          download
        >
          <span class="public-full" aria-hidden="true">Android APK</span>
          <span class="public-short" aria-hidden="true">APK</span>
        </a>
        {#if path !== '/login'}
          <Button href="/login" variant="outline" aria-label="Giriş yap">
            <span class="public-full" aria-hidden="true">Giriş yap</span>
            <span class="public-short" aria-hidden="true">Giriş</span>
          </Button>
        {/if}
        {#if path !== '/register'}
          <Button href="/register" variant="ink" aria-label="Kayıt ol">
            <span class="public-full" aria-hidden="true">Kayıt ol</span>
            <span class="public-short" aria-hidden="true">Kayıt</span>
          </Button>
        {/if}
      </nav>
      <ThemeToggle />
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
    background: var(--card);
    color: var(--ink);
    border: var(--border);
    font-family: var(--font-mono);
    font-size: var(--text-xs);
    font-weight: 600;
    letter-spacing: 0.04em;
    padding: 10px 14px;
    max-width: min(420px, calc(100vw - 32px));
    animation: rise 0.25s var(--ease-out-expo);
  }

  .boot {
    min-height: 100dvh;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: var(--space-3);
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
    font-size: var(--text-sm);
    text-decoration: none;
    transform: translateY(-200%);
  }

  .skip-link:focus {
    transform: translateY(0);
  }

  /* --- ortak marka --- */
  .brand {
    display: inline-flex;
    align-items: center;
    gap: 10px;
    padding: 6px 0;
    color: var(--ink);
    text-decoration: none;
  }

  .brand :global(svg) {
    flex: 0 0 auto;
  }

  .brand-word {
    font-weight: 900;
    font-stretch: 125%;
    letter-spacing: 0.06em;
    font-size: 17px;
  }

  /* --- genel (girişsiz) üst bar --- */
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

  .public-nav {
    display: flex;
    align-items: center;
    justify-content: flex-end;
    gap: 4px;
    flex: 1;
    min-width: 0;
    overflow-x: auto;
    scrollbar-width: none;
    overscroll-behavior-x: contain;
  }

  .public-nav::-webkit-scrollbar {
    display: none;
  }

  .public-link {
    display: inline-flex;
    align-items: center;
    min-height: 56px;
    padding: 0 10px;
    color: var(--muted);
    text-decoration: none;
    font-family: var(--font-mono);
    font-size: var(--text-xs);
    font-weight: 600;
    letter-spacing: 0.035em;
    text-transform: uppercase;
    white-space: nowrap;
    border-bottom: 2px solid transparent;
    transition:
      color 0.12s ease,
      border-color 0.12s ease;
  }

  .public-link:hover {
    color: var(--ink);
    border-bottom-color: var(--hairline);
  }

  .public-link.active {
    color: var(--ink);
    border-bottom-color: var(--signal);
  }

  .public-short {
    display: none;
  }

  .public-nav :global(.btn) {
    flex: 0 0 auto;
    min-height: 44px;
    padding: 0 14px;
    font-size: var(--text-xs);
  }

  .public-topbar :global(.theme-btn) {
    align-self: center;
    flex: 0 0 auto;
  }

  /* --- oturum açmış kullanıcı üst barı --- */
  .topbar {
    position: sticky;
    top: 0;
    z-index: 40;
    display: flex;
    align-items: stretch;
    flex-wrap: wrap;
    gap: 0 var(--space-4);
    min-height: 56px;
    padding: 0 var(--space-5);
    background: var(--paper);
    border-bottom: 1px solid var(--ink);
  }

  .profile-badge {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 2px 7px;
    border: 1px solid var(--hairline);
    background: transparent;
    color: var(--muted);
    font-family: var(--font-mono);
    font-size: 9.5px;
    font-weight: 600;
    letter-spacing: 0.07em;
    white-space: nowrap;
  }

  .profile-badge::before {
    content: '';
    width: 6px;
    height: 6px;
    display: inline-block;
    background: var(--profile-color, var(--muted));
  }

  .badge-hr {
    --profile-color: var(--profile-hr);
  }

  .badge-student {
    --profile-color: var(--profile-student);
  }

  .badge-custom {
    --profile-color: var(--profile-custom);
  }

  .topnav {
    display: flex;
    align-items: stretch;
    gap: 0;
    flex: 1;
    min-width: 0;
    overflow-x: auto;
    scrollbar-width: none;
    overscroll-behavior-x: contain;
    -webkit-overflow-scrolling: touch;
  }

  .topnav::-webkit-scrollbar {
    display: none;
  }

  .topnav a {
    display: inline-flex;
    align-items: center;
    min-height: 56px;
    padding: 0 11px;
    color: var(--muted);
    text-decoration: none;
    font-family: var(--font-mono);
    font-size: var(--text-xs);
    font-weight: 600;
    letter-spacing: 0.035em;
    text-transform: uppercase;
    white-space: nowrap;
    border-bottom: 2px solid transparent;
    transition:
      color 0.12s ease,
      border-color 0.12s ease;
  }

  .topnav a:hover {
    color: var(--ink);
    border-bottom-color: var(--hairline);
  }

  .topnav a.active {
    color: var(--ink);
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
    font-size: var(--text-xs);
  }

  .logout-btn {
    min-height: 44px;
    padding: 0 6px;
    border: 0;
    background: transparent;
    color: var(--muted);
    font-family: var(--font-mono);
    font-size: var(--text-xs);
    font-weight: 600;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    transition: color 0.12s ease;
  }

  .logout-btn:hover {
    color: var(--ink);
    text-decoration: underline;
    text-underline-offset: 3px;
  }

  /* --- sayfa kabukları --- */
  .page {
    max-width: 560px;
    margin: 0 auto;
    padding: 24px 24px 56px;
  }

  .page-wide {
    max-width: 1280px;
  }

  .page-landing {
    max-width: 1440px;
    padding-inline: 24px;
  }

  @media (max-width: 1100px) {
    .topnav {
      order: 3;
      flex-basis: 100%;
      margin: 0 calc(-1 * var(--space-5));
      padding: 0 var(--space-4);
      border-top: 1px solid var(--hairline);
    }

    .topnav a {
      min-height: 44px;
      padding: 0 10px;
    }
  }

  @media (max-width: 720px) {
    .public-topbar {
      flex-wrap: wrap;
      min-height: 52px;
      gap: 0 8px;
      padding: 4px var(--space-3) 0;
    }

    .public-topbar .brand {
      min-height: 44px;
    }

    .public-topbar :global(.theme-btn) {
      margin-left: auto;
    }

    .public-nav {
      order: 3;
      flex-basis: 100%;
      justify-content: space-between;
      gap: 4px;
      margin: 0 calc(-1 * var(--space-3));
      padding: 0 var(--space-3);
      border-top: 1px solid var(--hairline);
      overflow-x: visible;
    }

    .public-full {
      display: none;
    }

    .public-short {
      display: inline;
    }

    .public-link {
      min-height: 44px;
      padding: 0 8px;
      font-size: 10.5px;
    }

    .public-nav :global(.btn) {
      min-height: 44px;
      padding: 0 10px;
      font-size: 10.5px;
    }

    .topbar {
      gap: 0 8px;
      padding: 0 var(--space-3);
    }

    .topnav {
      margin: 0 -12px;
      padding: 0 8px;
    }

    .brand-word {
      font-size: 16px;
    }

    .profile-badge,
    .user-mail {
      display: none;
    }

    .logout-btn {
      min-height: 44px;
      padding: 0 4px;
    }

    .page {
      padding: 16px 16px calc(40px + env(safe-area-inset-bottom));
    }

    .page-landing {
      padding-inline: 16px;
    }
  }
</style>
