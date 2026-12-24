<script>
  import { onMount } from 'svelte';

  // Landing hero: final TASNİF yatay animasyonu (Gemini GIF).
  // Hareketli görsel doğrudan /brand/afis-animasyon-yatay.gif dosyasından gelir.
  // Hareket azaltma tercihinde ilk kare (statik afiş) gösterilir; kullanıcı oynatabilir.
  let { alt = 'TASNİF animasyonu: sol üstten kaosla gelen zarflar merkezdeki gözde sınıflandırılıp sağ alta düzenli renkli şeritlere dönüşür.' } = $props();
  let paused = $state(false);

  onMount(() => {
    if (typeof window !== 'undefined' && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) {
      paused = true;
    }
  });
</script>

<figure class="poster-eye">
  <div class="art-frame" class:paused>
    <img
      class="art-img"
      src={paused ? '/brand/afis-artwork-v3.jpg' : '/brand/afis-animasyon-yatay-v3.gif'}
      {alt}
      width="640"
      height="360"
    />
  </div>
  <figcaption class="art-cap mono-label">
    <span>TASNİF // ŞEKİL 01</span>
    <span class="art-controls">
      <button
        type="button"
        class="art-toggle"
        aria-pressed={paused}
        onclick={() => (paused = !paused)}
      >
        {paused ? 'Oynat' : 'Duraklat'}
      </button>
      <span>İÇERİ KAOS → DIŞARI DÜZEN</span>
    </span>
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
    aspect-ratio: 16 / 9;
  }

  .art-img {
    display: block;
    width: 100%;
    height: 100%;
    object-fit: cover;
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
    align-items: center;
  }

  .art-controls {
    display: inline-flex;
    align-items: center;
    gap: var(--space-2);
    flex-wrap: wrap;
    justify-content: flex-end;
  }

  .art-toggle {
    border: 1px solid var(--hairline);
    background: var(--paper);
    color: var(--ink);
    font-family: var(--font-mono);
    font-size: 10px;
    font-weight: 600;
    padding: 3px 7px;
    border-radius: 0;
  }

  .art-toggle:hover {
    border-color: var(--ink);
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
