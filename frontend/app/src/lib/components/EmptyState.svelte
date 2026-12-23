<script>
  let { title, hint = '', children } = $props();
</script>

<div class="empty">
  <h3 class="headline">{title}</h3>
  {#if hint}<p class="hint">{hint}</p>{/if}
  {#if children}<div class="actions">{@render children()}</div>{/if}
</div>

<style>
  .empty {
    border: 1px dashed var(--hairline);
    background: var(--card);
    padding: var(--space-6) var(--space-4);
    display: flex;
    flex-direction: column;
    align-items: center;
    text-align: center;
    gap: var(--space-2);
  }

  .empty h3 {
    font-size: 18px;
  }

  .hint {
    margin: 0;
    color: var(--muted);
    max-width: 440px;
  }

  .actions {
    margin-top: var(--space-2);
  }
</style>
