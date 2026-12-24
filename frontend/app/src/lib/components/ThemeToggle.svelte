<script>
  import { onMount } from 'svelte';

  let { fixed = false, class: className = '' } = $props();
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
</script>

<button
  type="button"
  class="theme-btn {className}"
  class:theme-btn-fixed={fixed}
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

<style>
  .theme-btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 44px;
    height: 44px;
    padding: 0;
    border: 1px solid var(--hairline);
    border-radius: 0;
    background: transparent;
    color: var(--ink);
    transition:
      background-color 0.12s ease,
      border-color 0.12s ease,
      transform 0.12s var(--ease-out-expo),
      box-shadow 0.12s var(--ease-out-expo);
  }

  .theme-btn:hover {
    border-color: var(--ink);
    background: var(--card);
    transform: translate(-1px, -1px);
    box-shadow: var(--shadow-sm);
  }

  .theme-btn:active {
    transform: translate(1px, 1px);
    box-shadow: none;
  }

  .theme-btn-fixed {
    position: fixed;
    top: 16px;
    right: 16px;
    z-index: 60;
    background: var(--paper);
  }

  @media (max-width: 720px) {
    .theme-btn-fixed {
      top: 12px;
      right: 12px;
    }
  }
</style>
