import SocialList from '$lib/components/SocialList.svelte';
import websites from '$lib/data/websites';
import { render, screen } from '@testing-library/svelte';

describe('SocialList', () => {
  test('render SocialList', () => {
    render(SocialList, { websites: websites });
  });

  test('render a link for each website', () => {
    render(SocialList, { websites: websites });
    const links = screen.getAllByRole<HTMLAnchorElement>('link');
    expect(links.map((link) => link.href)).toEqual(websites.map((website) => website.url));
  });
});
