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
    border: 1px solid var(--hairline);
    background: var(--paper);
    border-radius: 0;
    overflow: hidden;
  }

  .fchip-label {
    padding: 0 8px 0 10px;
    font-family: var(--font-mono);
    font-size: 10.5px;
    font-weight: 600;
    letter-spacing: 0.025em;
    white-space: nowrap;
  }

  .fchip-remove {
    border: 0;
    border-left: 1px solid var(--hairline);
    background: transparent;
    color: var(--muted);
    min-width: 32px;
    min-height: 32px;
    font-size: 16px;
    line-height: 1;
    padding: 0;
  }

  .fchip-remove:hover {
    background: var(--card);
    color: var(--ink);
  }
</style>
