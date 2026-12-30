import { render } from '@testing-library/svelte';
import HmLoading from '@/shared/components/Loading.svelte';

describe('Loading', () => {
  test('render Loading', () => {
    render(HmLoading);
  });
});
