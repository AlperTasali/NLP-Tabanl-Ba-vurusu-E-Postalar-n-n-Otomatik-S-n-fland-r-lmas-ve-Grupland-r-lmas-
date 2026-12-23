<script>
  // Landing hero: final TASNİF yatay animasyonu (Gemini GIF).
  // Hareketli görsel doğrudan /brand/afis-animasyon-yatay.gif dosyasından gelir.
  let { alt = 'TASNİF animasyonu: sol üstten kaosla gelen zarflar merkezdeki gözde sınıflandırılıp sağ alta düzenli renkli şeritlere dönüşür.' } = $props();
</script>

<figure class="poster-eye">
  <div class="art-frame">
    <img class="art-img" src="/brand/afis-animasyon-yatay.gif" {alt} width="640" height="360" />
  </div>
  <figcaption class="art-cap mono-label">
    <span>TASNİF // ŞEKİL 01</span>
    <span>İÇERİ KAOS → DIŞARI DÜZEN</span>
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
