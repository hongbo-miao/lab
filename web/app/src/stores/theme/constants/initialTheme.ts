import type { Theme } from '@/stores/theme/types/Theme';

// Set by the script in index.html before the first paint
const initialTheme: Theme = document.documentElement.classList.contains('dark') ? 'dark' : 'light';

export default initialTheme;
