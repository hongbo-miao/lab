import { expect, test } from '@playwright/test';

test.describe('Theme', () => {
  test('start in dark mode when the system is dark', async ({ page }) => {
    await page.emulateMedia({ colorScheme: 'dark' });
    await page.goto('/');
    await expect(page.getByTitle('Switch to light mode')).toBeVisible();
  });

  test('start in light mode when the system is light', async ({ page }) => {
    await page.emulateMedia({ colorScheme: 'light' });
    await page.goto('/');
    await expect(page.getByTitle('Switch to dark mode')).toBeVisible();
  });

  test('keep the chosen mode over the system mode', async ({ page }) => {
    await page.emulateMedia({ colorScheme: 'dark' });
    await page.goto('/');
    await page.getByTitle('Switch to light mode').click();
    await page.reload();
    await expect(page.getByTitle('Switch to dark mode')).toBeVisible();
  });
});
