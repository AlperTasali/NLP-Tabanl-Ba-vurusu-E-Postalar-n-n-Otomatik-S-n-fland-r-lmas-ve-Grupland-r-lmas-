<script>
  import { categoryMeta } from '../categories.js';
  import { metaFor, taxonomy } from '../taxonomy.js';
  import CategoryIcon from './CategoryIcon.svelte';

  // staticHr: /discover gibi auth'suz, her zaman HR olan ekranlar için
  let { categoryValue = '', small = false, staticHr = false } = $props();

  const meta = $derived(
    staticHr ? categoryMeta(categoryValue) : metaFor($taxonomy, categoryValue),
  );
  const display = $derived(
    meta.unknown
      ? meta.short
      : meta.groupKey === 'unclassified'
        ? 'Sınıflandırılmamış'
        : meta.short,
  );
</script>

<span class="chip chip-{meta.key}" class:small class:chip-unknown={meta.unknown}>
  <CategoryIcon icon={meta.icon} size={small ? 13 : 15} />
  <span>{display}</span>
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

  .chip-unknown {
    border-style: dashed;
  }

  .chip-frontend {
    color: var(--cat-frontend-text);
    background: var(--cat-frontend-tint);
  }
  .chip-backend {
    color: var(--cat-backend-text);
    background: var(--cat-backend-tint);
  }
  .chip-mobile {
    color: var(--cat-mobile-text);
    background: var(--cat-mobile-tint);
  }
  .chip-data {
    color: var(--cat-data-text);
    background: var(--cat-data-tint);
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
  .chip-network {
    color: var(--cat-network-text);
    background: var(--cat-network-tint);
  }
  .chip-exam {
    color: var(--cat-exam-text);
    background: var(--cat-exam-tint);
  }
  .chip-assignment {
    color: var(--cat-assignment-text);
    background: var(--cat-assignment-tint);
  }
  .chip-career {
    color: var(--cat-career-text);
    background: var(--cat-career-tint);
  }
  .chip-club {
    color: var(--cat-club-text);
    background: var(--cat-club-tint);
  }
  .chip-admin {
    color: var(--cat-admin-text);
    background: var(--cat-admin-tint);
  }
  .chip-noise {
    color: var(--cat-noise-text);
    background: var(--cat-noise-tint);
  }
  .chip-unclassified {
    color: var(--cat-unclassified-text);
    background: var(--cat-unclassified-tint);
  }
</style>
