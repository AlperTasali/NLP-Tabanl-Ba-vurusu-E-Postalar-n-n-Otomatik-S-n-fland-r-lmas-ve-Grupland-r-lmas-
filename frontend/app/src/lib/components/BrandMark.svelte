<script>
  let { size = 28, animated = false, class: className = '' } = $props();
</script>

<!-- TASNİF amblemi: zarfla gelen göz + prizma kanalı (yeni zarf-kapaklı tasarım) -->
<svg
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
    <g class="brand-eye">
      <path
        d="M 15.4 26.5 Q 20.5 20.9 26.8 20.3 Q 33.2 20.5 38.2 26.9 Q 33 32.5 26.4 33 Q 19.8 32.6 15.4 26.5 Z"
        fill="#F4F0E6"
        stroke="#171410"
        stroke-width="2.5"
        stroke-linejoin="round"
      />
      <circle cx="27.1" cy="26.55" r="5.45" fill="#D92B1F" stroke="#171410" stroke-width="1.35" />
      <circle cx="27.1" cy="26.55" r="2.15" fill="#171410" />
      <polygon points="27.45,25.95 29.45,24.65 29.95,26.55" fill="#F4F0E6" />
    </g>
  </g>
  <rect x="11.45" y="11.45" width="41.1" height="41.1" fill="none" stroke="#171410" stroke-width="1.9" />
</svg>


<style>
  .brand-eye {
    transform-box: fill-box;
    transform-origin: center;
  }

  .brand-mark.animated .brand-eye {
    animation: brand-blink 7s ease-in-out infinite;
  }

  @keyframes brand-blink {
    0%, 91%, 100% {
      transform: scaleY(1);
    }
    94%, 96% {
      transform: scaleY(0.08);
    }
  }
</style>
