<script lang="ts">
  type Props = {
    year: number;
  };

  const { year }: Props = $props();
</script>

<div class="copyright">© {year} H.M.</div>

<style>
  .copyright {
    font-size: 1.1rem;
    color: var(--gray);
  }

  :global(.dark) .copyright {
    text-shadow: 0 0 10px var(--neon-violet);
  }
</style>
