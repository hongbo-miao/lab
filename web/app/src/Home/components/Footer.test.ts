import { render } from '@testing-library/svelte';
import HmFooter from './Footer.svelte';

describe('Footer', () => {
  test('render Footer', () => {
    render(HmFooter);
  });
});
