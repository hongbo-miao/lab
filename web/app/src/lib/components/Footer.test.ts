import Footer from '$lib/components/Footer.svelte';
import websites from '$lib/data/websites';
import { render, screen } from '@testing-library/svelte';

describe('Footer', () => {
  test('render the social links and the current year', () => {
    render(Footer);
    expect(screen.getAllByRole('link')).toHaveLength(websites.length);
    expect(screen.getByText(`© ${new Date().getFullYear()} H.M.`)).toBeTruthy();
  });
});
