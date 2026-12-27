import { render, screen } from '@testing-library/react';
import HmSocialList from '@/App/components/SocialList';
import WEBSITES from '@/Home/fixtures/WEBSITES';

describe('SocialList', () => {
  const component = <HmSocialList websites={WEBSITES} />;

  test('render SocialList', () => {
    render(component);
  });

  test('render a link for each website', () => {
    render(component);
    const links = screen.getAllByRole<HTMLAnchorElement>('link');
    expect(links.map((link) => link.href)).toEqual(WEBSITES.map((website) => website.url));
  });
});
