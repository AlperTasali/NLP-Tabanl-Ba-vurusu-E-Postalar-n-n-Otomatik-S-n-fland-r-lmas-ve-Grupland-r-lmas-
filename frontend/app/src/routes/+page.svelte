<script>
  import { goto } from '$app/navigation';
  import { onMount } from 'svelte';

  import { session } from '#lib/store.js';

  onMount(() => {
    goto($session.user ? '/applications' : '/login', { replaceState: true });
  });
</script>
