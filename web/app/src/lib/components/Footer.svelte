<script lang="ts">
  import Copyright from '$lib/components/Copyright.svelte';
  import SocialList from '$lib/components/SocialList.svelte';
  import websites from '$lib/data/websites';

  const year = new Date().getFullYear();
</script>

<footer class="bg-background pb-16 pt-0">
  <div class="mx-auto max-w-[640px] px-6">
    <nav class="flex flex-col items-center justify-between gap-12 md:flex-row md:gap-0">
      <div class="flex flex-col items-center gap-4 md:flex-row">
        <SocialList {websites} />
      </div>
      <div class="flex items-center">
        <Copyright {year} />
      </div>
    </nav>
  </div>
</footer>
