import { render, screen } from '@testing-library/svelte';
import HmCopyright from '@/App/components/Copyright.svelte';

describe('Copyright', () => {
  test('render Copyright', () => {
    render(HmCopyright, { year: 1990 });
    expect(screen.getByText('© 1990 H.M.')).toBeTruthy();
  });
});
