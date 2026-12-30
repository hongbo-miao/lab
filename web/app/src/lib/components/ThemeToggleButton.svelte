<script lang="ts">
  import { theme } from '$lib/theme.svelte';
  import IconMoon from '@tabler/icons-svelte-runes/icons/moon';
  import IconSun from '@tabler/icons-svelte-runes/icons/sun';
</script>

<button
  type="button"
  onclick={() => theme.toggle()}
  class="group fixed top-4 right-4 z-50 p-2 cursor-pointer"
  title={`Switch to ${theme.isDark ? 'light' : 'dark'} mode`}
>
  {#if theme.isDark}
    <IconSun
      class="w-6 h-6 text-amber-200 transition-colors duration-300 group-hover:text-amber-400 drop-shadow-[0_0_6px_#ffb300]"
    />
  {:else}
    <IconMoon class="w-6 h-6 text-gray-700 transition-colors duration-300 group-hover:text-gray-500" />
  {/if}
</button>
