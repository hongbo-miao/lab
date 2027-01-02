<script lang="ts">
  import AudioRoom from '$lib/components/AudioRoom.svelte';

  let isConnected = $state(false);
</script>

<main>
  {#if isConnected}
    <AudioRoom onDisconnect={() => (isConnected = false)} />
  {:else}
    <button type="button" onclick={() => (isConnected = true)}>Connect</button>
  {/if}
</main>

<style>
  main {
    padding: 16px;
    font-family: monospace;
  }
</style>
