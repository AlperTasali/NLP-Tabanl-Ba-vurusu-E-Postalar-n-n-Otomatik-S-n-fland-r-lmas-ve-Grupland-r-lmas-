<script>
  // Landing hero: Gemini ile üretilen afiş illüstrasyonu + hafif hareket katmanı.
  // Azaltılmış hareket tercihi global theme.css kuralıyla durdurulur.
  let { alt = 'TASNİF afiş illüstrasyonu: sol üstten gelen zarflar merkezdeki gözde sınıflandırılıp sağ alta renkli kanallara dönüşür.' } = $props();

  const ENVELOPES = [
    { x: 38, y: 72, dx: 150, dy: 96, rot: -18, dur: 6.5, delay: 0, s: 0.85, fill: '#F4F0E6' },
    { x: 172, y: 128, dx: 130, dy: 86, rot: 12, dur: 8, delay: 1.4, s: 0.7, fill: '#D92B1F' },
    { x: 244, y: 214, dx: 118, dy: 78, rot: -14, dur: 7.2, delay: 2.8, s: 0.62, fill: '#E0A800' },
    { x: 72, y: 238, dx: 145, dy: 92, rot: 8, dur: 9.2, delay: 3.9, s: 0.74, fill: '#16233F' },
    { x: 330, y: 272, dx: 98, dy: 66, rot: 20, dur: 6.6, delay: 4.8, s: 0.58, fill: '#F4F0E6' },
    { x: 402, y: 196, dx: 90, dy: 60, rot: -22, dur: 9.8, delay: 1.9, s: 0.55, fill: '#111111' },
  ];
</script>

