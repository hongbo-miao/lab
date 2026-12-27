import { render, screen } from '@testing-library/react';
import HmSocialList from '@/App/components/SocialList';
import WEBSITES from '@/Home/fixtures/WEBSITES';

describe('SocialList', () => {
  const component = <HmSocialList websites={WEBSITES} />;

  test('render SocialList', () => {
    render(component);
  });

  test('render a named link with an icon for each website', () => {
    render(component);
    WEBSITES.forEach(({ name, url }) => {
      const link = screen.getByRole('link', { name });
      expect(link).toHaveProperty('href', url);
      // eslint-disable-next-line testing-library/no-node-access
      expect(link.querySelector('svg')).not.toBeNull();
    });
  });
});
