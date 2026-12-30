import Footer from '$lib/components/Footer.svelte';
import { render } from '@testing-library/svelte';

describe('Footer', () => {
  test('render Footer', () => {
    render(Footer);
  });
});
