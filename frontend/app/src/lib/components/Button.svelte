<script>
  let {
    variant = 'primary',
    type = 'button',
    loading = false,
    disabled = false,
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
  onclick={onclick}
  {...rest}
>
  {#if loading}
    <span class="spinner" aria-hidden="true"></span>
  {/if}
  <span class="btn-label">{@render children()}</span>
</button>

<style>
  .btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: var(--space-2);
    min-height: 48px;
    padding: 0 var(--space-5);
    border: 2px solid var(--ink);
    border-radius: 0;
    font-family: var(--font-mono);
    font-size: 13px;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    background: var(--card);
    color: var(--ink);
  }

  .btn {
    transition:
      transform 0.12s var(--ease-out-expo),
      box-shadow 0.12s var(--ease-out-expo),
      background-color 0.12s ease,
      color 0.12s ease;
  }

  .btn:hover:not(:disabled) {
    box-shadow: 4px 4px 0 var(--hard-shadow);
    transform: translate(-1px, -1px);
  }

  .btn:active:not(:disabled) {
    transform: translate(2px, 2px);
    box-shadow: 0 0 0 var(--hard-shadow);
  }

  .btn:disabled {
    opacity: 0.55;
    cursor: not-allowed;
  }

  .btn-primary {
    background: var(--signal);
    color: #fff;
  }

  .btn-ink {
    background: var(--ink);
    color: var(--paper);
  }

  .btn-outline {
    background: transparent;
    color: var(--ink);
  }

  .btn-ghost {
    background: transparent;
    border-color: transparent;
    color: var(--signal-text);
    padding: 0 var(--space-3);
  }

  .btn-ghost:hover:not(:disabled) {
    box-shadow: none;
    transform: none;
    background: var(--card);
    text-decoration: underline;
    text-decoration-thickness: 2px;
    text-underline-offset: 4px;
  }

  .btn-ghost:active:not(:disabled) {
    transform: translate(2px, 2px);
    box-shadow: none;
  }

  .spinner {
    width: 16px;
    height: 16px;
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
