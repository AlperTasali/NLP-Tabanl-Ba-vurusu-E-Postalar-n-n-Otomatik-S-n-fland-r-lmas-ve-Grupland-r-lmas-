<script>
  let { open = false, title = '', onclose = () => {}, children } = $props();
  let panel = $state(null);
  let previousFocus = null;

  function focusable() {
    if (!panel) return [];
    return [...panel.querySelectorAll('button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])')]
      .filter((el) => !el.disabled && el.offsetParent !== null);
  }

  function handleKey(event) {
    if (event.key === 'Escape') {
      event.preventDefault();
      onclose();
      return;
    }
    if (event.key !== 'Tab') return;
    const list = focusable();
    if (!list.length) return;
    const first = list[0];
    const last = list[list.length - 1];
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first.focus();
    }
  }

  $effect(() => {
    if (typeof document === 'undefined') return;
    if (!open) {
      if (previousFocus && typeof previousFocus.focus === 'function') {
        previousFocus.focus();
      }
      previousFocus = null;
      document.body.style.removeProperty('overflow');
      return;
    }
    previousFocus = document.activeElement;
    document.body.style.overflow = 'hidden';
    queueMicrotask(() => {
      const target = panel?.querySelector('.close-btn') ?? panel;
      target?.focus();
    });
    return () => {
      document.body.style.removeProperty('overflow');
    };
  });
</script>

{#if open}
  <div
    class="backdrop"
    role="presentation"
    onclick={(e) => e.target === e.currentTarget && onclose()}
  >
    <div
      bind:this={panel}
      class="panel"
      role="dialog"
      aria-modal="true"
      aria-label={title}
      tabindex="-1"
      onkeydown={handleKey}
    >
      <div class="panel-head">
        <span class="mono-label">{title}</span>
        <button type="button" class="close-btn" onclick={onclose} aria-label="Kapat">×</button>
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
    background: rgba(23, 20, 16, 0.5);
    display: flex;
    align-items: flex-end;
    justify-content: center;
    z-index: 50;
    padding: 0;
  }

  .panel {
    background: var(--paper);
    border: 1px solid var(--ink);
    border-bottom: 0;
    width: min(760px, 100%);
    max-height: 92dvh;
    overflow-y: auto;
    border-radius: 0;
    outline: none;
  }

  .panel-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    border-bottom: 1px solid var(--ink);
    padding: 10px 16px;
    background: var(--card);
    position: sticky;
    top: 0;
    z-index: 1;
  }

  .panel-head .mono-label {
    color: var(--muted);
  }

  .close-btn {
    border: 1px solid var(--hairline);
    background: transparent;
    color: var(--ink);
    width: 44px;
    height: 44px;
    font-size: 22px;
    line-height: 1;
    border-radius: 0;
  }

  .close-btn:hover {
    background: var(--card);
    border-color: var(--ink);
  }

  .panel-body {
    padding: var(--space-4);
    padding-bottom: calc(var(--space-4) + env(safe-area-inset-bottom));
  }

  @media (min-width: 761px) {
    .backdrop {
      align-items: center;
      padding: var(--space-5);
    }

    .panel {
      border-bottom: 1px solid var(--ink);
    }
  }
</style>
