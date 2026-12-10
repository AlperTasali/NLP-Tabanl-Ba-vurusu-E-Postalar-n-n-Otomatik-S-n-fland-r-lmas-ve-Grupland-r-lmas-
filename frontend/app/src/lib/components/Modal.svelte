<script>
  import { onMount } from 'svelte';

  let { open = false, title = '', onclose = () => {}, children } = $props();

  function handleKey(event) {
    if (event.key === 'Escape') onclose();
  }

  onMount(() => {
    if (open) window.addEventListener('keydown', handleKey);
    return () => window.removeEventListener('keydown', handleKey);
  });
</script>

{#if open}
  <div
    class="backdrop"
    role="presentation"
    onclick={(e) => e.target === e.currentTarget && onclose()}
    onkeydown={handleKey}
  >
    <div class="panel" role="dialog" aria-modal="true" aria-label={title}>
      <div class="panel-head">
        <span class="mono-label">{title}</span>
        <button
          type="button"
          class="close-btn"
          onclick={onclose}
          aria-label="Kapat"
        >
          ×
        </button>
      </div>
      <div class="panel-body">
        {@render children()}
      </div>
    </div>
  </div>
{/if}

<style>
  .backdrop {
    position: fixed;
    inset: 0;
    background: rgba(23, 20, 16, 0.55);
    display: flex;
    align-items: flex-end;
    justify-content: center;
    z-index: 50;
  }

  .panel {
    background: var(--paper);
    border-top: var(--border);
    border-left: var(--border);
    border-right: var(--border);
    width: min(720px, 100%);
    max-height: 92dvh;
    overflow-y: auto;
    border-radius: 0;
  }

  .panel-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    border-bottom: var(--border);
    padding: var(--space-3) var(--space-4);
    background: var(--card);
    position: sticky;
    top: 0;
  }

  .close-btn {
    border: var(--border);
    background: var(--card);
    color: var(--ink);
    width: 44px;
    height: 44px;
    font-size: 22px;
    line-height: 1;
    border-radius: 0;
  }

  .panel-body {
    padding: var(--space-4);
  }

  @media (min-width: 761px) {
    .backdrop {
      align-items: center;
      padding: var(--space-5);
    }

    .panel {
      border: var(--border);
    }
  }
</style>
