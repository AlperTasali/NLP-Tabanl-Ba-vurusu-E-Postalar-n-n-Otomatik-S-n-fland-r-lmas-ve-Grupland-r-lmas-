<script>
  import EyeGlyph from './EyeGlyph.svelte';

  let { title, hint = '', children } = $props();
</script>

<div class="empty">
  <span class="empty-eye" aria-hidden="true">
    <EyeGlyph size={64} />
  </span>
  <h3 class="headline">{title}</h3>
  {#if hint}<p class="hint">{hint}</p>{/if}
  {#if children}<div class="actions">{@render children()}</div>{/if}
</div>

<style>
  .empty {
    position: relative;
    overflow: hidden;
    border: 1px dashed var(--hairline);
    background: var(--card);
    padding: var(--space-6) var(--space-4);
    display: flex;
    flex-direction: column;
    align-items: center;
    text-align: center;
    gap: var(--space-2);
  }

  .empty > :global(*):not(.empty-eye) {
    position: relative;
    z-index: 1;
  }

  .empty-eye {
    display: inline-flex;
    opacity: 0.16;
    margin-bottom: var(--space-1);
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
