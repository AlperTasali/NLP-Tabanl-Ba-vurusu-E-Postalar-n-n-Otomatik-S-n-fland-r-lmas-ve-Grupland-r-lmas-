<script>
  import { onDestroy, onMount } from 'svelte';

  import { passwordFocused, passwordShown } from '../passwordFocus.js';

  let { size = 28, animated = false, class: className = '' } = $props();
  const eyeClosed = $derived(animated && $passwordFocused && !$passwordShown);
  let svgEl = $state(null);
  let gazeX = $state(0);
  let gazeY = $state(0);

  function handlePointerMove(event) {
    if (!svgEl) return;
    const rect = svgEl.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    const dx = event.clientX - (rect.left + rect.width / 2);
    const dy = event.clientY - (rect.top + rect.height / 2);
    gazeX = Math.max(-1.5, Math.min(1.5, dx / 90));
    gazeY = Math.max(-1.0, Math.min(1.0, dy / 80));
  }

  onMount(() => {
    if (!animated) return;
    const reduced = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
    if (reduced) return;
    window.addEventListener('pointermove', handlePointerMove, { passive: true });
    // Mobilde tek dokunuşta da göz dokunulan noktaya baksın
    window.addEventListener('pointerdown', handlePointerMove, { passive: true });
  });

  onDestroy(() => {
    if (animated) {
      window.removeEventListener('pointermove', handlePointerMove);
      window.removeEventListener('pointerdown', handlePointerMove);
    }
  });
</script>

<!-- TASNİF amblemi: zarfla gelen göz + prizma kanalı (yeni zarf-kapaklı tasarım) -->
<svg
  bind:this={svgEl}
  class="brand-mark {className}"
  class:animated
  width={size}
  height={size}
  viewBox="9 9 46 46"
  role="img"
  aria-label="TASNİF"
>
  <defs>
    <clipPath id="tasnif-mark-inner">
      <rect x="12.3" y="12.3" width="39.4" height="39.4" />
    </clipPath>
  </defs>
  <rect x="11.45" y="11.45" width="41.1" height="41.1" fill="#F4F0E6" stroke="#171410" stroke-width="1.9" />
  <g clip-path="url(#tasnif-mark-inner)">
    <!-- zarf kapak kıvrımları -->
    <path d="M 12.2 14.5 L 21.6 24.2" fill="none" stroke="#171410" stroke-width="2" />
    <path d="M 51.8 14.3 L 37.6 28.6" fill="none" stroke="#171410" stroke-width="2" />
    <polygon points="20.7,28.5 25.4,28.5 45.5,51.7 40.3,51.7" fill="#16233F" stroke="#171410" stroke-width="2.6" />
    <polygon points="27.5,28.5 33.1,28.5 51.7,48.8 51.7,51.7 48.2,51.7" fill="#E0A800" stroke="#171410" stroke-width="2.6" />
    <polygon points="35.1,28.5 40.4,28.5 51.7,40.3 51.7,45.7" fill="#D92B1F" stroke="#171410" stroke-width="2.6" />
    {#if eyeClosed}
      <g class="brand-eye closed">
        <path
          d="M 15.8 27 Q 26.8 34 37.8 27.2"
          fill="none"
          stroke="#171410"
          stroke-width="2.6"
          stroke-linecap="round"
        />
        <path
          d="M 19.4 29.8 L 18.2 32.3 M 24 31.4 L 23.5 34 M 28.8 31.8 L 28.8 34.4 M 33.6 30.8 L 34.4 33.3 M 37.2 28.8 L 38.6 30.9"
          fill="none"
          stroke="#171410"
          stroke-width="1.7"
          stroke-linecap="round"
        />
      </g>
    {:else}
      <g class="brand-eye open">
        <path
          d="M 15.4 26.5 Q 20.5 20.9 26.8 20.3 Q 33.2 20.5 38.2 26.9 Q 33 32.5 26.4 33 Q 19.8 32.6 15.4 26.5 Z"
          fill="#F4F0E6"
          stroke="#171410"
          stroke-width="2.5"
          stroke-linejoin="round"
        />
        <g
          class="brand-eye-pupil"
          style="transform: translate({gazeX}px, {gazeY}px)"
        >
          <circle cx="27.1" cy="26.55" r="5.45" fill="#D92B1F" stroke="#171410" stroke-width="1.35" />
          <circle cx="27.1" cy="26.55" r="2.15" fill="#171410" />
          <polygon points="27.45,25.95 29.45,24.65 29.95,26.55" fill="#F4F0E6" />
        </g>
      </g>
    {/if}
  </g>
  <rect x="11.45" y="11.45" width="41.1" height="41.1" fill="none" stroke="#171410" stroke-width="1.9" />
</svg>


<style>
  .brand-eye {
    transform-box: fill-box;
    transform-origin: center;
  }

  .brand-eye.closed {
    animation: brand-eye-close 180ms var(--ease-out-expo, ease-out) both;
  }

  .brand-eye.open {
    animation: brand-eye-open 180ms var(--ease-out-expo, ease-out) both;
  }

  .brand-eye-pupil {
    transition: transform 90ms linear;
  }

  @keyframes brand-eye-close {
    from {
      transform: scaleY(1);
      opacity: 0.5;
    }
    to {
      transform: scaleY(1);
      opacity: 1;
    }
  }

  @keyframes brand-eye-open {
    from {
      transform: scaleY(0.25);
      opacity: 0.5;
    }
    to {
      transform: scaleY(1);
      opacity: 1;
    }
  }
</style>
