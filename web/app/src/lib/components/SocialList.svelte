<script lang="ts">
  import type { Website } from '$lib/types/website';

  type Props = {
    websites: ReadonlyArray<Website>;
  };

  const { websites }: Props = $props();
</script>

{#each websites as { name, icon: Icon, url } (name)}
  <div class="inline-flex items-center">
    <a class="logo" href={url} target="_blank" rel="noopener noreferrer" aria-label={name}>
      <Icon size={28} aria-hidden="true" />
    </a>
  </div>
{/each}

<style>
  @media screen and (prefers-reduced-motion: reduce) {
    .logo {
      transition: none;
    }
  }

  .logo {
    display: block;
    padding: 2px;
    color: var(--black);
    transition: color 0.3s ease;
  }

  :global(.dark) .logo {
    color: #f6edff;
    filter: drop-shadow(0 0 2px var(--neon-violet)) drop-shadow(0 0 8px var(--neon-violet));
  }

  .logo:hover,
  .logo:focus {
    color: var(--gray);
  }
</style>