<figure class="poster-eye">
  <div class="art-frame">
    <img class="art-img" src="/brand/afis-artwork.jpg" {alt} width="1600" height="1200" />
    <svg class="art-motion" viewBox="0 0 1200 900" aria-hidden="true">
      <!-- göz çevresinde nefes alan sinyal halkaları -->
      <g class="pulse-group">
        <circle class="pulse pulse-a" cx="604" cy="452" r="224" />
        <circle class="pulse pulse-b" cx="604" cy="452" r="282" />
      </g>

      <!-- göz bebeği yansıması: hafif bakış hareketi -->
      <g class="glint-look">
        <circle cx="591" cy="440" r="5.5" fill="#F4F0E6" opacity="0.8" />
        <path d="M 600 446 l 11 -4 l -1 9 z" fill="#F4F0E6" opacity="0.5" />
      </g>

      <!-- sol üstten göze akan zarflar -->
      <g class="stream-envelopes">
        {#each ENVELOPES as env, i (i)}
          <g
            class="drift-env"
            style="--x:{env.x}px; --y:{env.y}px; --dx:{env.dx}px; --dy:{env.dy}px; --rot:{env.rot}deg; --dur:{env.dur}s; --delay:{env.delay}s; --s:{env.s}; --fill:{env.fill};"
          >
            <g class="env-shape">
              <rect x="-26" y="-17" width="52" height="34" fill={env.fill} stroke="#171410" stroke-width="3.2" />
              <path d="M -26 -17 L 0 4 L 26 -17" fill="none" stroke={env.fill === '#16233F' || env.fill === '#111111' ? '#F4F0E6' : '#171410'} stroke-width="3.2" />
            </g>
          </g>
        {/each}
      </g>

      <!-- sağ alt kanallarda akan sinyal işaretleri -->
      <g class="channel-sparks">
        <path class="spark-line spark-1" d="M 652 486 C 790 520 960 430 1180 318" />
        <path class="spark-line spark-2" d="M 654 492 C 788 552 924 596 1192 574" />
        <path class="spark-line spark-3" d="M 652 498 C 766 596 888 704 1188 734" />
        <path class="spark-line spark-4" d="M 654 500 C 736 626 802 764 852 906" />
        <path class="spark-line spark-5" d="M 644 502 C 704 642 752 780 782 906" />
      </g>
    </svg>
  </div>
  <figcaption class="art-cap mono-label">
    <span>TASNİF // ŞEKİL 01</span>
    <span>AKIŞ → KANALLAR</span>
  </figcaption>
</figure>

<style>
  .poster-eye {
    margin: 0;
    border: var(--border);
    background: var(--card);
    padding: var(--space-3);
    box-shadow: 10px 10px 0 var(--hard-shadow);
  }

  .art-frame {
    position: relative;
    overflow: hidden;
    border: var(--border);
    background: var(--paper);
    aspect-ratio: 4 / 3;
  }

  .art-img {
    display: block;
    width: 100%;
    height: 100%;
    object-fit: cover;
    animation: art-drift 16s ease-in-out infinite alternate;
    will-change: transform;
  }

  .art-motion {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    pointer-events: none;
    overflow: visible;
  }

  @keyframes art-drift {
    from {
      transform: scale(1.01) translate(0, 0);
    }
    to {
      transform: scale(1.035) translate(-5px, 3px);
    }
  }

  .pulse {
    fill: none;
    stroke-width: 2;
    transform-box: view-box;
    transform-origin: 604px 452px;
    opacity: 0;
  }

  .pulse-a {
    stroke: #d92b1f;
    stroke-dasharray: 4 12;
    animation: pulse-ring 6.5s ease-out infinite;
  }

  .pulse-b {
    stroke: #c9a227;
    stroke-width: 1.5;
    stroke-dasharray: 2 14;
    animation: pulse-ring 6.5s ease-out 2.2s infinite;
  }

  @keyframes pulse-ring {
    0% {
      transform: scale(0.94);
      opacity: 0;
    }
    28% {
      opacity: 0.55;
    }
    100% {
      transform: scale(1.12);
      opacity: 0;
    }
  }

  .glint-look {
    animation: glint-look 7s ease-in-out infinite;
    transform-box: view-box;
  }

  @keyframes glint-look {
    0%,
    100% {
      transform: translate(0, 0);
    }
    28% {
      transform: translate(-5px, -3px);
    }
    62% {
      transform: translate(6px, 4px);
    }
  }

  .drift-env {
    opacity: 0;
    transform: translate(var(--x), var(--y)) rotate(var(--rot)) scale(var(--s));
    animation: env-flow var(--dur) cubic-bezier(0.4, 0, 0.6, 1) var(--delay) infinite;
    transform-box: view-box;
    will-change: transform, opacity;
  }

  @keyframes env-flow {
    0% {
      opacity: 0;
      transform: translate(var(--x), var(--y)) rotate(var(--rot)) scale(var(--s));
    }
    12% {
      opacity: 0.92;
    }
    78% {
      opacity: 0.88;
    }
    100% {
      opacity: 0;
      transform: translate(calc(var(--x) + var(--dx)), calc(var(--y) + var(--dy)))
        rotate(calc(var(--rot) + 16deg)) scale(calc(var(--s) * 0.62));
    }
  }

  .spark-line {
    fill: none;
    stroke-width: 4;
    stroke-linecap: square;
    stroke-dasharray: 2 26;
    opacity: 0.85;
    animation: spark-flow 2.8s linear infinite;
  }

  .spark-1 { stroke: #f4f0e6; animation-delay: 0s; }
  .spark-2 { stroke: #171410; animation-delay: 0.5s; }
  .spark-3 { stroke: #f4f0e6; animation-delay: 1s; }
  .spark-4 { stroke: #f4f0e6; animation-delay: 1.4s; }
  .spark-5 { stroke: #e0a800; animation-delay: 0.8s; }

  @keyframes spark-flow {
    to {
      stroke-dashoffset: -56;
    }
  }

  .art-cap {
    display: flex;
    justify-content: space-between;
    gap: var(--space-3);
    padding-top: var(--space-3);
    margin-top: var(--space-2);
    border-top: 2px solid var(--ink);
    color: var(--muted);
    font-size: 10px;
  }

  @media (max-width: 560px) {
    .poster-eye {
      padding: var(--space-2);
      box-shadow: 6px 6px 0 var(--hard-shadow);
    }

    .art-cap {
      font-size: 9px;
    }
  }
</style>
