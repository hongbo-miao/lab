<script lang="ts">
  import IconMoon from '@tabler/icons-svelte-runes/icons/moon';
  import IconSun from '@tabler/icons-svelte-runes/icons/sun';
  import themeStore from '@/stores/theme/themeStore.svelte';

  const isDark = $derived(themeStore.theme === 'dark');

  const toggleTheme = () => {
    themeStore.setTheme(isDark ? 'light' : 'dark');
  };
</script>

<button
  type="button"
  onclick={toggleTheme}
  class="group fixed top-4 right-4 z-50 p-2 cursor-pointer"
  title={`Switch to ${isDark ? 'light' : 'dark'} mode`}
>
  {#if isDark}
    <IconSun
      class="w-6 h-6 text-amber-200 transition-colors duration-300 group-hover:text-amber-400 drop-shadow-[0_0_6px_#ffb300]"
    />
  {:else}
    <IconMoon class="w-6 h-6 text-gray-700 transition-colors duration-300 group-hover:text-gray-500" />
  {/if}
</button>
