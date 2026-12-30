<script lang="ts">
  import type { Website } from '@/App/types/Website';
  import '@/App/components/SocialList.css';

  type Props = {
    websites: ReadonlyArray<Website>;
  };

  const { websites }: Props = $props();
</script>

{#each websites as { name, icon: Icon, url } (name)}
  <div class="inline-flex items-center">
    <a class="hm-logo" href={url} target="_blank" rel="noopener noreferrer" aria-label={name}>
      <Icon size={28} aria-hidden="true" />
    </a>
  </div>
{/each}
