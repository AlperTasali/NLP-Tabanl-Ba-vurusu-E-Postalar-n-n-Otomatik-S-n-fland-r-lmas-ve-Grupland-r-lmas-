<script>
  let { title, hint = '', children } = $props();
</script>

<div class="empty">
  <!-- Proun-benzeri yüzen geometri: yalnızca boş durumda -->
  <svg class="proun" viewBox="0 0 120 64" aria-hidden="true">
    <rect x="8" y="18" width="26" height="26" fill="var(--ink)" />
    <circle cx="66" cy="24" r="13" fill="var(--signal)" />
    <path d="M92 50 112 20v30z" fill="var(--cat-frontend-solid)" />
    <rect x="30" y="44" width="34" height="6" fill="var(--ink)" />
  </svg>
  <h3 class="headline">{title}</h3>
  {#if hint}<p class="hint">{hint}</p>{/if}
  {#if children}<div class="actions">{@render children()}</div>{/if}
</div>

<style>
  .empty {
    border: var(--border);
    background: var(--card);
    padding: var(--space-6) var(--space-4);
    display: flex;
    flex-direction: column;
    align-items: center;
    text-align: center;
    gap: var(--space-2);
  }

  .proun {
    width: 120px;
    height: 64px;
    margin-bottom: var(--space-2);
  }

  .hint {
    margin: 0;
    color: var(--muted);
    max-width: 420px;
  }

  .actions {
    margin-top: var(--space-3);
  }
</style>
