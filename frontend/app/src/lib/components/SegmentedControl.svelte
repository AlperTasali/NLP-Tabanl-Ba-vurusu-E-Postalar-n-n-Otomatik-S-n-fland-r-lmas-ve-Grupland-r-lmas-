<script>
  let { options = [], value = $bindable('') } = $props();
</script>

<div class="segmented" role="group" aria-label="Görünüm seçimi">
  {#each options as option}
    <button
      type="button"
      aria-pressed={value === option.value}
      class="seg"
      class:active={value === option.value}
      onclick={() => (value = option.value)}
    >
      {option.label}
    </button>
  {/each}
</div>

<style>
  .segmented {
    display: inline-flex;
    border: 1px solid var(--ink);
    background: var(--card);
    max-width: 100%;
    overflow-x: auto;
  }

  .seg {
    border: 0;
    background: transparent;
    color: var(--muted);
    font-family: var(--font-mono);
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    padding: 0 14px;
    min-height: 40px;
    white-space: nowrap;
  }

  .seg + .seg {
    border-left: 1px solid var(--hairline);
  }

  .seg:hover {
    color: var(--ink);
  }

  .seg.active {
    background: var(--ink);
    color: var(--paper);
  }
</style>
