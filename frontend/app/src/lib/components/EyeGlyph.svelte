<script>
  let {
    size = 18,
    state = 'open',
    animated = false,
    class: className = '',
  } = $props();
</script>

<svg
  class="eye-glyph {className}"
  class:scan={animated && state !== 'closed'}
  class:closed={state === 'closed'}
  width={size}
  height={Math.round(size * 0.78)}
  viewBox="0 0 32 25"
  aria-hidden="true"
  focusable="false"
>
  {#if state === 'closed'}
    <g class="eye-closed-shape">
      <path
        d="M3.5 11.5 Q16 19 28.5 11.5"
        fill="none"
        stroke="#171410"
        stroke-width="2.4"
        stroke-linecap="round"
      />
      <path d="M6.5 13.4 L4.8 16.8 M11.5 15.7 L10.8 19.2 M16 16.3 L16 19.8 M20.5 15.7 L21.2 19.2 M25.5 13.4 L27.2 16.8" fill="none" stroke="#171410" stroke-width="1.9" stroke-linecap="round" />
    </g>
  {:else}
    <g class="eye-open-shape">
      <path
        d="M3 12.5 Q16 2.6 29 12.5 Q16 22.4 3 12.5 Z"
        fill="#F4F0E6"
        stroke="#171410"
        stroke-width="2.3"
        stroke-linejoin="round"
      />
      <circle cx="16" cy="12.5" r="5.2" fill="#D92B1F" stroke="#171410" stroke-width="1.25" />
      <circle cx="16" cy="12.5" r="2.1" fill="#171410" />
      <polygon points="16.5,11.8 18.4,10.6 18.8,12.5" fill="#F4F0E6" />
    </g>
  {/if}
</svg>

<style>
  .eye-glyph {
    display: inline-block;
    flex: 0 0 auto;
    vertical-align: -0.12em;
    overflow: visible;
  }

  .eye-open-shape,
  .eye-closed-shape {
    transform-box: fill-box;
    transform-origin: center;
  }

  .eye-open-shape {
    animation: eye-open-in 190ms var(--ease-out-expo, ease-out) both;
  }

  .eye-closed-shape {
    animation: eye-close-in 190ms var(--ease-out-expo, ease-out) both;
  }

  .eye-glyph.scan .eye-open-shape {
    animation: eye-scan 1.15s ease-in-out infinite alternate;
  }

  .eye-glyph.scan .eye-open-shape circle:first-of-type {
    animation: eye-pupil-scan 1.15s ease-in-out infinite alternate;
  }

  @keyframes eye-open-in {
    from {
      transform: scaleY(0.15);
      opacity: 0.4;
    }
    to {
      transform: scaleY(1);
      opacity: 1;
    }
  }

  @keyframes eye-close-in {
    from {
      transform: scaleY(1);
      opacity: 0.6;
    }
    to {
      transform: scaleY(1);
      opacity: 1;
    }
  }

  @keyframes eye-scan {
    from {
      transform: scaleY(1);
    }
    92% {
      transform: scaleY(1);
    }
    97% {
      transform: scaleY(0.18);
    }
    to {
      transform: scaleY(1);
    }
  }

  @keyframes eye-pupil-scan {
    from {
      transform: translateX(-1.6px);
    }
    to {
      transform: translateX(1.6px);
    }
  }
</style>
