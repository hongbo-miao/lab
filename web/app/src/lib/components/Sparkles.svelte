<script lang="ts">
  import Sparkle from '$lib/components/Sparkle.svelte';
  import generateSparkle, { type SparkleData } from '$lib/utils/generateSparkle';
  import startRandomInterval from '$lib/utils/startRandomInterval';
  import type { Snippet } from 'svelte';

  type Props = {
    children: Snippet;
  };

  const { children }: Props = $props();

  let sparkles = $state.raw<ReadonlyArray<SparkleData>>([]);

  $effect(() =>
    startRandomInterval(
      () => {
        const now = Date.now();
        sparkles = [...sparkles.filter((sparkle) => now - sparkle.createdAt < 750), generateSparkle()];
      },
      50,
      450,
    ),
  );
</script>

<span class="sparkles-wrapper">
  {#each sparkles as { id, color, size, style } (id)}
    <Sparkle {color} {size} {style} />
  {/each}
  <div class="sparkles-children-wrapper">{@render children()}</div>
</span>

<style>
  .sparkles-wrapper {
    position: relative;
    display: inline-block;
  }

  .sparkles-children-wrapper {
    position: relative;
    z-index: 1;
  }
</style>
