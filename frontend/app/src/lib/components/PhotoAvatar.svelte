<script>
  import { onDestroy, onMount } from 'svelte';

  import { api } from '#lib/api.js';

  let {
    applicationId,
    attachmentId = null,
    initials = '?',
    large = false,
    tone = 'var(--cat-unclassified-solid)',
  } = $props();

  let url = $state(null);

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

{#if url}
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
    border: 2px solid var(--ink);
    color: #fff;
    font-weight: 900;
    font-stretch: 115%;
    font-size: 13px;
    letter-spacing: 0.02em;
    background: var(--cat-unclassified-solid);
  }

  .photo {
    width: 36px;
    height: 36px;
    flex: 0 0 36px;
    object-fit: cover;
    border: 2px solid var(--ink);
    display: block;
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
