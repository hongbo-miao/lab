import { expect, test } from '@playwright/test';

test.describe('Home', () => {
  test('render Home', async ({ page }) => {
    await page.goto('/');
    await expect(page.getByRole('main')).toContainText('Making magic happen');
  });
});
