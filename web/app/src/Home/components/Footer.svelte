<script lang="ts">
  import HmCopyright from '@/App/components/Copyright.svelte';
  import HmSocialList from '@/App/components/SocialList.svelte';
  import WEBSITES from '@/Home/fixtures/WEBSITES';

  const year = new Date().getFullYear();
</script>

<footer class="bg-background pb-16 pt-0">
  <div class="mx-auto max-w-[640px] px-6">
    <nav class="flex flex-col items-center justify-between gap-12 md:flex-row md:gap-0">
      <div class="flex flex-col items-center gap-4 md:flex-row">
        <HmSocialList websites={WEBSITES} />
      </div>
      <div class="flex items-center">
        <HmCopyright {year} />
      </div>
    </nav>
  </div>
</footer>
