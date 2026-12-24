<script>
  import EyeGlyph from './EyeGlyph.svelte';

  let {
    variant = 'primary',
    type = 'button',
    href = undefined,
    loading = false,
    disabled = false,
    eye = false,
    onclick = undefined,
    class: className = '',
    children,
    ...rest
  } = $props();

  const disabledState = $derived(Boolean(disabled || loading));

  function handleClick(event) {
    if (disabledState) {
      event.preventDefault();
      return;
    }
    onclick?.(event);
  }
</script>

{#snippet content()}
  {#if loading}
    {#if eye}
      <span class="btn-eye" aria-hidden="true">
        <EyeGlyph size={18} animated />
      </span>
    {:else}
      <span class="spinner" aria-hidden="true"></span>
    {/if}
  {:else if eye}
    <span class="btn-eye" aria-hidden="true">
      <EyeGlyph size={17} />
    </span>
  {/if}
  <span class="btn-label">{@render children()}</span>
{/snippet}

{#if href}
  <a
    {href}
    class="btn btn-{variant} {className}"
    aria-disabled={disabledState ? 'true' : undefined}
    onclick={handleClick}
    {...rest}
  >
    {@render content()}
  </a>
{:else}
  <button
    {type}
    class="btn btn-{variant} {className}"
    disabled={disabledState}
    aria-busy={loading ? 'true' : undefined}
    onclick={handleClick}
    {...rest}
  >
    {@render content()}
  </button>
{/if}

<style>
  .btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: var(--space-2);
    min-height: 44px;
    padding: 0 var(--space-4);
    border: var(--border);
    border-radius: 0;
    font-family: var(--font-mono);
    font-size: var(--text-sm);
    font-weight: 600;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    line-height: 1.1;
    text-decoration: none;
    white-space: nowrap;
    background: var(--card);
    color: var(--ink);
    cursor: pointer;
    transition:
      background-color 0.14s ease,
      color 0.14s ease,
      border-color 0.14s ease,
      transform 0.14s var(--ease-out-expo),
      box-shadow 0.14s var(--ease-out-expo);
  }

  .btn-eye {
    display: inline-flex;
    align-items: center;
    line-height: 0;
  }

  .btn:hover:not(:disabled):not([aria-disabled='true']) {
    background: var(--paper);
    transform: translate(-2px, -2px);
    box-shadow: var(--shadow-pop);
    text-decoration: none;
  }

  .btn:active:not(:disabled):not([aria-disabled='true']) {
    background: var(--hairline);
    transform: translate(1px, 1px);
    box-shadow: 1px 1px 0 var(--hard-shadow);
  }

  .btn:disabled,
  .btn[aria-disabled='true'] {
    opacity: 0.45;
    cursor: not-allowed;
  }

  .btn-primary {
    background: var(--signal);
    border-color: var(--signal);
    color: #fff;
  }

  .btn-primary:hover:not(:disabled):not([aria-disabled='true']) {
    background: var(--signal-hover);
    border-color: var(--signal-hover);
  }

  .btn-primary:active:not(:disabled):not([aria-disabled='true']) {
    background: var(--signal-active);
    border-color: var(--signal-active);
  }

  .btn-ink {
    background: var(--ink);
    border-color: var(--ink);
    color: var(--paper);
  }

  .btn-ink:hover:not(:disabled):not([aria-disabled='true']),
  .btn-ink:active:not(:disabled):not([aria-disabled='true']) {
    background: var(--muted);
    border-color: var(--muted);
  }

  .btn-outline {
    background: transparent;
    border-color: var(--ink);
    color: var(--ink);
  }

  .btn-outline:hover:not(:disabled):not([aria-disabled='true']) {
    background: var(--card);
  }

  .btn-outline:active:not(:disabled):not([aria-disabled='true']) {
    background: var(--hairline);
  }

  .btn-ghost {
    background: transparent;
    border-color: transparent;
    color: var(--ink);
    padding: 0 var(--space-2);
  }

  .btn-ghost:hover:not(:disabled):not([aria-disabled='true']) {
    background: transparent;
    box-shadow: none;
    transform: none;
    text-decoration: underline;
    text-decoration-thickness: 2px;
    text-underline-offset: 4px;
  }

  .btn-ghost:active:not(:disabled):not([aria-disabled='true']) {
    background: transparent;
    box-shadow: none;
  }

  .spinner {
    width: 14px;
    height: 14px;
    border: 2px solid currentColor;
    border-top-color: transparent;
    border-radius: 50%;
    animation: spin 0.7s linear infinite;
  }

  @keyframes spin {
    to {
      transform: rotate(360deg);
    }
  }
</style>
