<script>
  let { kind = 'info', title = '', children } = $props();
</script>

<div class="banner banner-{kind}" role={kind === 'error' ? 'alert' : 'status'}>
  {#if title}
    <span class="banner-title">{title}</span>
  {/if}
  <span>{@render children()}</span>
</div>

<style>
  .banner {
    display: flex;
    flex-direction: column;
    gap: 2px;
    border: var(--border);
    border-radius: 0;
    padding: var(--space-3) var(--space-4);
    font-size: 14px;
  }

  .banner-title {
    font-family: var(--font-mono);
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
  }

  .banner-success {
    background: var(--success-bg);
    color: var(--success-text);
  }

  .banner-warning {
    background: var(--warning-bg);
    color: var(--warning-text);
  }

  .banner-error {
    background: var(--error-bg);
    color: var(--error-text);
  }

  .banner-info {
    background: var(--card);
  }
</style>
