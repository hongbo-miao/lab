<script lang="ts">
  import Loader2 from '@lucide/svelte/icons/loader-2';
  import Play from '@lucide/svelte/icons/play';
  import Square from '@lucide/svelte/icons/square';
  import { onDestroy } from 'svelte';
  import Button from '@/components/ui/button/button.svelte';
  import createEmergencyAudioStream from '@/Emergency/utils/createEmergencyAudioStream.svelte';

  const { state: streamState, connect, disconnect, close } = createEmergencyAudioStream();

  onDestroy(() => void close());
</script>

<div class="mx-auto flex max-w-4xl flex-col p-6">
  <div>
    <h1 class="text-3xl font-semibold">Emergency</h1>
  </div>

  <div class="flex flex-wrap items-center gap-4">
    <Button
      type="button"
      size="icon"
      class="cursor-pointer disabled:cursor-not-allowed"
      onclick={() => void connect()}
      disabled={streamState.isConnecting || streamState.isConnected}
    >
      {#if streamState.isConnecting}
        <Loader2 aria-hidden="true" class="h-4 w-4 animate-spin" />
      {:else}
        <Play aria-hidden="true" class="h-4 w-4" />
      {/if}
    </Button>
    <Button
      type="button"
      size="icon"
      variant="outline"
      class="cursor-pointer disabled:cursor-not-allowed"
      onclick={() => void disconnect()}
      disabled={!streamState.isConnected}
    >
      <Square aria-hidden="true" class="h-4 w-4" />
    </Button>
    <span class="text-sm text-muted-foreground">Chunks received: {streamState.chunkCount}</span>
  </div>

  {#if streamState.errorMessage}
    <div class="text-sm text-destructive">{streamState.errorMessage}</div>
  {/if}
</div>
