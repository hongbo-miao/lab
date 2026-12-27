import githubLogo from '@/App/images/github.svg';
import linkedinLogo from '@/App/images/linkedin.svg';
import pinterestLogo from '@/App/images/pinterest.svg';
import xLogo from '@/App/images/x.svg';
import type { Website } from '@/App/types/Website';

const WEBSITES: ReadonlyArray<Website> = [
  {
    name: 'Pinterest',
    src: pinterestLogo,
    url: 'https://www.pinterest.com/hongbo_miao',
  },
  {
    name: 'GitHub',
    src: githubLogo,
    url: 'https://github.com/hongbo-miao',
  },
  {
    name: 'X',
    src: xLogo,
    url: 'https://x.com/hongbo_miao',
  },
  {
    name: 'LinkedIn',
    src: linkedinLogo,
    url: 'https://www.linkedin.com/in/hongbomiao',
  },
];

export default WEBSITES;
