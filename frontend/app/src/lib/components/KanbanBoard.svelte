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
    // svelte-dnd-action: hedef bölgede droppedIntoZone, kaynak bölgede droppedIntoAnother
    if (info?.trigger === 'droppedIntoZone') {
      onmove(info.id, columnKey);
    }
  }
</script>

<!-- Yatay şeritler: her kategori bir şerit, kartlar soldan sağa akar -->
<div class="board" aria-label="Başvuru kartları">
  {#each columnDefs as column (column.groupKey)}
    <section class="lane col-{column.key}" aria-label={column.short}>
      <header class="lane-head">
        <CategoryIcon icon={column.icon} size={20} />
        <span class="lane-name">
          {column.groupKey === 'unclassified' ? 'Sınıflandırılmamış' : column.short}
        </span>
        <span class="lane-count mono-meta">{(columns[column.groupKey] ?? []).length}</span>
      </header>

      <div
        class="lane-body"
        use:dndzone={{ items: columns[column.groupKey] ?? [], flipDurationMs: 220 }}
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
    gap: var(--space-3);
  }

  .lane {
    display: grid;
    grid-template-columns: 170px 1fr;
    border: var(--border);
    background: var(--card);
    min-height: 150px;
  }

  .lane-head {
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: var(--space-2);
    padding: var(--space-3);
    border-right: var(--border);
    font-weight: 800;
    font-stretch: 115%;
    text-transform: uppercase;
    font-size: 13px;
    letter-spacing: 0.03em;
    line-height: 1.3;
  }

  .lane-count {
    border: 2px solid currentColor;
    padding: 0 6px;
    font-size: 12px;
  }

  .col-frontend .lane-head {
    background: var(--cat-frontend-tint);
    color: var(--cat-frontend-text);
  }
  .col-backend .lane-head {
    background: var(--cat-backend-tint);
    color: var(--cat-backend-text);
  }
  .col-mobile .lane-head {
    background: var(--cat-mobile-tint);
    color: var(--cat-mobile-text);
  }
  .col-data .lane-head {
    background: var(--cat-data-tint);
    color: var(--cat-data-text);
  }
  .col-devops .lane-head {
    background: var(--cat-devops-tint);
    color: var(--cat-devops-text);
  }
  .col-qa .lane-head {
    background: var(--cat-qa-tint);
    color: var(--cat-qa-text);
  }
  .col-uiux .lane-head {
    background: var(--cat-uiux-tint);
    color: var(--cat-uiux-text);
  }
  .col-network .lane-head {
    background: var(--cat-network-tint);
    color: var(--cat-network-text);
  }
  .col-unclassified .lane-head {
    background: var(--cat-unclassified-tint);
    color: var(--cat-unclassified-text);
  }
  .col-exam .lane-head {
    background: var(--cat-exam-tint);
    color: var(--cat-exam-text);
  }
  .col-assignment .lane-head {
    background: var(--cat-assignment-tint);
    color: var(--cat-assignment-text);
  }
  .col-career .lane-head {
    background: var(--cat-career-tint);
    color: var(--cat-career-text);
  }
  .col-club .lane-head {
    background: var(--cat-club-tint);
    color: var(--cat-club-text);
  }
  .col-admin .lane-head {
    background: var(--cat-admin-tint);
    color: var(--cat-admin-text);
  }
  .col-noise .lane-head {
    background: var(--cat-noise-tint);
    color: var(--cat-noise-text);
  }

  .lane-body {
    display: flex;
    flex-direction: row;
    gap: var(--space-3);
    padding: var(--space-3);
    overflow-x: auto;
    align-items: stretch;
    min-height: 132px;
  }

  .dnd-item {
    flex: 0 0 270px;
    max-width: 270px;
  }

  .dnd-item:focus {
    outline: none;
  }

  .empty-lane {
    color: var(--muted);
    align-self: center;
    margin: 0 auto;
    text-transform: uppercase;
    letter-spacing: 0.08em;
  }

  @media (max-width: 720px) {
    .lane {
      grid-template-columns: 1fr;
    }

    .lane-head {
      flex-direction: row;
      align-items: center;
      border-right: 0;
      border-bottom: var(--border);
    }

    .lane-count {
      margin-left: auto;
    }

    .dnd-item {
      flex-basis: 230px;
      max-width: 230px;
    }
  }
</style>
