<script lang="ts">
  import type { Snippet } from 'svelte';
  import HmSparkle from '@/shared/components/Sparkle.svelte';
  import generateSparkle, { type Sparkle } from '@/shared/utils/generateSparkle';
  import startRandomInterval from '@/shared/utils/startRandomInterval';
  import '@/shared/components/Sparkles.css';

  type Props = {
    children: Snippet;
  };

  const { children }: Props = $props();

  let sparkles = $state.raw<ReadonlyArray<Sparkle>>([]);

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

<span class="hm-sparkles-wrapper">
  {#each sparkles as { id, color, size, style } (id)}
    <HmSparkle {color} {size} {style} />
  {/each}
  <div class="hm-sparkles-children-wrapper">{@render children()}</div>
</span>
