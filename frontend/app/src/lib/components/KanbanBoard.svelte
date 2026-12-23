<script>
  import { dndzone } from 'svelte-dnd-action';

  import { buildColumns, taxonomy } from '../taxonomy.js';
  import ApplicationCard from './ApplicationCard.svelte';
  import CategoryIcon from './CategoryIcon.svelte';

  let { columns = $bindable({}), onmove = () => {}, onopen = () => {}, isNewFn = () => false, learnedIds = new Set() } = $props();
  const columnDefs = $derived(buildColumns($taxonomy));

  function handleFinalize(event, columnKey) {
    columns[columnKey] = event.detail.items;
    const info = event.detail.info;
    if (info?.trigger === 'droppedIntoZone') {
      onmove(info.id, columnKey);
    }
  }
</script>

<div class="board" aria-label="Başvuru kartları">
  {#each columnDefs as column (column.groupKey)}
    <section class="lane" data-cat={column.key} aria-label={column.short}>
      <header class="lane-head">
        <span class="lane-title">
          <CategoryIcon icon={column.icon} size={16} />
          <span class="lane-name">
            {column.groupKey === 'unclassified' ? 'Sınıflandırılmamış' : column.short}
          </span>
        </span>
        <span class="lane-count mono-meta">{(columns[column.groupKey] ?? []).length}</span>
      </header>

      <div
        class="lane-body"
        use:dndzone={{ items: columns[column.groupKey] ?? [], flipDurationMs: 200 }}
        onconsider={(e) => (columns[column.groupKey] = e.detail.items)}
        onfinalize={(e) => handleFinalize(e, column.groupKey)}
      >
        {#each columns[column.groupKey] ?? [] as item (item.id)}
          <div class="dnd-item">
            <ApplicationCard {item} {onopen} isNewFlag={isNewFn(item)} learned={learnedIds.has(item.id)} />
          </div>
        {/each}
        {#if !(columns[column.groupKey] ?? []).length}
          <p class="empty-lane mono-meta">Kart yok</p>
        {/if}
      </div>
    </section>
  {/each}
</div>

<style>
  .board {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }

  .lane {
    display: grid;
    grid-template-columns: 168px minmax(0, 1fr);
    border: 1px solid var(--hairline);
    border-left: 6px solid var(--cat-color-solid, var(--ink));
    background: var(--card);
    min-height: 104px;
  }

  .lane-head {
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    justify-content: space-between;
    gap: 8px;
    padding: 10px 12px;
    border-right: 1px solid var(--hairline);
    background: var(--cat-color-tint, var(--paper));
    color: var(--cat-color-text, var(--ink));
  }

  .lane-title {
    display: inline-flex;
    align-items: flex-start;
    gap: 8px;
    font-weight: 700;
    text-transform: uppercase;
    font-size: 11.5px;
    letter-spacing: 0.04em;
    line-height: 1.3;
    color: inherit;
  }

  .lane-title :global(svg) {
    flex: 0 0 auto;
    color: inherit;
    margin-top: 1px;
  }

  .lane-count {
    color: inherit;
    font-size: 11px;
  }

  .lane-body {
    display: flex;
    flex-direction: row;
    gap: 10px;
    padding: 10px;
    overflow-x: auto;
    align-items: stretch;
    min-height: 86px;
  }

  .dnd-item {
    flex: 0 0 268px;
    max-width: 268px;
  }

  .empty-lane {
    color: var(--muted);
    align-self: center;
    margin: 0 auto;
    font-size: 11px;
  }

  @media (max-width: 720px) {
    .lane {
      grid-template-columns: 1fr;
    }

    .lane-head {
      flex-direction: row;
      align-items: center;
      border-right: 0;
      border-bottom: 1px solid var(--hairline);
      padding: 8px 10px;
    }

    .dnd-item {
      flex-basis: 232px;
      max-width: 232px;
    }
  }
</style>
