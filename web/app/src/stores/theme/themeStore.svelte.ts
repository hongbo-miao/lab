import initialTheme from '@/stores/theme/constants/initialTheme';
import type { Theme } from '@/stores/theme/types/Theme';
import applyTheme from '@/stores/theme/utils/applyTheme';

let theme = $state<Theme>(initialTheme);

const themeStore = {
  get theme(): Theme {
    return theme;
  },
  setTheme(newTheme: Theme): void {
    theme = newTheme;
    applyTheme(newTheme);
    try {
      // Read by the script in index.html
      localStorage.setItem('theme-storage', JSON.stringify({ state: { theme: newTheme }, version: 0 }));
    } catch (error) {
      console.error('Failed to save theme to localStorage:', error);
    }
  },
};

export default themeStore;
