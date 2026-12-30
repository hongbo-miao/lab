import { render, screen } from '@testing-library/svelte';
import HmSocialList from '@/App/components/SocialList.svelte';
import WEBSITES from '@/Home/fixtures/WEBSITES';

describe('SocialList', () => {
  test('render SocialList', () => {
    render(HmSocialList, { websites: WEBSITES });
  });

  test('render a link for each website', () => {
    render(HmSocialList, { websites: WEBSITES });
    const links = screen.getAllByRole<HTMLAnchorElement>('link');
    expect(links.map((link) => link.href)).toEqual(WEBSITES.map((website) => website.url));
  });
});
