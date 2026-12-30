<script lang="ts">
  import type { Snippet } from 'svelte';
  import HmLoading from '@/shared/components/Loading.svelte';

  type Props = {
    children: Snippet;
  };

  const { children }: Props = $props();
</script>

<svelte:boundary>
  {@render children()}
  {#snippet pending()}
    <HmLoading />
  {/snippet}
</svelte:boundary>
