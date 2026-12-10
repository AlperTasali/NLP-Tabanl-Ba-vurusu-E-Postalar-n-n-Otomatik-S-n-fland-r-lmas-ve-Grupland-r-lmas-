<script>
  let { label, onremove } = $props();
</script>

<span class="fchip">
  <span class="fchip-label">{label}</span>
  <button
    type="button"
    class="fchip-remove"
    onclick={onremove}
    aria-label={`${label} filtresini kaldır`}
  >
    ×
  </button>
</span>

<style>
  .fchip {
    display: inline-flex;
    align-items: center;
    border: var(--border);
    background: var(--card);
    border-radius: 0;
    overflow: hidden;
  }

  .fchip-label {
    padding: 0 var(--space-2) 0 var(--space-3);
    font-family: var(--font-mono);
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    white-space: nowrap;
  }

  .fchip-remove {
    border: 0;
    border-left: 2px solid var(--ink);
    background: var(--ink);
    color: var(--paper);
    min-width: 44px;
    min-height: 44px;
    font-size: 18px;
    line-height: 1;
    padding: 0;
  }
</style>
