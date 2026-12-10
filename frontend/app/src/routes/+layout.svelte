<script>
  import '../lib/fonts.css';
  import '../lib/theme.css';

  import { goto } from '$app/navigation';
  import { page } from '$app/state';
  import { onMount } from 'svelte';

  import { initSession, logout, session } from '#lib/store.js';

  let { children } = $props();

  const PUBLIC_ROUTES = ['/login', '/register'];

  onMount(async () => {
    await initSession();
  });

  $effect(() => {
    if (!$session.ready) return;
    const path = page.url.pathname;
    const isPublic = PUBLIC_ROUTES.includes(path);
    if (!$session.user && !isPublic) {
      goto('/login', { replaceState: true });
    } else if ($session.user && isPublic) {
      goto('/applications', { replaceState: true });
    }
  });

  const path = $derived(page.url.pathname);
  const isActive = (href) => path === href || path.startsWith(`${href}/`);

  async function handleLogout() {
    await logout();
    goto('/login');
  }
</script>

<svelte:head>
  <title>Başvuru — E-posta Sınıflandırma</title>
</svelte:head>

{#if $session.ready}
  {#if $session.user}
    <header class="topbar">
      <a class="brand" href="/applications">
        <span class="brand-mark" aria-hidden="true"></span>
        <span class="brand-word">BAŞVURU</span>
      </a>
      <nav class="topnav" aria-label="Ana menü">
        <a href="/applications" class:active={isActive('/applications')}>Başvurular</a>
        <a href="/profile" class:active={isActive('/profile')}>Şirket</a>
        <a href="/imap" class:active={isActive('/imap')}>IMAP</a>
        <a href="/test-email" class:active={isActive('/test-email')}>Test E-postası</a>
        <a href="/logs" class:active={isActive('/logs')}>İşlem Günlüğü</a>
      </nav>
      <div class="topbar-user">
        <span class="mono-meta user-mail">{$session.user.email}</span>
        <button type="button" class="logout-btn" onclick={handleLogout}>Çıkış</button>
      </div>
    </header>
  {/if}

  <main class="page" class:page-wide={$session.user}>
    {@render children()}
  </main>
{:else}
  <div class="boot" role="status" aria-label="Yükleniyor">
    <span class="boot-mark" aria-hidden="true"></span>
    <span class="mono-label">Yükleniyor</span>
  </div>
{/if}

<style>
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

  .page-wide {
    max-width: 1360px;
  }
</style>
