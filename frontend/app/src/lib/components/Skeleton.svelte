<script>
  let { rows = 3 } = $props();
</script>

<div class="skeleton-wrap" aria-busy="true" aria-label="Yükleniyor">
  {#each Array(rows) as _}
    <div class="skeleton-card">
      <div class="bar bar-title"></div>
      <div class="bar bar-line"></div>
      <div class="bar bar-line short"></div>
    </div>
  {/each}
</div>

<style>
  .skeleton-wrap {
    display: flex;
    flex-direction: column;
    gap: var(--space-3);
  }

  .skeleton-card {
    border: var(--border);
    background: var(--card);
    padding: var(--space-4);
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
  }

  .bar {
    height: 14px;
    background: var(--hairline);
    animation: pulse 1.2s ease-in-out infinite;
  }

  .bar-title {
    width: 55%;
    height: 18px;
  }

  .bar-line {
    width: 85%;
  }

  .bar-line.short {
    width: 40%;
  }

  @keyframes pulse {
    0%,
    100% {
      opacity: 0.55;
    }
    50% {
      opacity: 1;
    }
  }
</style>
