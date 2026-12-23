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

<span
  class="chip"
  class:small
  class:chip-unclassified={meta.groupKey === 'unclassified' || meta.unknown}
  data-cat={meta.key}
>
  <CategoryIcon icon={meta.icon} size={small ? 12 : 14} />
  <span>{display}</span>
</span>

<style>
  .chip {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 3px 8px;
    border: 1px solid var(--cat-color-solid, var(--hairline));
    background: var(--cat-color-tint, var(--paper));
    color: var(--cat-color-text, var(--ink));
    border-radius: 0;
    font-family: var(--font-mono);
    font-size: 10.5px;
    font-weight: 600;
    letter-spacing: 0.025em;
    line-height: 1.25;
    white-space: nowrap;
  }

  .chip.small {
    padding: 2px 7px;
    font-size: 10px;
  }

  .chip-unclassified {
    border-style: dashed;
  }
</style>
