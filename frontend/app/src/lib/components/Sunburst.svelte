<script>
  let { size = 220, color = 'var(--brass)' } = $props();
  const rays = Array.from({ length: 17 }, (_, i) => i * (180 / 16));
</script>

<!-- Deco güneş patlaması: yalnızca Login/CompanyProfile vitrininde -->
<svg
  width={size}
  height={size / 2}
  viewBox="0 0 220 110"
  aria-hidden="true"
  style="color: {color}"
>
  {#each rays as angle}
    <line
      x1="110"
      y1="110"
      x2={110 + 108 * Math.cos((angle * Math.PI) / 180)}
      y2={110 - 108 * Math.sin((angle * Math.PI) / 180)}
      stroke="currentColor"
      stroke-width="2"
    />
  {/each}
  <circle cx="110" cy="110" r="14" fill="currentColor" />
</svg>
