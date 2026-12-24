<script>
  import EyeGlyph from './EyeGlyph.svelte';

  let {
    variant = 'primary',
    type = 'button',
    loading = false,
    disabled = false,
    eye = false,
    onclick = () => {},
    children,
    ...rest
  } = $props();

  const disabledState = $derived(disabled || loading);
</script>

<button
  {type}
  class="btn btn-{variant}"
  disabled={disabledState}
  aria-busy={loading ? 'true' : undefined}
  onclick={onclick}
  {...rest}
>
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
</button>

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
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    line-height: 1.1;
    background: var(--card);
    color: var(--ink);
    transition:
      background-color 0.14s ease,
      color 0.14s ease,
      border-color 0.14s ease,
      transform 0.14s cubic-bezier(0.22, 1, 0.36, 1),
      box-shadow 0.14s cubic-bezier(0.22, 1, 0.36, 1);
  }

  .btn-eye {
    display: inline-flex;
    align-items: center;
    line-height: 0;
  }

  .btn:hover:not(:disabled) {
    background: var(--paper);
    transform: translate(-2px, -2px);
    box-shadow: 4px 4px 0 var(--hard-shadow);
  }

  .btn:active:not(:disabled) {
    background: var(--hairline);
    transform: translate(1px, 1px);
    box-shadow: 1px 1px 0 var(--hard-shadow);
  }

  .btn:focus-visible {
    outline: 2px solid var(--signal);
    outline-offset: 2px;
  }

  .btn:disabled {
    opacity: 0.45;
    cursor: not-allowed;
  }

  .btn-primary {
    background: var(--signal);
    border-color: var(--signal);
    color: #fff;
  }

  .btn-primary:hover:not(:disabled) {
    background: #b91f14;
    border-color: #b91f14;
  }

  .btn-primary:active:not(:disabled) {
    background: #9a1b10;
    border-color: #9a1b10;
  }

  .btn-ink {
    background: var(--ink);
    border-color: var(--ink);
    color: var(--paper);
  }

  .btn-ink:hover:not(:disabled) {
    background: #2c2620;
    border-color: #2c2620;
  }

  .btn-outline {
    background: transparent;
    border-color: var(--ink);
    color: var(--ink);
  }

  .btn-outline:hover:not(:disabled) {
    background: var(--card);
  }

  .btn-ghost {
    background: transparent;
    border-color: transparent;
    color: var(--ink);
    padding: 0 var(--space-2);
  }

  .btn-ghost:hover:not(:disabled) {
    background: transparent;
    text-decoration: underline;
    text-decoration-thickness: 2px;
    text-underline-offset: 4px;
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
