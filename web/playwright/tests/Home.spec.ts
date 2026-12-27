import { expect, test } from '@playwright/test';

test.describe('Home', () => {
  test('render Home', async ({ page }) => {
    await page.goto('/');
    await expect(page.locator('.hm-home-container')).toContainText('Making magic happen');
  });
});
