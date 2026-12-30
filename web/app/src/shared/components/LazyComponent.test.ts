import { render, screen } from '@testing-library/svelte';
import { createRawSnippet } from 'svelte';
import HmLazyComponent from './LazyComponent.svelte';

describe('LazyComponent', () => {
  test('render the children', () => {
    const children = createRawSnippet(() => ({ render: () => '<p>Hello, World!</p>' }));
    render(HmLazyComponent, { children });
    expect(screen.getByText('Hello, World!')).toBeTruthy();
  });
});
