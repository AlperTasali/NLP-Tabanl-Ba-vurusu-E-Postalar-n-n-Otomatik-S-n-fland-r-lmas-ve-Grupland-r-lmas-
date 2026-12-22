<script>
  let { icon = 'unknown', size = 16 } = $props();
</script>

<!-- Geometrik kategori piktogramları: kare/çizgi sözlüğü, 2px çizgi -->
<svg
  width={size}
  height={size}
  viewBox="0 0 24 24"
  fill="none"
  stroke="currentColor"
  stroke-width="2"
  stroke-linecap="square"
  aria-hidden="true"
>
  {#if icon === 'monitor'}
    <rect x="3" y="4" width="18" height="12" />
    <path d="M8 20h8M12 16v4" />
  {:else if icon === 'server'}
    <rect x="4" y="4" width="16" height="6" />
    <rect x="4" y="14" width="16" height="6" />
    <path d="M7 7h.01M7 17h.01" />
  {:else if icon === 'database'}
    <ellipse cx="12" cy="5" rx="8" ry="3" />
    <path d="M4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5" />
    <path d="M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3" />
  {:else if icon === 'network'}
    <circle cx="12" cy="5" r="2.5" />
    <circle cx="5" cy="19" r="2.5" />
    <circle cx="19" cy="19" r="2.5" />
    <path d="M12 7.5 6.5 16.8M12 7.5l5.5 9.3M7.5 19h9" />
  {:else if icon === 'mobile'}
    <rect x="7" y="2.5" width="10" height="19" />
    <path d="M11 18.5h2" />
  {:else if icon === 'devops'}
    <path d="M20 12a8 8 0 1 1-2.34-5.66" />
    <path d="M20 3v4h-4" />
  {:else if icon === 'qa'}
    <rect x="4" y="4" width="16" height="16" />
    <path d="M8.5 12.5l2.5 2.5 4.5-5" />
  {:else if icon === 'uiux'}
    <path d="M12 3l7 9-7 9-7-9z" />
    <circle cx="12" cy="12" r="2" fill="currentColor" stroke="none" />
  {:else if icon === 'exam'}
    <rect x="4" y="3" width="16" height="18" />
    <path d="M8 8h8M8 12h8M8 16h5" />
    <path d="M15.5 16l1.5 1.5 3-3" />
  {:else if icon === 'assignment'}
    <rect x="5" y="4" width="14" height="17" />
    <rect x="9" y="2" width="6" height="4" fill="currentColor" stroke="none" />
    <path d="M9 11h6M9 15h6" />
  {:else if icon === 'career'}
    <rect x="3" y="7" width="18" height="13" />
    <path d="M9 7V4h6v3M3 12h18" />
    <rect x="10" y="11" width="4" height="3" fill="currentColor" stroke="none" />
  {:else if icon === 'club'}
    <path d="M12 3l2.6 5.6 6.1.6-4.6 4.1 1.3 6-5.4-3.1-5.4 3.1 1.3-6L3.3 9.2l6.1-.6z" />
  {:else if icon === 'admin'}
    <path d="M3 21h18M5 21V9l7-6 7 6v12" />
    <path d="M9 21v-6h6v6" />
  {:else if icon === 'noise'}
    <path d="M3 10v4h4l6 4V6L7 10z" />
    <path d="M17 9a4 4 0 0 1 0 6M19.5 6.5a8 8 0 0 1 0 11" />
  {:else if icon === 'clip'}
    <path
      d="M21.4 11.05l-9.19 9.19a6 6 0 0 1-8.49-8.49l9.19-9.19a4 4 0 0 1 5.66 5.66l-9.2 9.19a2 2 0 0 1-2.83-2.83l8.49-8.48"
    />
  {:else if icon === 'wedge'}
    <path d="M4 20 20 4v16z" fill="currentColor" stroke="none" />
    <rect x="3" y="3" width="4" height="4" fill="currentColor" stroke="none" />
  {:else if icon === 'square'}
    <rect x="5" y="5" width="14" height="14" fill="currentColor" stroke="none" />
  {:else}
    <rect x="4" y="4" width="16" height="16" />
    <path d="M9.5 9.5 14.5 14.5M14.5 9.5 9.5 14.5" />
  {/if}
</svg>
