import { IconBrandGithub, IconBrandLinkedin, IconBrandPinterest, IconBrandX } from '@tabler/icons-react';
import type { Website } from '@/App/types/Website';

const WEBSITES: ReadonlyArray<Website> = [
  {
    name: 'Pinterest',
    icon: IconBrandPinterest,
    url: 'https://www.pinterest.com/hongbo_miao',
  },
  {
    name: 'GitHub',
    icon: IconBrandGithub,
    url: 'https://github.com/hongbo-miao',
  },
  {
    name: 'X',
    icon: IconBrandX,
    url: 'https://x.com/hongbo_miao',
  },
  {
    name: 'LinkedIn',
    icon: IconBrandLinkedin,
    url: 'https://www.linkedin.com/in/hongbomiao',
  },
];

export default WEBSITES;
