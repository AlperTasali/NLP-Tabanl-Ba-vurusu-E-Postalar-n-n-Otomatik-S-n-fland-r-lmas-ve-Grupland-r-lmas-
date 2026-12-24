<script>
  import { onDestroy, onMount } from 'svelte';

  import { api } from '#lib/api.js';

  let {
    applicationId,
    attachmentId = null,
    senderAvatarUrl = '',
    initials = '?',
    large = false,
    tone = 'var(--cat-unclassified-solid)',
  } = $props();

  let emailUrl = $state(null);
  let url = $state(null);

  // Gönderen e-postasının avatarı varsa önce onu göster; yoksa ek Fotoğrafına,
  // o da yoksa baş harflere düş. Görsel yüklenmeden önce kırık simge gösterme.
  $effect(() => {
    if (!senderAvatarUrl || typeof Image === 'undefined') {
      emailUrl = null;
      return;
    }
    let active = true;
    const image = new Image();
    image.referrerPolicy = 'no-referrer';
    image.onload = () => {
      if (active) emailUrl = senderAvatarUrl;
    };
    image.onerror = () => {
      if (active) emailUrl = null;
    };
    image.src = senderAvatarUrl;
    return () => {
      active = false;
    };
  });

  onMount(async () => {
    if (!attachmentId) return;
    try {
      url = await api.applications.attachmentUrl(applicationId, attachmentId);
    } catch {
      url = null;
    }
  });

  onDestroy(() => {
    if (url) URL.revokeObjectURL(url);
  });
</script>

{#if emailUrl}
  <img
    class="photo"
    class:large
    src={emailUrl}
    alt="Gönderen görseli"
    loading="lazy"
    decoding="async"
    referrerpolicy="no-referrer"
  />
{:else if url}
  <img class="photo" class:large src={url} alt="Aday fotoğrafı" />
{:else}
  <span class="avatar" class:large style="background: {tone}" aria-hidden="true">{initials}</span>
{/if}

<style>
  .avatar {
    width: 36px;
    height: 36px;
    flex: 0 0 36px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    border: 1px solid var(--ink);
    color: var(--paper);
    font-weight: 700;
    font-size: 12px;
    letter-spacing: 0.02em;
    background: var(--ink);
  }

  .photo {
    width: 36px;
    height: 36px;
    flex: 0 0 36px;
    object-fit: cover;
    border: 1px solid var(--ink);
    display: block;
    background: var(--paper);
  }

  .avatar.large {
    width: 84px;
    height: 84px;
    flex-basis: 84px;
    font-size: 26px;
  }

  .photo.large {
    width: 120px;
    height: 120px;
    flex-basis: 120px;
  }
</style>
