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
    gap: 3px;
    border: 1px solid var(--hairline);
    border-left: 3px solid var(--ink);
    border-radius: 0;
    background: var(--card);
    padding: 10px 14px;
    font-size: 14px;
    line-height: 1.45;
  }

  .banner-title {
    font-family: var(--font-mono);
    font-size: 10.5px;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
  }

  .banner-success {
    border-left-color: var(--success-text);
    color: var(--success-text);
    background: var(--card);
  }

  .banner-warning {
    border-left-color: var(--warning-text);
    color: var(--warning-text);
    background: var(--card);
  }

  .banner-error {
    border-left-color: var(--error-text);
    color: var(--error-text);
    background: var(--card);
  }

  .banner-info {
    color: var(--ink);
  }
</style>
