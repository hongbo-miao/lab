import { IconMoon, IconSun } from '@tabler/icons-react';
import { useEffect, useState } from 'react';
import useThemeStore from '@/stores/hooks/useThemeStore';

export function ThemeToggleButton() {
  const { theme, setTheme } = useThemeStore();
  const [isDark, setIsDark] = useState(false);

  useEffect(() => {
    // Check the actual DOM state to determine if dark mode is active
    const checkDarkMode = () => {
      const hasDarkClass = document.documentElement.classList.contains('dark');
      setIsDark(hasDarkClass);
    };

    // Initial check
    checkDarkMode();

    // Create observer to watch for class changes on document element
    const observer = new MutationObserver(checkDarkMode);
    observer.observe(document.documentElement, {
      attributes: true,
      attributeFilter: ['class'],
    });

    return () => observer.disconnect();
  }, []);

  const toggleTheme = () => {
    if (theme === 'light') {
      setTheme('dark');
    } else {
      setTheme('light');
    }
  };

  return (
    <button
      onClick={toggleTheme}
      className="group fixed top-4 right-4 z-50 p-2 cursor-pointer"
      title={`Switch to ${isDark ? 'light' : 'dark'} mode`}
    >
      {isDark ? (
        <IconSun className="w-6 h-6 text-amber-200 transition-colors duration-300 group-hover:text-amber-400 drop-shadow-[0_0_6px_#ffb300]" />
      ) : (
        <IconMoon className="w-6 h-6 text-gray-700 transition-colors duration-300 group-hover:text-gray-500" />
      )}
    </button>
  );
}
