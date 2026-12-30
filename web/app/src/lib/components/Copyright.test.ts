import Copyright from '$lib/components/Copyright.svelte';
import { render, screen } from '@testing-library/svelte';

describe('Copyright', () => {
  test('render Copyright', () => {
    render(Copyright, { year: 1990 });
    expect(screen.getByText('© 1990 H.M.')).toBeTruthy();
  });
});
