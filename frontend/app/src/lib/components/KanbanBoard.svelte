<script>
  import { dndzone } from 'svelte-dnd-action';

  import { COLUMNS } from '../categories.js';
  import ApplicationCard from './ApplicationCard.svelte';
  import CategoryIcon from './CategoryIcon.svelte';

  let { columns = $bindable({}), onmove = () => {}, onopen = () => {}, isNewFn = () => false } = $props();

  function handleFinalize(event, columnKey) {
    columns[columnKey] = event.detail.items;
    const info = event.detail.info;
    // svelte-dnd-action: hedef bölgede droppedIntoZone, kaynak bölgede droppedIntoAnother
    if (info?.trigger === 'droppedIntoZone') {
      onmove(info.id, columnKey);
    }
  }
</script>

<div class="board" aria-label="Başvuru kartları">
  {#each COLUMNS as column (column.key)}
    <section class="column col-{column.key}" aria-label={column.short}>
      <header class="col-head">
        <CategoryIcon icon={column.icon} size={18} />
        <span class="col-name">
          {column.key === 'unclassified' ? 'Sınıflandırılmamış' : column.short}
        </span>
        <span class="col-count mono-meta">{(columns[column.key] ?? []).length}</span>
      </header>

      <div
        class="col-body"
        use:dndzone={{ items: columns[column.key] ?? [], flipDurationMs: 220 }}
        onconsider={(e) => (columns[column.key] = e.detail.items)}
        onfinalize={(e) => handleFinalize(e, column.key)}
      >
        {#each columns[column.key] ?? [] as item (item.id)}
          <div class="dnd-item">
            <ApplicationCard {item} {onopen} isNewFlag={isNewFn(item)} />
          </div>
        {/each}
        {#if !(columns[column.key] ?? []).length}
          <p class="empty-col mono-meta">Kart yok</p>
        {/if}
      </div>
    </section>
  {/each}
</div>

<style>
  .board {
    display: flex;
    gap: var(--space-3);
    overflow-x: auto;
    scroll-snap-type: x mandatory;
    padding-bottom: var(--space-2);
  }

  .column {
    flex: 0 0 86vw;
    max-width: 420px;
    scroll-snap-align: start;
    border: var(--border);
    background: var(--card);
    display: flex;
    flex-direction: column;
    min-height: 200px;
  }

  @media (min-width: 1100px) {
    .column {
      flex: 1 1 0;
      min-width: 250px;
      max-width: none;
    }
  }

  .col-head {
    display: flex;
    align-items: center;
    gap: var(--space-2);
    padding: var(--space-3);
    border-bottom: var(--border);
    font-weight: 800;
    font-stretch: 115%;
    text-transform: uppercase;
    font-size: 14px;
    letter-spacing: 0.03em;
  }

  .col-frontend .col-head {
    background: var(--cat-frontend-tint);
    color: var(--cat-frontend-text);
  }
  .col-backend .col-head {
    background: var(--cat-backend-tint);
    color: var(--cat-backend-text);
  }
  .col-data .col-head {
    background: var(--cat-data-tint);
    color: var(--cat-data-text);
  }
  .col-network .col-head {
    background: var(--cat-network-tint);
    color: var(--cat-network-text);
  }
  .col-unclassified .col-head {
    background: var(--cat-unclassified-tint);
    color: var(--cat-unclassified-text);
  }


  .col-mobile .col-head {
    background: var(--cat-mobile-tint);
    color: var(--cat-mobile-text);
  }
  .col-devops .col-head {
    background: var(--cat-devops-tint);
    color: var(--cat-devops-text);
  }
  .col-qa .col-head {
    background: var(--cat-qa-tint);
    color: var(--cat-qa-text);
  }
  .col-uiux .col-head {
    background: var(--cat-uiux-tint);
    color: var(--cat-uiux-text);
  }

  .col-count {
    margin-left: auto;
    border: 2px solid currentColor;
    padding: 0 6px;
  }

  .col-body {
    display: flex;
    flex-direction: column;
    gap: var(--space-3);
    padding: var(--space-3);
    flex: 1;
    touch-action: pan-y;
  }

  .dnd-item:focus {
    outline: none;
  }

  .empty-col {
    color: var(--muted);
    text-align: center;
    padding: var(--space-5) 0;
    margin: 0;
  }
</style>
