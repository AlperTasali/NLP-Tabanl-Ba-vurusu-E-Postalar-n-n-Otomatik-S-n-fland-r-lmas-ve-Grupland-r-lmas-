<script>
  import { categoryMeta } from '../categories.js';
  import CategoryIcon from './CategoryIcon.svelte';

  let { categoryValue = '', small = false } = $props();
  const meta = $derived(categoryMeta(categoryValue));
</script>

<span class="chip chip-{meta.key}" class:small>
  <CategoryIcon icon={meta.icon} size={small ? 13 : 15} />
  <span>{meta.key === 'unclassified' ? 'Sınıflandırılmamış' : meta.short}</span>
</span>

<style>
  .chip {
    display: inline-flex;
    align-items: center;
    gap: var(--space-1);
    padding: 4px var(--space-2);
    border: 2px solid currentColor;
    border-radius: 0;
    font-family: var(--font-mono);
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    white-space: nowrap;
  }

  .chip.small {
    padding: 2px var(--space-1);
    font-size: 10px;
  }

  .chip-frontend {
    color: var(--cat-frontend-text);
    background: var(--cat-frontend-tint);
  }
  .chip-backend {
    color: var(--cat-backend-text);
    background: var(--cat-backend-tint);
  }
  .chip-data {
    color: var(--cat-data-text);
    background: var(--cat-data-tint);
  }
  .chip-network {
    color: var(--cat-network-text);
    background: var(--cat-network-tint);
  }
  .chip-unclassified {
    color: var(--cat-unclassified-text);
    background: var(--cat-unclassified-tint);
  }
  .chip-mobile {
    color: var(--cat-mobile-text);
    background: var(--cat-mobile-tint);
  }
  .chip-devops {
    color: var(--cat-devops-text);
    background: var(--cat-devops-tint);
  }
  .chip-qa {
    color: var(--cat-qa-text);
    background: var(--cat-qa-tint);
  }
  .chip-uiux {
    color: var(--cat-uiux-text);
    background: var(--cat-uiux-tint);
  }
</style>
