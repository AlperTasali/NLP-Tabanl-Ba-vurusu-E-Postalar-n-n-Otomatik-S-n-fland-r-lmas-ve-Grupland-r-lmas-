<script>
  let { options = [], value = $bindable('') } = $props();
</script>

<div class="segmented" role="tablist">
  {#each options as option}
    <button
      type="button"
      role="tab"
      aria-selected={value === option.value}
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
    border: var(--border);
    border-radius: 0;
    background: var(--card);
  }

  .seg {
    border: 0;
    background: transparent;
    color: var(--ink);
    font-family: var(--font-mono);
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    padding: 0 var(--space-4);
    min-height: 48px;
  }

  .seg + .seg {
    border-left: 2px solid var(--ink);
  }

  .seg.active {
    background: var(--ink);
    color: var(--paper);
  }
</style>
