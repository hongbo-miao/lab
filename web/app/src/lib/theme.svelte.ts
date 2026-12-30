type ThemeName = 'light' | 'dark';

const { classList } = document.documentElement;

class Theme {
  // Set by the script in index.html before the first paint
  #name = $state<ThemeName>(classList.contains('dark') ? 'dark' : 'light');

  get isDark(): boolean {
    return this.#name === 'dark';
  }

  toggle(): void {
    this.#name = this.isDark ? 'light' : 'dark';
    classList.toggle('dark', this.isDark);
    try {
      // Read by the script in index.html
      localStorage.setItem('theme-storage', JSON.stringify({ state: { theme: this.#name }, version: 0 }));
    } catch (error) {
      console.error('Failed to save theme to localStorage:', error);
    }
  }
}

export const theme = new Theme();
